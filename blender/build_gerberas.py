"""
Three 3D Gerbera daisies bouquet (Soft Pink, Coral-Peach, Warm Cream)
for the 20th Monthsary & New Year interactive page.

Run headless with Blender 5.x:
    blender --background --python blender/build_gerberas.py

Or inside Blender's Text Editor. Rebuilds the "Bouquet" collection, saves
blender/gerberas.blend, and exports public/models/gerberas.glb.

Units are metres, Z up, -Y is front (exported Y-up so -Y becomes +Z in Three.js).
Node names the web app relies on:
  BouquetRoot, Gerbera_01, Gerbera_02, Gerbera_03
"""
import math
import os
import random

import bpy
from mathutils import Quaternion, Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(SCRIPT_DIR)
GLB_PATH = os.path.join(PROJECT, "public", "models", "gerberas.glb")
BLEND_PATH = os.path.join(SCRIPT_DIR, "gerberas.blend")
COLL_NAME = "Bouquet"

Z_TIE = 0.172                       # height of the satin ribbon tie
STEM_R = 0.0052                     # plump Gerbera stem radius


# ---------------------------------------------------------------- colour helpers

def _lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_col(h):
    h = h.lstrip("#")
    return tuple(_lin(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4))


def mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def scale_col(c, k):
    return tuple(max(0.0, min(1.0, x * k)) for x in c)


def const(c):
    return lambda u, v: c


# ---------------------------------------------------------------- scene helpers

def reset_scene():
    """Start from a clean scene with just our Bouquet collection."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    coll = bpy.data.collections.new(COLL_NAME)
    bpy.context.scene.collection.children.link(coll)
    return coll


def empty(name, coll, parent=None):
    ob = bpy.data.objects.new(name, None)
    ob.empty_display_type = "PLAIN_AXES"
    ob.empty_display_size = 0.05
    coll.objects.link(ob)
    ob.parent = parent
    return ob


def material(name, color=None, roughness=0.5, vcol=False, extra=None):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    try:
        mat.use_nodes = True
    except (AttributeError, TypeError):
        pass
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    links.new(bsdf.outputs[0], out.inputs[0])

    def put(key, value):
        sock = bsdf.inputs.get(key)
        if sock is not None:
            sock.default_value = value

    put("Roughness", roughness)
    if color is not None:
        put("Base Color", (*color, 1.0))
        mat.diffuse_color = (*color, 1.0)
    for key, value in (extra or {}).items():
        put(key, value)
    if vcol:
        attr = nodes.new("ShaderNodeVertexColor")
        attr.layer_name = "Col"
        links.new(attr.outputs[0], bsdf.inputs["Base Color"])
    mat.use_backface_culling = False
    return mat


class MeshBuilder:
    """Collects verts/faces/per-vertex colours from several parts into one mesh."""

    def __init__(self):
        self.verts, self.faces, self.cols, self.mats = [], [], [], []

    def add(self, verts, faces, cols, mat=0):
        assert len(verts) == len(cols)
        off = len(self.verts)
        self.verts.extend(tuple(v) for v in verts)
        self.cols.extend(cols)
        self.faces.extend(tuple(i + off for i in f) for f in faces)
        self.mats.extend([mat] * len(faces))

    def build(self, name, materials, coll, parent=None, smooth=True):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.verts, [], self.faces)
        attr = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
        attr.data.foreach_set("color", [x for c in self.cols for x in (c[0], c[1], c[2], 1.0)])
        me.color_attributes.active_color = attr
        for m in materials:
            me.materials.append(m)
        me.polygons.foreach_set("material_index", self.mats)
        me.polygons.foreach_set("use_smooth", [smooth] * len(self.faces))
        me.update()
        ob = bpy.data.objects.new(name, me)
        coll.objects.link(ob)
        ob.parent = parent
        return ob


# ---------------------------------------------------------------- geometry primitives

def grid(nu, nv, point, color, wrap_v=False):
    """Quad grid over (u, v) in [0, 1]^2; point/color are f(u, v)."""
    verts, cols, faces = [], [], []
    for i in range(nu):
        u = i / (nu - 1)
        for j in range(nv):
            v = j / nv if wrap_v else j / (nv - 1)
            verts.append(point(u, v))
            cols.append(color(u, v))
    for i in range(nu - 1):
        for j in range(nv if wrap_v else nv - 1):
            j2 = (j + 1) % nv
            faces.append((i * nv + j, i * nv + j2, (i + 1) * nv + j2, (i + 1) * nv + j))
    return verts, faces, cols


def lathe(profile, sides, colors):
    """Lathe surface; colors can be a single RGB tuple or list matching profile."""
    if isinstance(colors, tuple):
        col_list = [colors] * len(profile)
    else:
        col_list = colors
    verts, cols, faces = [], [], []
    for idx, (r, z) in enumerate(profile):
        c = col_list[idx]
        for k in range(sides):
            a = 2 * math.pi * k / sides
            verts.append(Vector((r * math.cos(a), r * math.sin(a), z)))
            cols.append(c)
    for i in range(len(profile) - 1):
        for k in range(sides):
            k2 = (k + 1) % sides
            faces.append((i * sides + k, i * sides + k2, (i + 1) * sides + k2, (i + 1) * sides + k))
    return verts, faces, cols


def tube(points, radii, sides, colors, cap_color):
    """Tube along a polyline (parallel-transport frames), capped at the start."""
    n = len(points)
    if isinstance(radii, (int, float)):
        radii = [radii] * n
    tangents = [(points[min(i + 1, n - 1)] - points[max(i - 1, 0)]).normalized() for i in range(n)]
    ref = Vector((1, 0, 0)) if abs(tangents[0].x) < 0.9 else Vector((0, 1, 0))
    normal = tangents[0].cross(ref).normalized()
    verts, cols, faces = [], [], []
    for i, p in enumerate(points):
        if i:
            normal = (tangents[i - 1].rotation_difference(tangents[i]) @ normal).normalized()
        binormal = tangents[i].cross(normal)
        rad = radii[i]
        for k in range(sides):
            a = 2 * math.pi * k / sides
            verts.append(p + (normal * math.cos(a) + binormal * math.sin(a)) * rad)
            cols.append(colors[i])
    for i in range(n - 1):
        for k in range(sides):
            k2 = (k + 1) % sides
            faces.append((i * sides + k, i * sides + k2, (i + 1) * sides + k2, (i + 1) * sides + k))
    centre = len(verts)
    verts.append(points[0].copy())
    cols.append(cap_color)
    for k in range(sides):
        faces.append((centre, (k + 1) % sides, k))
    return verts, faces, cols


def bezier(p0, p1, p2, p3, t):
    m = 1 - t
    return p0 * (m * m * m) + p1 * (3 * m * m * t) + p2 * (3 * m * t * t) + p3 * (t * t * t)


def bezier_d(p0, p1, p2, p3, t):
    m = 1 - t
    return (p1 - p0) * (3 * m * m) + (p2 - p1) * (6 * m * t) + (p3 - p2) * (3 * t * t)


def sphere(c, r, color, rings=4, sides=6):
    def point(t, u):
        th = math.pi * (0.02 + 0.96 * t)
        ph = 2 * math.pi * u
        return c + Vector((math.sin(th) * math.cos(ph), math.sin(th) * math.sin(ph), math.cos(th))) * r
    return grid(rings + 1, sides, point, const(color), wrap_v=True)


# ---------------------------------------------------------------- gerbera flower head

def gerbera_head(rng, R, palette, green_dark, green_light):
    """
    Lush, botanically faithful multi-layered Gerbera daisy centered on origin,
    blooming towards +Z:
      - Golden-angle Fibonacci spiral of tiny domed disc florets (center)
      - Plush inner crown of short upturned ray florets (trans-florets)
      - Dense middle ring of slender strap-shaped ray petals with central groove
      - Full outer ring of sweeping outer ray petals staggered behind
      - Layered green involucre bracts (calyx) cupping the receptacle
    """
    mb = MeshBuilder()
    c_base, c_mid, c_tip = palette["base"], palette["mid"], palette["tip"]
    disc_heart = palette["disc_heart"]
    disc_ring = palette["disc_ring"]
    disc_halo = palette["disc_halo"]

    disc_r = R * 0.255
    disc_h = R * 0.145

    # 1. Domed capitulum cushion base (smooth lathe beneath the florets)
    cushion_profile = []
    cushion_cols = []
    for k in range(10):
        t = k / 9
        r = max(0.0005, disc_r * math.sin(t * math.pi / 2))
        z = disc_h * math.cos(t * math.pi / 2) + 0.001
        cushion_profile.append((r, z))
        if t < 0.45:
            col = mix(disc_heart, disc_ring, t / 0.45)
        else:
            col = mix(disc_ring, disc_halo, (t - 0.45) / 0.55)
        cushion_cols.append(col)
    # tuck slightly beneath petal attachment
    cushion_profile.append((disc_r * 0.96, -0.002))
    cushion_cols.append(disc_ring)
    mb.add(*lathe(cushion_profile, 24, cushion_cols), mat=1)

    # 2. Phyllotaxis golden-angle spiral of tiny bumpy disc florets (iconic Gerbera texture!)
    golden_ang = math.pi * (3.0 - math.sqrt(5.0))
    n_florets = 92
    for k in range(n_florets):
        frac = (k + 0.5) / n_florets
        rad_t = math.sqrt(frac)
        rr = disc_r * 0.97 * rad_t
        ang = k * golden_ang
        zz = disc_h * math.sqrt(max(0.0, 1.0 - (rad_t * 0.98) ** 2)) + 0.0016
        pos = Vector((rr * math.cos(ang), rr * math.sin(ang), zz))
        bead_r = R * (0.020 + 0.009 * rad_t)
        if rad_t < 0.40:
            fcol = mix(disc_heart, disc_ring, rad_t / 0.40)
        elif rad_t < 0.78:
            fcol = mix(disc_ring, disc_halo, (rad_t - 0.40) / 0.38)
        else:
            fcol = mix(disc_halo, c_base, (rad_t - 0.78) / 0.22 * 0.45)
        fcol = scale_col(fcol, rng.uniform(0.92, 1.08))
        mb.add(*sphere(pos, bead_r, fcol, rings=3, sides=5), mat=1)

    # 3. Ray petal generator (slender elongated strap ligule with subtle central keel & arch)
    def add_petal_ring(count, r_start, length, width, z_off, elev_deg, arch, curl,
                       angle_offset, shade, col_bias, nu=12, nv=7):
        elev0 = math.radians(elev_deg)
        for k in range(count):
            phi = angle_offset + 2 * math.pi * k / count + rng.uniform(-0.025, 0.025)
            len_k = length * rng.uniform(0.94, 1.06)
            wid_k = width * rng.uniform(0.93, 1.07)
            elev_k = elev0 + math.radians(rng.uniform(-3.8, 3.8))
            roll_k = math.radians(rng.uniform(-5.5, 5.5))
            arch_k = arch * rng.uniform(0.88, 1.15)
            # slight alternating depth stagger prevents any petal z-fighting
            z_k = z_off + (0.0007 if k % 2 == 0 else -0.0007)
            shade_k = shade * rng.uniform(0.95, 1.04)

            c_phi, s_phi = math.cos(phi), math.sin(phi)
            radial = Vector((c_phi, s_phi, 0.0))
            tangent = Vector((-s_phi, c_phi, 0.0))
            up = Vector((0.0, 0.0, 1.0))

            # local tilted petal frame
            dir_r = (radial * math.cos(elev_k) + up * math.sin(elev_k)).normalized()
            dir_u = (up * math.cos(elev_k) - radial * math.sin(elev_k)).normalized()
            dir_t = (tangent * math.cos(roll_k) + dir_u * math.sin(roll_k)).normalized()
            dir_n = dir_r.cross(dir_t).normalized()
            if dir_n.z < 0:
                dir_n = -dir_n

            def point(u, s01):
                s = 2 * s01 - 1
                # Classic Gerbera ligule width profile: narrow base, sleek strap, rounded-pointed tip
                if u < 0.22:
                    w = 0.26 + 0.74 * math.sin((u / 0.22) * math.pi / 2)
                elif u < 0.74:
                    w = 1.0 - 0.08 * ((u - 0.22) / 0.52)
                else:
                    t_tip = (u - 0.74) / 0.26
                    w = 0.92 * math.sqrt(max(0.0, 1.0 - t_tip ** 1.85))
                w = max(w, 0.04) * wid_k

                # Graceful longitudinal arch & optional tip curl
                l_along = u * len_k
                bend = -arch_k * (u ** 2.15) * len_k + curl * (u ** 3.2) * len_k
                # Subtle central longitudinal groove + cupped edges (makes light catch every petal!)
                cup = (0.22 * (s * s) - 0.09 * math.exp(-((s * 2.5) ** 2))) * wid_k * math.sin(u * math.pi)

                p = (radial * r_start + Vector((0, 0, z_k))
                     + dir_r * l_along
                     + dir_t * (s * w)
                     + dir_n * (bend + cup))
                return p

            def color(u, s01):
                s = 2 * s01 - 1
                # Soft gradient from rich base -> luminous mid -> delicate pastel tip
                if u < 0.45:
                    col = mix(c_base, c_mid, (u / 0.45) ** 0.9)
                else:
                    col = mix(c_mid, c_tip, ((u - 0.45) / 0.55) ** 1.15)
                if col_bias > 0:
                    col = mix(col, c_base, col_bias * (1 - 0.4 * u))
                # subtle brighter edge highlight
                col = mix(col, c_tip, 0.14 * (s * s) * u)
                return scale_col(col, shade_k)

            mb.add(*grid(nu, nv, point, color), mat=0)

    # Ring A: Inner short plush collar petals (trans-florets hugging the disc!)
    add_petal_ring(
        count=28, r_start=disc_r * 0.78, length=R * 0.34, width=R * 0.064,
        z_off=0.0038, elev_deg=52.0, arch=0.14, curl=0.20,
        angle_offset=0.15, shade=0.92, col_bias=0.35, nu=9, nv=5,
    )
    # Ring B: Upper-middle vibrant ray petals
    add_petal_ring(
        count=34, r_start=disc_r * 0.84, length=R * 0.78, width=R * 0.088,
        z_off=0.0014, elev_deg=24.0, arch=0.22, curl=0.03,
        angle_offset=0.0, shade=1.00, col_bias=0.08, nu=12, nv=7,
    )
    # Ring C: Full outer sweeping ray petals (staggered)
    add_petal_ring(
        count=36, r_start=disc_r * 0.82, length=R * 0.96, width=R * 0.096,
        z_off=-0.0018, elev_deg=10.0, arch=0.26, curl=-0.02,
        angle_offset=math.pi / 36, shade=0.95, col_bias=0.0, nu=13, nv=7,
    )
    # Ring D: Delicate under-layer backing petals for extra fullness from side/back angles
    add_petal_ring(
        count=24, r_start=disc_r * 0.78, length=R * 0.88, width=R * 0.086,
        z_off=-0.0048, elev_deg=-2.0, arch=0.24, curl=-0.04,
        angle_offset=math.pi / 24 + 0.07, shade=0.88, col_bias=0.15, nu=10, nv=5,
    )

    # 4. Green Receptacle (cup underneath flower head)
    rec_profile = [
        (STEM_R * 0.98, -0.022),
        (STEM_R * 1.25, -0.014),
        (disc_r * 0.65, -0.009),
        (disc_r * 1.02, -0.004),
        (disc_r * 0.92, -0.001),
    ]
    rec_cols = [
        green_dark,
        mix(green_dark, green_light, 0.3),
        mix(green_dark, green_light, 0.6),
        green_light,
        green_dark,
    ]
    mb.add(*lathe(rec_profile, 16, rec_cols), mat=2)

    # 5. Layered pointed green involucre bracts (calyx phyllaries)
    for ring_idx, (n_bracts, b_len, b_elev, b_z, b_off) in enumerate([
        (14, R * 0.28, -14.0, -0.006, 0.0),
        (12, R * 0.22, -32.0, -0.010, math.pi / 12),
    ]):
        for k in range(n_bracts):
            phi = b_off + 2 * math.pi * k / n_bracts + rng.uniform(-0.04, 0.04)
            c_phi, s_phi = math.cos(phi), math.sin(phi)
            radial = Vector((c_phi, s_phi, 0.0))
            tangent = Vector((-s_phi, c_phi, 0.0))
            el = math.radians(b_elev + rng.uniform(-5, 5))
            dr = (radial * math.cos(el) + Vector((0, 0, math.sin(el)))).normalized()
            dn = Vector((0, 0, 1))

            def b_pt(u, s01):
                s = 2 * s01 - 1
                w = (1.0 - u ** 1.3) * R * 0.048
                return (radial * (disc_r * 0.48) + Vector((0, 0, b_z))
                        + dr * (u * b_len)
                        + tangent * (s * w)
                        + dn * (0.0025 * u * u))

            def b_col(u, s01):
                return mix(green_dark, green_light, 0.25 + 0.65 * u)

            mb.add(*grid(6, 5, b_pt, b_col), mat=2)

    return mb


# ---------------------------------------------------------------- greenery, paper, ribbon

def leaf(base, out, length, width, droop, dark, light):
    up = Vector((0, 0, 1))
    p0 = base
    p1 = base + up * (0.42 * length) + out * (0.10 * length)
    p2 = base + up * (0.64 * length) + out * (0.44 * length)
    p3 = base + up * ((0.42 - droop) * length) + out * (0.82 * length)
    side0 = up.cross(out).normalized()

    def point(u, s01):
        s = 2 * s01 - 1
        c = bezier(p0, p1, p2, p3, u)
        t = bezier_d(p0, p1, p2, p3, u).normalized()
        side = (side0 - t * side0.dot(t)).normalized()
        nrm = t.cross(side)
        if u < 0.35:
            w = 0.42 + 0.58 * math.sin(math.pi / 2 * u / 0.35)
        else:
            w = 1.0 - ((u - 0.35) / 0.65) ** 1.55
        # gentle organic Gerbera-leaf scalloped edge wave
        w *= 1.0 + 0.08 * math.sin(u * math.pi * 5.0)
        w = max(w, 0.025) * width
        return c + side * (s * w) + nrm * (0.35 * w * s * s)

    def color(u, s01):
        s = 2 * s01 - 1
        return mix(mix(dark, light, u ** 0.85), light, 0.25 * s * s)

    return grid(20, 9, point, color)


def paper_sheet(phi, span0, span1, z0, z1, peak, r0, r1, flare, dark, light, shade=1.0):
    """Boutique floral wrapping sheet gathered at the tie, flaring cleanly behind/around blooms."""
    def point(u, s01):
        s = 2 * s01 - 1
        span = span0 + (span1 - span0) * u
        ang = phi + s * span
        r = r0 + (r1 - r0) * u ** 1.7 + flare * u ** 3.8 + 0.012 * u ** 5.5 * (1 - abs(s))
        r *= 1 + 0.075 * (1 - u) ** 2 * math.sin(14 * ang)
        r *= 1 + 0.012 * math.sin(6 * ang + 8 * u) * u
        r *= 1 - 0.026 * s
        ztop = z1 + peak * (1 - abs(s)) ** 1.25
        z = z0 + (ztop - z0) * u
        return Vector((r * math.cos(ang), r * math.sin(ang), z))

    def color(u, s01):
        k = shade * (1 - 0.13 * abs(2 * s01 - 1) ** 3)
        return scale_col(mix(dark, light, u ** 0.7), k)

    verts, faces, cols = grid(22, 19, point, color)
    # Ensure outward-pointing normals on upward-flaring cones so sunlight illuminates the outside cleanly
    if z1 > z0:
        faces = [(f[0], f[3], f[2], f[1]) for f in faces]
    return verts, faces, cols


def baby_breath(rng, centre, base, floret_col, stem_col):
    """Delicate airy sprig ending in tiny ivory/champagne florets."""
    lead = (centre - base).normalized()
    pts = [bezier(base, base + Vector((0, 0, 0.09)), centre - lead * 0.045, centre, k / 12)
           for k in range(13)]
    yield tube(pts, 0.0012, 5, [stem_col] * len(pts), stem_col)
    for _ in range(14):
        d = Vector((rng.gauss(0, 1), rng.gauss(0, 1), abs(rng.gauss(0, 1)) * 1.15)).normalized()
        yield sphere(centre + d * 0.018 * rng.uniform(0.35, 1.0), rng.uniform(0.0024, 0.0036), floret_col)


def ribbon(knot, color):
    mb = MeshBuilder()

    def band(s01, u):
        s = 2 * s01 - 1
        a = 2 * math.pi * u
        r = 0.030 * (1 + 0.05 * (1 - s * s))
        return Vector((r * math.cos(a), r * math.sin(a), Z_TIE + 0.011 * s))
    mb.add(*grid(5, 48, band, const(color), wrap_v=True))

    for sgn in (-1, 1):
        def loop(s01, u, sgn=sgn):
            s = 2 * s01 - 1
            t = 2 * math.pi * u
            x = sgn * 0.064 * (1 - math.cos(t)) / 2
            y = -0.003 - 0.017 * math.sin(t)
            h = 0.017 * (0.3 + 0.7 * math.sin(t / 2) ** 2)
            return knot + Vector((x, y, s * h + 0.30 * abs(x)))
        mb.add(*grid(5, 40, loop, const(color), wrap_v=True))

        def tail(t, s01, sgn=sgn):
            s = 2 * s01 - 1
            u = t * (1 - 0.12 * (1 - abs(s)))
            cx = sgn * (0.004 + 0.044 * u + 0.008 * math.sin(math.pi * u))
            cy = -0.004 - 0.010 * math.sin(math.pi * u * 0.9)
            cz = -0.140 * u
            ln = math.hypot(0.044, 0.140)
            px, pz = 0.140 / ln, sgn * 0.044 / ln
            twist = 0.55 * math.sin(math.pi * u) * sgn
            w = Vector((px * math.cos(twist), math.sin(twist), pz * math.cos(twist))) * 0.0115
            return knot + Vector((cx, cy, cz)) + w * s
        mb.add(*grid(24, 5, tail, const(color)))

    def knot_pt(t, u):
        th = math.pi * (0.03 + 0.94 * t)
        ph = 2 * math.pi * u
        return knot + Vector((0.015 * math.sin(th) * math.cos(ph),
                              0.009 * math.sin(th) * math.sin(ph),
                              0.013 * math.cos(th)))
    mb.add(*grid(10, 16, knot_pt, const(color), wrap_v=True))
    return mb


# ---------------------------------------------------------------- build + export

def build():
    coll = reset_scene()
    rng = random.Random(20)

    mats = {
        "petal": material("GerberaPetal", roughness=0.46, vcol=True,
                          extra={"Sheen Weight": 0.65, "Sheen Roughness": 0.32,
                                 "Sheen Tint": (1.0, 0.92, 0.95, 1.0)}),
        "disc": material("GerberaDisc", roughness=0.72, vcol=True,
                         extra={"Sheen Weight": 0.45, "Sheen Roughness": 0.5}),
        "plant": material("Plant", roughness=0.52, vcol=True),
        "paper": material("Paper", roughness=0.82, vcol=True,
                          extra={"Sheen Weight": 0.25}),
        "ribbon": material("Ribbon", hex_col("#e06d88"), roughness=0.28,
                           extra={"Sheen Weight": 0.75, "Sheen Roughness": 0.28,
                                  "Sheen Tint": (1.0, 0.85, 0.88, 1.0)}),
    }

    green_dark = hex_col("#3a6434")
    green_light = hex_col("#6d9b54")

    # 3 harmonious Gerbera palettes: Soft Pink, Coral-Peach, Warm Cream
    palettes = [
        {
            # Gerbera 01 (Left): Soft Blush Pink — explains the meaning of the 3 Gerberas
            "name": "Gerbera_01",
            "pos": Vector((-0.118, -0.024, 0.428)),
            "dir": Vector((-0.34, -0.74, 0.58)).normalized(),
            "radius": 0.070,
            "base": hex_col("#d93c74"),
            "mid": hex_col("#ff85b3"),
            "tip": hex_col("#ffd0e4"),
            "disc_heart": hex_col("#6e361c"),
            "disc_ring": hex_col("#c27029"),
            "disc_halo": hex_col("#ffd064"),
        },
        {
            # Gerbera 02 (Center Hero): Coral-Peach — Happy 20th Monthsary & Happy New Year
            "name": "Gerbera_02",
            "pos": Vector((0.0, 0.016, 0.518)),
            "dir": Vector((0.0, -0.68, 0.73)).normalized(),
            "radius": 0.076,
            "base": hex_col("#e04a38"),
            "mid": hex_col("#ff8866"),
            "tip": hex_col("#ffcdb4"),
            "disc_heart": hex_col("#5a2815"),
            "disc_ring": hex_col("#b85c22"),
            "disc_halo": hex_col("#ffcb58"),
        },
        {
            # Gerbera 03 (Right): Warm Cream / Champagne Ivory — How lucky Dan is to have Antine
            "name": "Gerbera_03",
            "pos": Vector((0.118, -0.020, 0.436)),
            "dir": Vector((0.34, -0.74, 0.58)).normalized(),
            "radius": 0.070,
            "base": hex_col("#eab075"),
            "mid": hex_col("#ffe8c6"),
            "tip": hex_col("#fff8eb"),
            "disc_heart": hex_col("#6f4918"),
            "disc_ring": hex_col("#c49032"),
            "disc_halo": hex_col("#ffe17d"),
        },
    ]

    root = empty("BouquetRoot", coll)

    heads = []
    for i, cfg in enumerate(palettes):
        head = gerbera_head(rng, cfg["radius"], cfg, green_dark, green_light)
        ob = head.build(cfg["name"], [mats["petal"], mats["disc"], mats["plant"]], coll, parent=root)
        ob.location = cfg["pos"]
        ob.rotation_mode = "QUATERNION"
        ob.rotation_quaternion = (Vector((0, 0, 1)).rotation_difference(cfg["dir"])
                                  @ Quaternion((0, 0, 1), rng.uniform(0, 2 * math.pi)))
        heads.append((cfg["pos"], cfg["dir"], i))

    # 3 graceful curved Gerbera stems gathered at the tie
    stems = MeshBuilder()
    stem_dark, stem_light, stem_cut = hex_col("#3a6332"), hex_col("#6c9c52"), hex_col("#bdd69e")
    tie_offsets = [Vector((-0.0085, -0.003, 0)), Vector((0.0, 0.005, 0)), Vector((0.0085, -0.003, 0))]
    for p, d, i in heads:
        o = tie_offsets[i]
        bottom = Vector((o.x * 1.45, o.y * 1.45, 0.008 + i * 0.003))
        tie = Vector((o.x, o.y, Z_TIE))
        top = p - d * 0.016
        h = top.z - tie.z
        q1 = tie + Vector((o.x * 3.5, o.y * 1.5, h * 0.48))
        q2 = top - d * (h * 0.30)
        pts = [bottom.lerp(tie, k / 8) for k in range(8)]
        pts += [bezier(tie, q1, q2, top, k / 28) for k in range(29)]
        # slight natural taper toward the flower head
        radii = [STEM_R * (1.06 - 0.14 * (k / (len(pts) - 1))) for k in range(len(pts))]
        colors = [mix(stem_dark, stem_light, k / (len(pts) - 1)) for k in range(len(pts))]
        stems.add(*tube(pts, radii, 10, colors, stem_cut))
    stems.build("Stems", [mats["plant"]], coll, parent=root)

    # Lush Gerbera leaves fanning softly behind and around the sides (never piercing front paper)
    leaves = MeshBuilder()
    leaf_angles = [
        math.radians(16), math.radians(52), math.radians(90),
        math.radians(128), math.radians(164), math.radians(204),
        math.radians(336),
    ]
    for idx, a in enumerate(leaf_angles):
        out = Vector((math.cos(a), math.sin(a), 0))
        length = rng.uniform(0.19, 0.23) if math.sin(a) > 0 else rng.uniform(0.16, 0.20)
        leaves.add(*leaf(
            Vector((0, 0, 0.27)) + out * 0.020,
            out, length, rng.uniform(0.024, 0.030), rng.uniform(0.08, 0.16),
            hex_col("#335e37"), hex_col("#729f66"),
        ))
    leaves.build("Leaves", [mats["plant"]], coll, parent=root)

    # Airy baby's breath & warm champagne buds tucked softly around the 3 Gerberas
    filler = MeshBuilder()
    filler_spots = [
        Vector((-0.070, 0.035, 0.498)),
        Vector((0.070, 0.035, 0.502)),
        Vector((-0.142, 0.022, 0.378)),
        Vector((0.142, 0.022, 0.382)),
        Vector((0.0, -0.052, 0.378)),
        Vector((-0.068, -0.048, 0.362)),
        Vector((0.068, -0.048, 0.364)),
        Vector((0.0, 0.062, 0.558)),
        Vector((-0.045, -0.032, 0.405)),
        Vector((0.045, -0.032, 0.408)),
    ]
    for idx, centre in enumerate(filler_spots):
        base = Vector((centre.x * 0.22, centre.y * 0.22, 0.26))
        fcol = hex_col("#fff7ea") if idx % 2 == 0 else hex_col("#ffe8f0")
        for part in baby_breath(rng, centre, base, fcol, hex_col("#6c9158")):
            filler.add(*part)
    filler.build("Filler", [mats["plant"]], coll, parent=root)

    # Boutique Ghibli-warm wrapping paper: inner stays strictly inside outer (zero poke-through!)
    inner = MeshBuilder()
    # 5 soft warm cream/ivory inner sheets
    for k in range(5):
        ang = 2 * math.pi * k / 5 + 0.32
        backness = max(0.0, math.sin(ang))  # +Y is back
        z_hi = 0.345 + 0.145 * backness
        peak = 0.032 + 0.040 * backness
        inner.add(*paper_sheet(
            ang, 0.70, 0.80, Z_TIE - 0.010, z_hi, peak,
            0.019, 0.112 + 0.020 * backness, 0.018,
            hex_col("#efe0d2"), hex_col("#fffaf2"),
            shade=1.0 if k % 2 else 0.95,
        ))
    inner.build("PaperInner", [mats["paper"]], coll, parent=root)

    outer = MeshBuilder()
    # 6 soft dusty-rose / blush-peach outer sheets strictly wrapping outside inner
    for k in range(6):
        ang = 2 * math.pi * k / 6 + math.pi / 6
        backness = max(0.0, math.sin(ang))
        z_hi = 0.330 + 0.165 * backness
        peak = 0.038 + 0.048 * backness
        outer.add(*paper_sheet(
            ang, 0.64, 0.78, Z_TIE - 0.014, z_hi, peak,
            0.026, 0.164 + 0.028 * backness, 0.030,
            hex_col("#cf738b"), hex_col("#f6c1cc"),
            shade=1.0 if k % 2 else 0.92,
        ))
    outer.build("PaperOuter", [mats["paper"]], coll, parent=root)

    # Bottom paper skirt below the tie for a softly flared florist handle
    skirt = MeshBuilder()
    for k in range(5):
        ang = 2 * math.pi * k / 5 + 0.2
        skirt.add(*paper_sheet(
            ang, 0.78, 0.90, Z_TIE + 0.004, 0.055, -0.008,
            0.026, 0.062, 0.006,
            hex_col("#cf738b"), hex_col("#ebb0be"),
            shade=0.95 if k % 2 else 0.90,
        ))
    skirt.build("PaperSkirt", [mats["paper"]], coll, parent=root)

    ribbon(Vector((0, -0.034, Z_TIE)), (1.0, 1.0, 1.0)).build("Ribbon", [mats["ribbon"]], coll, parent=root)

    total = sum(len(o.data.vertices) for o in coll.all_objects if o.type == "MESH")
    print(f"built {len(coll.all_objects)} objects, {total} vertices")
    return coll


def export(coll):
    os.makedirs(os.path.dirname(GLB_PATH), exist_ok=True)
    for ob in bpy.context.view_layer.objects:
        ob.select_set(False)
    for ob in coll.all_objects:
        ob.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=GLB_PATH,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_vertex_color="MATERIAL",
        export_lights=False,
        export_cameras=False,
        export_animations=False,
        export_extras=False,
    )
    print("exported", GLB_PATH)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print("saved", BLEND_PATH)


def render_preview(preview_path):
    """Render a quick visual sanity check image of the 3 Gerberas."""
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 32
    scene.render.resolution_x = 900
    scene.render.resolution_y = 900
    scene.render.filepath = preview_path
    scene.render.image_settings.file_format = "PNG"

    # Soft twilight night world
    world = bpy.data.worlds.new("PreviewWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.04, 0.05, 0.14, 1.0)
        bg.inputs[1].default_value = 0.8

    # Camera looking at the 3 Gerberas from front (-Y)
    cam_data = bpy.data.cameras.new("PreviewCam")
    cam_data.lens = 45
    cam = bpy.data.objects.new("PreviewCam", cam_data)
    scene.collection.objects.link(cam)
    cam.location = Vector((0.0, -0.95, 0.39))
    direction = Vector((0.0, 0.0, 0.34)) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam

    # Warm key + soft rose rim lights
    for name, loc, energy, col in [
        ("Key", (0.7, -1.0, 0.9), 42.0, (1.0, 0.96, 0.92)),
        ("Fill", (-0.8, -0.7, 0.6), 20.0, (1.0, 0.88, 0.94)),
        ("Rim", (0.0, 0.9, 0.8), 26.0, (1.0, 0.78, 0.86)),
    ]:
        ldata = bpy.data.lights.new(name, type="AREA")
        ldata.energy = energy
        ldata.size = 0.7
        ldata.color = col
        lob = bpy.data.objects.new(name, ldata)
        scene.collection.objects.link(lob)
        lob.location = Vector(loc)
        lob.rotation_euler = (Vector((0, 0, 0.38)) - lob.location).to_track_quat("-Z", "Y").to_euler()

    bpy.ops.render.render(write_still=True)
    print("rendered preview:", preview_path)


collection = build()
if globals().get("EXPORT", True):
    export(collection)

preview_out = os.environ.get("GERBERA_PREVIEW_OUT")
if preview_out:
    render_preview(preview_out)
