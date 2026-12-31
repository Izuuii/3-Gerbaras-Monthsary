"""
Enhanced full 360-degree sunny, cozy Studio Ghibli-inspired flower garden
for the 20th Monthsary interactive 3D Gerbera page.

Built completely in Blender 5.3 -> saves blender/garden.blend and exports
public/models/garden.glb (metres, Z up -> exported Y up for Three.js).

Highlights:
  - Radiant sunlit sky dome + golden sun + velvety billowing 3D cumulus clouds
  - Rolling sunlit meadow hills + atmospheric distant blue-green mountain ridge
  - Overflowing 360° flower carpets (especially rich across the back hills!):
    Sunflowers, Pink/Peach/Cream/Lilac Cosmos, White & Gold Daisies, Cupped Tulips,
    Fragrant Lavender Fields, Sky-Blue Forget-me-nots, Poppies, Hydrangea & Rose Bushes
  - Tranquil garden lily pond on the back side with pink water lilies & lily pads
  - Two rose-draped wooden garden arches, rustic curved fences, cozy wooden bench,
    lantern posts, blooming sakura & emerald Ghibli trees, and two hillside cottages
  - Clean semantic object names so the web app makes every part interactive on click!
"""
import math
import os
import random

import bpy
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(SCRIPT_DIR)
GLB_PATH = os.path.join(PROJECT, "public", "models", "garden.glb")
BLEND_PATH = os.path.join(SCRIPT_DIR, "garden.blend")
COLL_NAME = "Garden"

SUN_DIR = Vector((0.52, 0.50, 0.69)).normalized()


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


# ---------------------------------------------------------------- scene & mesh helpers

def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    coll = bpy.data.collections.new(COLL_NAME)
    bpy.context.scene.collection.children.link(coll)
    return coll


def empty(name, coll, parent=None):
    ob = bpy.data.objects.new(name, None)
    coll.objects.link(ob)
    ob.parent = parent
    return ob


def material(name, roughness=0.75, vcol=True, emission_vcol=False, emission_strength=0.0):
    mat = bpy.data.materials.new(name)
    try:
        mat.use_nodes = True
    except (AttributeError, TypeError):
        pass
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    links.new(bsdf.outputs[0], out.inputs[0])

    if emission_vcol:
        bsdf.inputs["Roughness"].default_value = 1.0
        attr = nodes.new("ShaderNodeVertexColor")
        attr.layer_name = "Col"
        links.new(attr.outputs[0], bsdf.inputs["Base Color"])
        links.new(attr.outputs[0], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emission_strength or 1.0
    else:
        bsdf.inputs["Roughness"].default_value = roughness
        if vcol:
            attr = nodes.new("ShaderNodeVertexColor")
            attr.layer_name = "Col"
            links.new(attr.outputs[0], bsdf.inputs["Base Color"])
            if emission_strength > 0:
                links.new(attr.outputs[0], bsdf.inputs["Emission Color"])
                bsdf.inputs["Emission Strength"].default_value = emission_strength
    mat.use_backface_culling = False
    return mat


class MeshBuilder:
    def __init__(self):
        self.verts, self.faces, self.cols = [], [], []

    def add(self, verts, faces, cols):
        off = len(self.verts)
        self.verts.extend(tuple(v) for v in verts)
        self.cols.extend(cols)
        self.faces.extend(tuple(i + off for i in f) for f in faces)

    def build(self, name, mat, coll, parent=None, smooth=True):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.verts, [], self.faces)
        attr = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
        attr.data.foreach_set("color", [x for c in self.cols for x in (c[0], c[1], c[2], 1.0)])
        me.color_attributes.active_color = attr
        me.materials.append(mat)
        me.polygons.foreach_set("use_smooth", [smooth] * len(self.faces))
        me.update()
        ob = bpy.data.objects.new(name, me)
        coll.objects.link(ob)
        ob.parent = parent
        return ob


# ---------------------------------------------------------------- smooth primitives

def add_ellipsoid(mb, center, radii, col_bottom, col_top, rings=9, sides=14, sun_dir=SUN_DIR, bump=0.0):
    rx, ry, rz = radii
    verts, cols, faces = [], [], []
    verts.append(center + Vector((0.0, 0.0, rz)))
    cols.append(col_top)
    top_idx = 0

    for i in range(1, rings):
        th = math.pi * i / rings
        st, ct = math.sin(th), math.cos(th)
        for j in range(sides):
            ph = 2 * math.pi * j / sides
            n = Vector((st * math.cos(ph), st * math.sin(ph), ct))
            b = 1.0 + bump * (math.sin(ph * 3.0 + th * 2.0) * 0.5 + math.cos(ph * 2.0 - th * 3.0) * 0.5) if bump else 1.0
            verts.append(center + Vector((n.x * rx * b, n.y * ry * b, n.z * rz * b)))
            lit = 0.5 + 0.5 * (0.62 * n.z + 0.38 * n.dot(sun_dir))
            cols.append(mix(col_bottom, col_top, lit))

    bot_idx = len(verts)
    verts.append(center + Vector((0.0, 0.0, -rz)))
    cols.append(col_bottom)

    for j in range(sides):
        j2 = (j + 1) % sides
        faces.append((top_idx, 1 + j, 1 + j2))
    for i in range(rings - 2):
        r0 = 1 + i * sides
        r1 = 1 + (i + 1) * sides
        for j in range(sides):
            j2 = (j + 1) % sides
            faces.append((r0 + j, r1 + j, r1 + j2, r0 + j2))
    last_row = 1 + (rings - 2) * sides
    for j in range(sides):
        j2 = (j + 1) % sides
        faces.append((last_row + j, bot_idx, last_row + j2))
    mb.add(verts, faces, cols)


def add_tube(mb, points, radii, colors, sides=8, cap_top=True):
    n = len(points)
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
    if cap_top:
        top_c = len(verts)
        verts.append(points[-1].copy())
        cols.append(colors[-1])
        base = (n - 1) * sides
        for k in range(sides):
            faces.append((base + k, base + (k + 1) % sides, top_c))
    mb.add(verts, faces, cols)


def add_cylinder(mb, p0, p1, r0, r1, col0, col1, sides=7):
    add_tube(mb, [p0, p1], [r0, r1], [col0, col1], sides=sides, cap_top=True)


def add_box(mb, center, size, rot_z, col_low, col_high):
    sx, sy, sz = size[0] * 0.5, size[1] * 0.5, size[2] * 0.5
    cz, sz_r = math.cos(rot_z), math.sin(rot_z)
    local = [
        (-sx, -sy, -sz), (sx, -sy, -sz), (sx, sy, -sz), (-sx, sy, -sz),
        (-sx, -sy, sz), (sx, -sy, sz), (sx, sy, sz), (-sx, sy, sz),
    ]
    verts, cols = [], []
    for lx, ly, lz in local:
        rx = lx * cz - ly * sz_r
        ry = lx * sz_r + ly * cz
        verts.append(center + Vector((rx, ry, lz)))
        cols.append(col_low if lz < 0 else col_high)
    faces = [
        (0, 3, 2, 1), (4, 5, 6, 7),
        (0, 1, 5, 4), (1, 2, 6, 5),
        (2, 3, 7, 6), (3, 0, 4, 7),
    ]
    mb.add(verts, faces, cols)


def add_flat_stone(mb, center, rx, ry, h, col_side, col_top, sides=10):
    verts, cols, faces = [], [], []
    for k in range(sides):
        a = 2 * math.pi * k / sides
        verts.append(center + Vector((rx * math.cos(a), ry * math.sin(a), -h * 0.5)))
        cols.append(col_side)
    for k in range(sides):
        a = 2 * math.pi * k / sides
        verts.append(center + Vector((rx * 0.90 * math.cos(a), ry * 0.90 * math.sin(a), h * 0.5)))
        cols.append(col_top)
    top_c = len(verts)
    verts.append(center + Vector((0, 0, h * 0.56)))
    cols.append(col_top)
    for k in range(sides):
        k2 = (k + 1) % sides
        faces.append((k, k2, sides + k2, sides + k))
        faces.append((sides + k, sides + k2, top_c))
    mb.add(verts, faces, cols)


# ---------------------------------------------------------------- terrain height

POND_CENTER = Vector((3.2, -7.8, 0.0))  # tranquil lily pond tucked into the cozy back-right side
POND_RX, POND_RY = 2.45, 1.75


def pond_factor(x, y):
    dx = (x - POND_CENTER.x) / POND_RX
    dy = (y - POND_CENTER.y) / POND_RY
    return math.hypot(dx, dy)


def hill_z(x, y):
    r = math.hypot(x, y)
    ang = math.atan2(y, x)
    t = max(0.0, min(1.0, (r - 3.0) / 13.5))
    smooth = t * t * (3.0 - 2.0 * t)
    hills = (
        1.45 * smooth
        + 0.78 * smooth * math.sin(ang * 2.0 + 0.5)
        + 0.48 * smooth * math.cos(ang * 3.0 - 1.0)
        + 0.28 * smooth * math.sin(r * 0.26 + ang)
    )
    outer = max(0.0, (r - 17.5) / 16.5)
    distant = 2.5 * (outer ** 1.55) * (0.78 + 0.30 * math.sin(ang * 4.0 + 0.4))
    z = -2.42 + hills + distant
    # Soft gentle basin around the lily pond
    pf = pond_factor(x, y)
    if pf < 1.25:
        dip = 0.5 * (1.0 + math.cos(math.pi * min(1.0, pf / 1.25)))
        z -= 0.42 * dip
    return z


def path_distance(x, y):
    r = math.hypot(x, y)
    ang = math.atan2(y, x)
    path_r = 5.4 + 0.75 * math.sin(ang * 2.0 + 0.35)
    return abs(r - path_r)


# ---------------------------------------------------------------- sky, distant mountains & clouds

def build_sky_dome(coll, parent):
    mb = MeshBuilder()
    R = 48.0
    rings, sides = 36, 64

    c_nadir = hex_col("#a2d27e")
    c_horiz = hex_col("#fff4d4")
    c_low = hex_col("#a3e0ff")
    c_mid = hex_col("#52b1f5")
    c_zenith = hex_col("#2782db")
    sun_glow = hex_col("#fffce8")

    verts, cols, faces = [], [], []
    for i in range(rings + 1):
        th = math.pi * i / rings
        st, ct = math.sin(th), math.cos(th)
        for j in range(sides):
            ph = 2 * math.pi * j / sides
            n = Vector((st * math.cos(ph), st * math.sin(ph), ct))
            verts.append(n * R)
            z = n.z
            if z < -0.05:
                col = mix(c_horiz, c_nadir, min(1.0, (-z - 0.05) / 0.25))
            elif z < 0.13:
                col = mix(c_horiz, c_low, (z + 0.05) / 0.18)
            elif z < 0.46:
                col = mix(c_low, c_mid, (z - 0.13) / 0.33)
            else:
                col = mix(c_mid, c_zenith, (z - 0.46) / 0.54)

            sun_dot = max(0.0, n.dot(SUN_DIR))
            if sun_dot > 0.68:
                glow = ((sun_dot - 0.68) / 0.32) ** 2.2
                col = mix(col, sun_glow, glow * 0.90)
            cols.append(col)

    for i in range(rings):
        for j in range(sides):
            j2 = (j + 1) % sides
            faces.append((i * sides + j, (i + 1) * sides + j, (i + 1) * sides + j2, i * sides + j2))

    mb.add(verts, faces, cols)
    sky_mat = material("SkyDome", emission_vcol=True, emission_strength=1.0)
    mb.build("SkyDome", sky_mat, coll, parent=parent, smooth=True)

    sun_mb = MeshBuilder()
    add_ellipsoid(sun_mb, SUN_DIR * 43.0, (2.35, 2.35, 2.35), hex_col("#fff7cc"), hex_col("#ffffff"), rings=12, sides=20)
    sun_mat = material("SunDisc", emission_vcol=True, emission_strength=1.35)
    sun_mb.build("SunDisc", sun_mat, coll, parent=parent, smooth=True)


def build_distant_hills(coll, parent):
    """Soft atmospheric Studio Ghibli pastel blue-green distant mountain ring around 360° horizon."""
    mb = MeshBuilder()
    sides = 84
    r_inner = 34.0
    r_outer = 42.5
    c_base = hex_col("#84c48a")
    c_peak = hex_col("#8ec8c6")
    c_mist = hex_col("#bfe3e8")

    verts, cols, faces = [], [], []
    for k in range(sides):
        a = 2 * math.pi * k / sides
        ridge_h = (
            4.2
            + 2.4 * math.sin(a * 3.0 + 0.4)
            + 1.6 * math.cos(a * 5.0 - 1.2)
            + 1.1 * math.sin(a * 8.0 + 2.1)
        )
        verts.append(Vector((r_inner * math.cos(a), r_inner * math.sin(a), -1.0)))
        cols.append(c_base)
        verts.append(Vector(((r_inner + 3.5) * math.cos(a), (r_inner + 3.5) * math.sin(a), ridge_h)))
        cols.append(mix(c_peak, c_mist, min(1.0, max(0.0, (ridge_h - 3.0) / 5.5))))
        verts.append(Vector((r_outer * math.cos(a), r_outer * math.sin(a), -2.0)))
        cols.append(c_mist)

    for k in range(sides):
        k2 = (k + 1) % sides
        a0, a1, a2 = k * 3, k * 3 + 1, k * 3 + 2
        b0, b1, b2 = k2 * 3, k2 * 3 + 1, k2 * 3 + 2
        faces.append((a0, b0, b1, a1))
        faces.append((a1, b1, b2, a2))

    mb.add(verts, faces, cols)
    mat = material("DistantHills", emission_vcol=True, emission_strength=0.95)
    mb.build("DistantHills", mat, coll, parent=parent, smooth=True)


def build_clouds(rng, coll, parent):
    mb = MeshBuilder()
    c_shadow = hex_col("#bfd7f2")
    c_top = hex_col("#fffef8")

    n_clouds = 20
    for i in range(n_clouds):
        ang = 2 * math.pi * i / n_clouds + rng.uniform(-0.12, 0.12)
        dist = rng.uniform(26.5, 37.0)
        alt = rng.uniform(7.5, 15.5) if i % 2 == 0 else rng.uniform(11.8, 21.0)
        base = Vector((math.cos(ang) * dist, math.sin(ang) * dist, alt))
        tang = Vector((-math.sin(ang), math.cos(ang), 0.0))
        rad = Vector((math.cos(ang), math.sin(ang), 0.0))

        scale = rng.uniform(1.05, 1.75)
        puffs = [
            (0.0, 0.0, 0.85, 2.8, 2.1, 2.0),
            (-2.3, 0.2, 0.12, 2.25, 1.75, 1.48),
            (2.4, -0.1, 0.18, 2.35, 1.8, 1.52),
            (-4.2, 0.0, -0.28, 1.65, 1.35, 1.05),
            (4.3, 0.1, -0.22, 1.75, 1.4, 1.12),
            (-1.1, -0.35, 1.45, 1.85, 1.55, 1.62),
            (1.2, 0.3, 1.32, 1.9, 1.5, 1.52),
            (0.1, 0.15, 2.15, 1.48, 1.32, 1.32),
        ]
        for tx, ry_off, pz, rx, ry, rz in puffs:
            pos = base + tang * (tx * scale) + rad * (ry_off * scale) + Vector((0, 0, pz * scale))
            r_vec = (rx * scale * rng.uniform(0.92, 1.10),
                     ry * scale * rng.uniform(0.92, 1.10),
                     rz * scale * rng.uniform(0.92, 1.10))
            add_ellipsoid(mb, pos, r_vec, c_shadow, c_top, rings=10, sides=16)

    cloud_mat = material("GhibliClouds", emission_vcol=True, emission_strength=1.0)
    mb.build("Clouds", cloud_mat, coll, parent=parent, smooth=True)


# ---------------------------------------------------------------- meadow, path & tranquil pond

def build_meadow_terrain(coll, parent):
    mb = MeshBuilder()
    nr, na = 46, 76
    r_max = 36.0

    c_valley = hex_col("#4c9644")
    c_sunny = hex_col("#91cf55")
    c_gold = hex_col("#b5dd62")
    c_far = hex_col("#76ba78")
    c_path = hex_col("#e6d5ad")
    c_pond_bank = hex_col("#6c9460")

    verts, cols, faces = [], [], []
    verts.append(Vector((0.0, 0.0, hill_z(0.0, 0.0))))
    cols.append(c_sunny)

    for ir in range(1, nr + 1):
        frac = ir / nr
        r = r_max * (frac ** 1.42)
        for ia in range(na):
            ang = 2 * math.pi * ia / na
            x, y = r * math.cos(ang), r * math.sin(ang)
            z = hill_z(x, y)
            verts.append(Vector((x, y, z)))

            sun_patch = 0.5 + 0.5 * math.sin(x * 0.24 + 0.4) * math.cos(y * 0.22 - 0.3)
            elev = max(0.0, min(1.0, (z + 2.4) / 3.4))
            col = mix(c_valley, c_sunny, 0.35 + 0.45 * sun_patch + 0.2 * elev)
            if sun_patch > 0.72:
                col = mix(col, c_gold, (sun_patch - 0.72) / 0.28 * 0.42)
            if r > 17.5:
                col = mix(col, c_far, min(1.0, (r - 17.5) / 16.0) * 0.6)

            pd = path_distance(x, y)
            if pd < 0.78 and pond_factor(x, y) > 1.15:
                pf = 1.0 - (pd / 0.78) ** 2
                col = mix(col, c_path, pf * 0.76)
            if pond_factor(x, y) < 1.18:
                col = mix(col, c_pond_bank, 0.5)
            cols.append(col)

    for ia in range(na):
        ia2 = (ia + 1) % na
        faces.append((0, 1 + ia, 1 + ia2))
    for ir in range(nr - 1):
        row0 = 1 + ir * na
        row1 = 1 + (ir + 1) * na
        for ia in range(na):
            ia2 = (ia + 1) % na
            faces.append((row0 + ia, row1 + ia, row1 + ia2, row0 + ia2))

    mb.add(verts, faces, cols)
    mat = material("Meadow", roughness=0.86, vcol=True)
    mb.build("MeadowTerrain", mat, coll, parent=parent, smooth=True)


def build_pond(rng, coll, parent):
    """Serene sunlit garden pond with smooth stepping stones, green lily pads & pink water lilies."""
    mb_water = MeshBuilder()
    water_z = hill_z(POND_CENTER.x, POND_CENTER.y) + 0.24
    c_deep = hex_col("#4ea8d4")
    c_shallow = hex_col("#9ce6f5")
    sides = 28
    verts = [Vector((POND_CENTER.x, POND_CENTER.y, water_z))]
    cols = [c_deep]
    for k in range(sides):
        a = 2 * math.pi * k / sides
        wob = 1.0 + 0.08 * math.sin(a * 3.0 + 0.5)
        verts.append(Vector((POND_CENTER.x + POND_RX * 0.92 * wob * math.cos(a),
                             POND_CENTER.y + POND_RY * 0.92 * wob * math.sin(a), water_z)))
        cols.append(c_shallow)
    faces = [(0, 1 + k, 1 + (k + 1) % sides) for k in range(sides)]
    mb_water.add(verts, faces, cols)

    # Ring of smooth mossy river stones around the pond edge
    st_low, st_top = hex_col("#a69c8c"), hex_col("#dcd3c2")
    for k in range(22):
        a = 2 * math.pi * k / 22 + rng.uniform(-0.08, 0.08)
        wob = 1.0 + 0.08 * math.sin(a * 3.0 + 0.5)
        sx = POND_CENTER.x + POND_RX * 0.96 * wob * math.cos(a)
        sy = POND_CENTER.y + POND_RY * 0.96 * wob * math.sin(a)
        sz = water_z + 0.02
        add_ellipsoid(mb_water, Vector((sx, sy, sz)),
                      (rng.uniform(0.20, 0.34), rng.uniform(0.16, 0.28), rng.uniform(0.10, 0.17)),
                      st_low, st_top, rings=5, sides=8)

    # Floating lily pads & pastel pink water lilies
    pad_d, pad_l = hex_col("#2d783d"), hex_col("#68bd5c")
    lily_d, lily_l = hex_col("#f06c9b"), hex_col("#ffe6f0")
    for idx in range(7):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(0.15, 0.65)
        lx = POND_CENTER.x + POND_RX * r * math.cos(a)
        ly = POND_CENTER.y + POND_RY * r * math.sin(a)
        pr = rng.uniform(0.18, 0.28)
        add_flat_stone(mb_water, Vector((lx, ly, water_z + 0.025)), pr, pr * 0.92, 0.02, pad_d, pad_l, sides=10)
        if idx < 4:
            # Cute floating lotus / water lily blossom
            add_ellipsoid(mb_water, Vector((lx, ly, water_z + 0.07)), (0.09, 0.09, 0.06),
                          lily_d, lily_l, rings=4, sides=7)

    mat = material("GardenPond", roughness=0.18, vcol=True, emission_strength=0.06)
    mb_water.build("GardenPond", mat, coll, parent=parent, smooth=True)


def build_stepping_stones(rng, coll, parent):
    mb = MeshBuilder()
    c_side = hex_col("#c8b798")
    c_top = hex_col("#f5ebd4")
    for i in range(44):
        ang = 2 * math.pi * i / 44 + rng.uniform(-0.025, 0.025)
        r = 5.4 + 0.75 * math.sin(ang * 2.0 + 0.35) + rng.uniform(-0.15, 0.15)
        x, y = r * math.cos(ang), r * math.sin(ang)
        if pond_factor(x, y) < 1.15:
            continue
        z = hill_z(x, y) + 0.025
        add_flat_stone(mb, Vector((x, y, z)), rng.uniform(0.25, 0.37), rng.uniform(0.19, 0.28),
                       0.055, c_side, c_top, sides=10)
    mat = material("GardenStones", roughness=0.84, vcol=True)
    mb.build("SteppingStones", mat, coll, parent=parent, smooth=True)


# ---------------------------------------------------------------- overflowing 360° & back-hill flowers

def add_basal_leaves(mb_stems, base, rng, scale=1.0):
    g0, g1 = hex_col("#3a7c38"), hex_col("#7cc252")
    for _ in range(2):
        a = rng.uniform(0, 2 * math.pi)
        l = rng.uniform(0.14, 0.24) * scale
        w = l * 0.28
        d = Vector((math.cos(a), math.sin(a), 0))
        s = Vector((-d.y, d.x, 0))
        p0 = base
        p1 = base + d * (l * 0.55) + s * w + Vector((0, 0, l * 0.42))
        p2 = base + d * l + Vector((0, 0, l * 0.28))
        p3 = base + d * (l * 0.55) - s * w + Vector((0, 0, l * 0.42))
        mb_stems.add([p0, p1, p2, p3], [(0, 1, 2, 3)], [g0, g1, g1, g1])


def add_garden_flower(mb_petals, mb_stems, base, kind, rng, with_leaves=True, size_scale=1.0):
    stem_dark = hex_col("#3b7d36")
    stem_light = hex_col("#78bd50")
    lean_ang = rng.uniform(0, 2 * math.pi)
    lean = Vector((math.cos(lean_ang), math.sin(lean_ang), 0.0))

    if kind == "sunflower":
        h = rng.uniform(1.0, 1.58) * size_scale
        top = base + Vector((0, 0, h)) + lean * rng.uniform(0.06, 0.16)
        add_cylinder(mb_stems, base, top, 0.028 * size_scale, 0.018 * size_scale, stem_dark, stem_light, sides=6)
        if with_leaves:
            add_basal_leaves(mb_stems, base + Vector((0, 0, h * 0.35)), rng, scale=1.8 * size_scale)
        inward = Vector((-base.x, -base.y, 0.0))
        if inward.length > 0.01:
            inward.normalize()
        nrm = (inward * 0.65 + Vector((0, 0, 0.76))).normalized()
        ax1 = nrm.cross(Vector((0, 0, 1))).normalized()
        ax2 = nrm.cross(ax1).normalized()
        c_d0, c_d1 = hex_col("#4a2810"), hex_col("#7a461c")
        add_ellipsoid(mb_petals, top + nrm * 0.025, (0.115 * size_scale, 0.115 * size_scale, 0.06 * size_scale),
                      c_d0, c_d1, rings=4, sides=8)
        p_base, p_tip = hex_col("#f5a61b"), hex_col("#ffe852")
        for k in range(12):
            a = 2 * math.pi * k / 12
            rad = ax1 * math.cos(a) + ax2 * math.sin(a)
            side = -ax1 * math.sin(a) + ax2 * math.cos(a)
            p0 = top + rad * (0.08 * size_scale)
            p1 = top + rad * (0.22 * size_scale) + side * (0.056 * size_scale) + nrm * (0.025 * size_scale)
            p2 = top + rad * (0.31 * size_scale) + nrm * (0.01 * size_scale)
            p3 = top + rad * (0.22 * size_scale) - side * (0.056 * size_scale) + nrm * (0.025 * size_scale)
            mb_petals.add([p0, p1, p2, p3], [(0, 1, 2, 3)], [p_base, p_tip, p_tip, p_tip])
        return

    if kind == "lavender":
        h = rng.uniform(0.45, 0.76) * size_scale
        top = base + Vector((0, 0, h)) + lean * rng.uniform(0.03, 0.11)
        add_cylinder(mb_stems, base, top, 0.013, 0.008, stem_dark, stem_light, sides=5)
        lav_d = hex_col("#7c58c4")
        lav_l = hex_col("#d4b8ff")
        for tier in range(5):
            p = base.lerp(top, 0.48 + tier * 0.125)
            rb = 0.056 * size_scale * (1.0 - 0.11 * tier)
            add_ellipsoid(mb_petals, p, (rb, rb, rb * 1.45), lav_d, lav_l, rings=3, sides=6)
        return

    if kind == "tulip":
        h = rng.uniform(0.34, 0.58) * size_scale
        top = base + Vector((0, 0, h)) + lean * rng.uniform(0.02, 0.07)
        add_cylinder(mb_stems, base, top, 0.014, 0.010, stem_dark, stem_light, sides=5)
        if with_leaves:
            add_basal_leaves(mb_stems, base, rng, scale=1.0 * size_scale)
        palettes = [
            (hex_col("#e84e82"), hex_col("#ffc8de")),
            (hex_col("#f57c58"), hex_col("#ffdec2")),
            (hex_col("#f5c23b"), hex_col("#fff5b8")),
            (hex_col("#f594b8"), hex_col("#fff0f6")),
            (hex_col("#d46be8"), hex_col("#f4d6ff")),
        ]
        c0, c1 = rng.choice(palettes)
        for k in range(5):
            a = 2 * math.pi * k / 5 + rng.uniform(-0.1, 0.1)
            rad = Vector((math.cos(a), math.sin(a), 0))
            side = Vector((-math.sin(a), math.cos(a), 0))
            p0 = top + rad * (0.015 * size_scale)
            p1 = top + rad * (0.082 * size_scale) + side * (0.046 * size_scale) + Vector((0, 0, 0.088 * size_scale))
            p2 = top + rad * (0.072 * size_scale) + Vector((0, 0, 0.16 * size_scale))
            p3 = top + rad * (0.082 * size_scale) - side * (0.046 * size_scale) + Vector((0, 0, 0.088 * size_scale))
            mb_petals.add([p0, p1, p2, p3], [(0, 1, 2, 3)], [c0, c1, c1, c1])
        return

    h = rng.uniform(0.26, 0.62) * size_scale
    top = base + Vector((0, 0, h)) + lean * rng.uniform(0.03, 0.11)
    add_cylinder(mb_stems, base, top, 0.012, 0.008, stem_dark, stem_light, sides=5)
    if with_leaves and rng.random() < 0.4:
        add_basal_leaves(mb_stems, base, rng, scale=0.85 * size_scale)

    if kind == "daisy":
        n_petals = 8
        p_len = rng.uniform(0.12, 0.19) * size_scale
        p_wid = p_len * 0.36
        c_base, c_tip = hex_col("#f8f3e6"), hex_col("#ffffff")
        c_ct = hex_col("#ffe04a")
    elif kind == "bluebell":
        n_petals = 5
        p_len = rng.uniform(0.10, 0.16) * size_scale
        p_wid = p_len * 0.54
        c_base, c_tip = hex_col("#5caeff"), hex_col("#d9f2ff")
        c_ct = hex_col("#ffe56b")
    elif kind == "poppy":
        n_petals = 5
        p_len = rng.uniform(0.15, 0.23) * size_scale
        p_wid = p_len * 0.62
        c_base, c_tip = hex_col("#f25444"), hex_col("#ffb59e")
        c_ct = hex_col("#3d2214")
    else:
        n_petals = 6
        p_len = rng.uniform(0.14, 0.22) * size_scale
        p_wid = p_len * 0.52
        palettes = [
            (hex_col("#f5669c"), hex_col("#ffd6e7"), hex_col("#f5b02a")),
            (hex_col("#ff8863"), hex_col("#ffdec4"), hex_col("#eb9524")),
            (hex_col("#f7c834"), hex_col("#fff5ab"), hex_col("#d97e18")),
            (hex_col("#a68cf5"), hex_col("#e6dcff"), hex_col("#f5cc45")),
            (hex_col("#ff9cc2"), hex_col("#fff0f5"), hex_col("#ffce4f")),
            (hex_col("#fff0c8"), hex_col("#ffffff"), hex_col("#f2a629")),
        ]
        c_base, c_tip, c_ct = rng.choice(palettes)

    c_cd = scale_col(c_ct, 0.72)
    nrm = Vector((rng.uniform(-0.34, 0.34), rng.uniform(-0.34, 0.34), 1.0)).normalized()
    ax1 = nrm.cross(Vector((1, 0, 0))).normalized()
    ax2 = nrm.cross(ax1).normalized()

    add_ellipsoid(mb_petals, top + nrm * 0.015, (p_len * 0.28, p_len * 0.28, p_len * 0.18),
                  c_cd, c_ct, rings=3, sides=6)

    rot0 = rng.uniform(0, 2 * math.pi)
    for k in range(n_petals):
        a = rot0 + 2 * math.pi * k / n_petals
        radial = ax1 * math.cos(a) + ax2 * math.sin(a)
        side = -ax1 * math.sin(a) + ax2 * math.cos(a)
        p0 = top + radial * (p_len * 0.15)
        p1 = top + radial * (p_len * 0.62) + side * p_wid + nrm * (p_len * 0.18)
        p2 = top + radial * p_len + nrm * (p_len * 0.12)
        p3 = top + radial * (p_len * 0.62) - side * p_wid + nrm * (p_len * 0.18)
        mb_petals.add([p0, p1, p2, p3], [(0, 1, 2, 3)], [c_base, c_tip, c_tip, c_tip])


def build_garden_flowers_and_bushes(rng, coll, parent):
    """Lush overflowing flower beds everywhere — especially carpeting the back hills & horizons!"""
    mb_petals = MeshBuilder()
    mb_stems = MeshBuilder()
    mb_bushes = MeshBuilder()

    kinds = ["cosmos", "daisy", "lavender", "tulip", "bluebell", "poppy", "cosmos", "daisy"]

    # 1. Dense close & mid-garden flower beds all 360 degrees (96 blooming clusters!)
    for c_idx in range(96):
        ang = 2 * math.pi * c_idx / 96 + rng.uniform(-0.04, 0.04)
        r = rng.uniform(2.8, 17.5)
        cx, cy = r * math.cos(ang), r * math.sin(ang)
        if path_distance(cx, cy) < 0.72:
            r += 1.15
            cx, cy = r * math.cos(ang), r * math.sin(ang)
        if pond_factor(cx, cy) < 1.12:
            continue
        kind = kinds[c_idx % len(kinds)]
        # Slightly larger blooms further back so they stay lush & vivid from the center!
        sz = 1.0 if r < 9.5 else 1.25
        n_in_bed = rng.randint(11, 16)
        for _ in range(n_in_bed):
            ox = cx + rng.gauss(0, 0.78)
            oy = cy + rng.gauss(0, 0.78)
            if math.hypot(ox, oy) < 2.25 or path_distance(ox, oy) < 0.54 or pond_factor(ox, oy) < 1.08:
                continue
            oz = hill_z(ox, oy) - 0.02
            add_garden_flower(mb_petals, mb_stems, Vector((ox, oy, oz)), kind, rng,
                              with_leaves=(r < 8.5), size_scale=sz)

    # 2. Inner wildflower garland hugging the sunlit clearing right beneath the 3 Gerberas (r = 2.1 .. 4.4)
    for k in range(115):
        ang = 2 * math.pi * k / 115 + rng.uniform(-0.04, 0.04)
        r = rng.uniform(2.1, 4.35)
        x, y = r * math.cos(ang), r * math.sin(ang)
        z = hill_z(x, y) - 0.02
        kind = ["daisy", "cosmos", "tulip", "bluebell", "poppy", "lavender"][k % 6]
        add_garden_flower(mb_petals, mb_stems, Vector((x, y, z)), kind, rng, with_leaves=True)

    # 3. EXTRA lush flower fields on the back & far-back hills (r = 12 .. 25 all 360°, especially y > 0 & y < 0!)
    # Gives that sweeping "hillside covered in colorful flowers" look everywhere you drag & look!
    for f_idx in range(72):
        ang = 2 * math.pi * f_idx / 72 + rng.uniform(-0.05, 0.05)
        r = rng.uniform(12.5, 22.5)
        cx, cy = r * math.cos(ang), r * math.sin(ang)
        if pond_factor(cx, cy) < 1.15:
            continue
        kind = kinds[f_idx % len(kinds)]
        for _ in range(9):
            ox = cx + rng.gauss(0, 1.05)
            oy = cy + rng.gauss(0, 1.05)
            oz = hill_z(ox, oy) - 0.02
            add_garden_flower(mb_petals, mb_stems, Vector((ox, oy, oz)), kind, rng,
                              with_leaves=False, size_scale=1.42)

    # 4. Joyful Golden Sunflower Groves encircling the mid-back hills (12 clusters all 360°!)
    for s_idx in range(12):
        sf_ang_base = 2 * math.pi * s_idx / 12 + 0.25
        for _ in range(7):
            a = sf_ang_base + rng.uniform(-0.18, 0.18)
            r = rng.uniform(8.8, 15.2)
            x, y = r * math.cos(a), r * math.sin(a)
            if pond_factor(x, y) < 1.2:
                continue
            z = hill_z(x, y) - 0.03
            add_garden_flower(mb_petals, mb_stems, Vector((x, y, z)), "sunflower", rng,
                              with_leaves=(r < 11.5), size_scale=rng.uniform(1.0, 1.3))

    # 5. Vibrant pastel wildflower tapestry cushions blanketing the far rolling hills (r = 16 .. 31!)
    far_palettes = [
        (hex_col("#ff8eb8"), hex_col("#ffe3ef")),  # sakura pink sweep
        (hex_col("#ffdb4d"), hex_col("#fff8bd")),  # golden buttercup sweep
        (hex_col("#ae8ff5"), hex_col("#eee3ff")),  # fragrant lavender field
        (hex_col("#75c4ff"), hex_col("#dff4ff")),  # sky-blue nemophila field
        (hex_col("#ff9170"), hex_col("#ffe3d6")),  # coral-peach poppy field
        (hex_col("#fff0d4"), hex_col("#ffffff")),  # snowy chamomile sweep
    ]
    for f_i in range(130):
        ang = 2 * math.pi * f_i / 130 + rng.uniform(-0.05, 0.05)
        r = rng.uniform(15.5, 30.5)
        fx, fy = r * math.cos(ang), r * math.sin(ang)
        c0, c1 = far_palettes[f_i % len(far_palettes)]
        for _ in range(6):
            px = fx + rng.gauss(0, 1.15)
            py = fy + rng.gauss(0, 1.15)
            pz = hill_z(px, py) + 0.14
            rad = rng.uniform(0.28, 0.58)
            add_ellipsoid(mb_petals, Vector((px, py, pz)), (rad * 1.5, rad * 1.5, rad * 0.55),
                          c0, c1, rings=4, sides=7)

    # 6. Lush flowering hydrangea & rose bushes spilling with pastel blooms (48 bushes all around!)
    bush_dark = hex_col("#2f733b")
    bush_light = hex_col("#76bf54")
    hydrangea_palettes = [
        (hex_col("#6ea8f5"), hex_col("#d4ebff")),
        (hex_col("#f078a8"), hex_col("#ffdfec")),
        (hex_col("#ab8cf5"), hex_col("#ece3ff")),
        (hex_col("#ff9c78"), hex_col("#ffe8db")),
        (hex_col("#ffe8a3"), hex_col("#fffcf0")),
    ]
    for b_idx in range(48):
        ang = 2 * math.pi * b_idx / 48 + rng.uniform(-0.07, 0.07)
        r = rng.uniform(7.2, 21.5)
        bx, by = r * math.cos(ang), r * math.sin(ang)
        if pond_factor(bx, by) < 1.25:
            continue
        bz = hill_z(bx, by)
        bscale = rng.uniform(0.75, 1.32)
        for _ in range(4):
            off = Vector((rng.uniform(-0.5, 0.5) * bscale,
                          rng.uniform(-0.5, 0.5) * bscale,
                          rng.uniform(0.22, 0.56) * bscale))
            rad = (rng.uniform(0.48, 0.74) * bscale,
                   rng.uniform(0.48, 0.74) * bscale,
                   rng.uniform(0.36, 0.58) * bscale)
            add_ellipsoid(mb_bushes, Vector((bx, by, bz)) + off, rad, bush_dark, bush_light, rings=6, sides=10)
        hc0, hc1 = hydrangea_palettes[b_idx % len(hydrangea_palettes)]
        for _ in range(rng.randint(9, 14)):
            fa = rng.uniform(0, 2 * math.pi)
            fr = rng.uniform(0.16, 0.78) * bscale
            fz = rng.uniform(0.42, 0.88) * bscale
            fpos = Vector((bx + math.cos(fa) * fr, by + math.sin(fa) * fr, bz + fz))
            hr = rng.uniform(0.17, 0.27) * bscale
            add_ellipsoid(mb_petals, fpos, (hr, hr, hr * 0.85), hc0, hc1, rings=4, sides=7)

    # 7. Sunlit meadow grass tufts carpeting the ground
    g_dark = hex_col("#468f40")
    g_tip = hex_col("#a6db60")
    for _ in range(320):
        ang = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(1.8, 17.0)
        x, y = r * math.cos(ang), r * math.sin(ang)
        if path_distance(x, y) < 0.60 or pond_factor(x, y) < 1.12:
            continue
        z = hill_z(x, y) - 0.02
        for _ in range(3):
            ba = rng.uniform(0, 2 * math.pi)
            bh = rng.uniform(0.16, 0.34)
            bw = 0.032
            d = Vector((math.cos(ba), math.sin(ba), 0))
            s = Vector((-d.y, d.x, 0))
            p0 = Vector((x, y, z)) - s * bw
            p1 = Vector((x, y, z)) + s * bw
            p2 = Vector((x, y, z)) + d * (bh * 0.42) + Vector((0, 0, bh))
            mb_stems.add([p0, p1, p2], [(0, 1, 2)], [g_dark, g_dark, g_tip])

    petal_mat = material("GardenFlowers", roughness=0.46, vcol=True, emission_strength=0.08)
    stem_mat = material("GardenStems", roughness=0.72, vcol=True)
    bush_mat = material("GardenBushes", roughness=0.78, vcol=True)

    mb_petals.build("GardenFlowers", petal_mat, coll, parent=parent, smooth=True)
    mb_stems.build("GardenFoliage", stem_mat, coll, parent=parent, smooth=True)
    mb_bushes.build("GardenBushes", bush_mat, coll, parent=parent, smooth=True)


# ---------------------------------------------------------------- fences, 2 rose arches & bench

def build_fence_arch_and_bench(rng, coll, parent):
    mb = MeshBuilder()
    mb_arch_blooms = MeshBuilder()
    wood_dark = hex_col("#8f6544")
    wood_light = hex_col("#d9b186")

    # Three scenic curved wooden garden fence segments ringing the hillside
    for arc_start, arc_end, posts in [(0.15, 1.75, 11), (2.35, 3.65, 9), (4.05, 5.45, 10)]:
        pts = []
        for k in range(posts):
            t = k / (posts - 1)
            ang = arc_start + (arc_end - arc_start) * t
            r = 9.5 + 0.4 * math.sin(ang * 3.0)
            x, y = r * math.cos(ang), r * math.sin(ang)
            if pond_factor(x, y) < 1.25:
                continue
            z = hill_z(x, y)
            pts.append(Vector((x, y, z)))
            add_cylinder(mb, Vector((x, y, z - 0.12)), Vector((x, y, z + 0.88)),
                         0.064, 0.056, wood_dark, wood_light, sides=7)
        for a, b in zip(pts, pts[1:]):
            if (b - a).length > 3.2:
                continue
            for hz in (0.34, 0.68):
                add_cylinder(mb, a + Vector((0, 0, hz)), b + Vector((0, 0, hz)),
                             0.036, 0.036, wood_dark, wood_light, sides=6)

    # Charming rose-draped wooden garden arch on the back path only (keeping the space under the front sign wide open!)
    vine_d, vine_l = hex_col("#3a7c3c"), hex_col("#84c958")
    rose_pals = [
        (hex_col("#f26b9a"), hex_col("#ffd8e8")),
        (hex_col("#ff9675"), hex_col("#ffe4d4")),
        (hex_col("#ffe8b0"), hex_col("#fffdf5")),
        (hex_col("#b496ff"), hex_col("#efe8ff")),
    ]
    for a_ang in (4.42,):
        a_r = 5.4 + 0.75 * math.sin(a_ang * 2.0 + 0.35)
        ax, ay = a_r * math.cos(a_ang), a_r * math.sin(a_ang)
        az = hill_z(ax, ay)
        rad_v = Vector((math.cos(a_ang), math.sin(a_ang), 0))
        span_w, arch_h = 1.08, 2.2
        arch_pts = []
        for k in range(15):
            u = k / 14
            if u < 0.25:
                p = Vector((ax, ay, az - 0.1)) - rad_v * span_w + Vector((0, 0, (u / 0.25) * arch_h))
            elif u > 0.75:
                p = Vector((ax, ay, az - 0.1)) + rad_v * span_w + Vector((0, 0, ((1 - u) / 0.25) * arch_h))
            else:
                th = math.pi * (1.0 - (u - 0.25) / 0.5)
                p = Vector((ax, ay, az + arch_h - 0.1)) + rad_v * (span_w * math.cos(th)) + Vector((0, 0, span_w * 0.85 * math.sin(th)))
            arch_pts.append(p)
        add_tube(mb, arch_pts, [0.068] * len(arch_pts), [wood_light] * len(arch_pts), sides=8, cap_top=False)
        for p in arch_pts[2:-2]:
            for _ in range(3):
                off = Vector((rng.uniform(-0.18, 0.18), rng.uniform(-0.18, 0.18), rng.uniform(-0.12, 0.18)))
                add_ellipsoid(mb_arch_blooms, p + off, (0.20, 0.20, 0.17), vine_d, vine_l, rings=5, sides=8)
            rc0, rc1 = rng.choice(rose_pals)
            for _ in range(2):
                off = Vector((rng.uniform(-0.22, 0.22), rng.uniform(-0.22, 0.22), rng.uniform(-0.10, 0.22)))
                add_ellipsoid(mb_arch_blooms, p + off, (0.12, 0.12, 0.10), rc0, rc1, rings=4, sides=7)

    # Cozy wooden garden bench overlooking the back garden & pond
    for b_ang, b_r in [(-0.82, 7.2), (2.45, 7.6)]:
        bx, by = b_r * math.cos(b_ang), b_r * math.sin(b_ang)
        if pond_factor(bx, by) < 1.3:
            continue
        bz = hill_z(bx, by)
        face_rot = b_ang + math.pi * 0.5
        add_box(mb, Vector((bx, by, bz + 0.46)), (1.6, 0.54, 0.07), face_rot, wood_dark, wood_light)
        back_off = Vector((math.cos(b_ang) * 0.25, math.sin(b_ang) * 0.25, 0.84))
        add_box(mb, Vector((bx, by, bz)) + back_off, (1.6, 0.07, 0.36), face_rot, wood_dark, wood_light)
        tang = Vector((-math.sin(b_ang), math.cos(b_ang), 0.0))
        for sgn in (-0.64, 0.64):
            leg_base = Vector((bx, by, bz)) + tang * sgn
            add_box(mb, leg_base + Vector((0, 0, 0.23)), (0.09, 0.50, 0.48), face_rot, wood_dark, wood_light)

    wood_mat = material("GardenWood", roughness=0.78, vcol=True)
    bloom_mat = material("ArchBlooms", roughness=0.58, vcol=True, emission_strength=0.06)
    mb.build("FenceAndBench", wood_mat, coll, parent=parent, smooth=False)
    mb_arch_blooms.build("ArchBlooms", bloom_mat, coll, parent=parent, smooth=True)


# ---------------------------------------------------------------- 3D wooden garden welcome sign

def build_garden_sign(rng, coll, parent):
    """
    Cozy Minecraft / Studio Ghibli-inspired 3D oak wooden plank garden signpost
    planted in the sunny meadow directly behind the 3 Gerberas so the greeting &
    instructions appear physically carved into the 3D garden instead of floating UI text!
    """
    mb_sign = MeshBuilder()
    mb_smooth = MeshBuilder()

    # In Blender Z-up -> glTF Y-up: Blender (x, y, z) => Three.js (x, z, -y)
    # Place at Blender y = +4.65 (Three.js z = -4.65), facing -Y (Three.js +Z toward camera).
    sy = 4.65
    board_z = 2.62          # vertical center of wooden signboard (sits cleanly above the 3 Gerberas!)
    board_w = 5.15          # wide wooden plank board
    board_h = 1.24          # generous room for title + subtitle
    board_d = 0.16          # chunky tactile wooden plank thickness
    ground_z = hill_z(0.0, sy) - 0.18

    # Warm oak wood palette inspired by cozy Minecraft oak signs
    plank_shades = [
        (hex_col("#c49054"), hex_col("#deb276")),
        (hex_col("#cca064"), hex_col("#e8c38c")),
        (hex_col("#be8b50"), hex_col("#d9aa6e")),
        (hex_col("#cfa266"), hex_col("#ebc791")),
        (hex_col("#c28e52"), hex_col("#dfb378")),
    ]
    frame_dark, frame_light = hex_col("#7d5232"), hex_col("#a8744a")
    post_dark, post_light = hex_col("#6c4529"), hex_col("#9c6b45")
    iron_dark, iron_light = hex_col("#3a3638"), hex_col("#635e62")
    ivy_d, ivy_l = hex_col("#2f7339"), hex_col("#80c756")
    rose_d, rose_l = hex_col("#ef6c9a"), hex_col("#ffe0ed")
    lantern_low, lantern_high = hex_col("#ffd166"), hex_col("#fff8d6")

    # 1. Five horizontal oak planks with subtle recessed seam gaps (authentic wooden sign look!)
    n_planks = 5
    plank_h = (board_h - 0.08) / n_planks
    for k in range(n_planks):
        pz = (board_z - (board_h - 0.08) * 0.5) + (k + 0.5) * plank_h
        c0, c1 = plank_shades[k % len(plank_shades)]
        # Slightly varied plank widths/depths for handcrafted wood charm
        add_box(mb_sign, Vector((0.0, sy, pz)), (board_w - 0.14, board_d, plank_h - 0.014), 0.0, c0, c1)

    # Solid warm oak core behind seams so no sky leaks between plank grooves
    add_box(mb_sign, Vector((0.0, sy + 0.01, board_z)), (board_w - 0.16, board_d * 0.65, board_h - 0.10),
            0.0, frame_dark, frame_light)

    # 2. Beveled dark-oak outer trim frame framing all 4 edges of the signboard
    frame_t = 0.09
    frame_d = board_d + 0.06
    add_box(mb_sign, Vector((0.0, sy, board_z + board_h * 0.5)), (board_w + 0.16, frame_d, frame_t), 0.0, frame_dark, frame_light)
    add_box(mb_sign, Vector((0.0, sy, board_z - board_h * 0.5)), (board_w + 0.12, frame_d, frame_t), 0.0, frame_dark, frame_light)
    add_box(mb_sign, Vector((-board_w * 0.5, sy, board_z)), (frame_t, frame_d, board_h + 0.04), 0.0, frame_dark, frame_light)
    add_box(mb_sign, Vector((board_w * 0.5, sy, board_z)), (frame_t, frame_d, board_h + 0.04), 0.0, frame_dark, frame_light)

    # Small dark-iron corner brackets / bolts on front & back corners
    for sx in (-board_w * 0.48, board_w * 0.48):
        for sz in (board_z - board_h * 0.46, board_z + board_h * 0.46):
            add_box(mb_sign, Vector((sx, sy - frame_d * 0.5 - 0.01, sz)), (0.14, 0.03, 0.14), 0.0, iron_dark, iron_light)
            add_box(mb_sign, Vector((sx, sy + frame_d * 0.5 + 0.01, sz)), (0.14, 0.03, 0.14), 0.0, iron_dark, iron_light)

    # 3. Twin sturdy timber posts planted cleanly into the sunlit meadow behind the bouquet
    post_x = board_w * 0.39
    post_top = board_z + board_h * 0.5 + 0.24
    post_h = post_top - ground_z
    for sgn in (-1.0, 1.0):
        px = sgn * post_x
        add_box(mb_sign, Vector((px, sy + 0.06, ground_z + post_h * 0.5)), (0.20, 0.20, post_h), 0.0, post_dark, post_light)
        # Cute stepped wooden cap finial atop each post
        add_box(mb_sign, Vector((px, sy + 0.06, post_top + 0.05)), (0.28, 0.28, 0.10), 0.0, frame_dark, frame_light)
        # Mossy cobblestone collar around each post base
        for k in range(5):
            a = 2 * math.pi * k / 5 + rng.uniform(-0.2, 0.2)
            add_ellipsoid(mb_smooth, Vector((px + math.cos(a) * 0.22, sy + 0.06 + math.sin(a) * 0.22, ground_z + 0.20)),
                          (0.14, 0.14, 0.10), hex_col("#91887c"), hex_col("#cdc4b4"), rings=5, sides=8)
        # Diagonal timber knee brace supporting the underside of the signboard
        b0 = Vector((px, sy + 0.05, board_z - board_h * 0.5 - 0.55))
        b1 = Vector((px - sgn * 0.52, sy + 0.05, board_z - board_h * 0.5 - 0.02))
        add_cylinder(mb_sign, b0, b1, 0.065, 0.065, post_dark, post_light, sides=6)

    # 4. Cozy wooden lantern arm + warm glowing hanging lantern on the right post!
    arm_z = board_z + board_h * 0.5 + 0.08
    arm_x0 = post_x + 0.08
    arm_x1 = post_x + 0.88
    add_box(mb_sign, Vector(((arm_x0 + arm_x1) * 0.5, sy + 0.06, arm_z)), (arm_x1 - arm_x0, 0.10, 0.10),
            0.0, post_dark, post_light)
    # Little diagonal bracket under lantern arm
    add_cylinder(mb_sign, Vector((post_x + 0.08, sy + 0.06, arm_z - 0.42)),
                 Vector((post_x + 0.48, sy + 0.06, arm_z - 0.02)), 0.04, 0.04, post_dark, post_light, sides=6)
    # Chain & glowing warm lantern hanging cleanly beside the right corner of the sign
    lx = arm_x1 - 0.10
    add_cylinder(mb_sign, Vector((lx, sy + 0.06, arm_z - 0.04)), Vector((lx, sy + 0.06, arm_z - 0.34)),
                 0.018, 0.018, iron_dark, iron_light, sides=6)
    add_box(mb_sign, Vector((lx, sy + 0.06, arm_z - 0.36)), (0.24, 0.24, 0.06), 0.0, iron_dark, iron_light)
    add_box(mb_sign, Vector((lx, sy + 0.06, arm_z - 0.56)), (0.18, 0.18, 0.32), 0.0, lantern_low, lantern_high)
    add_box(mb_sign, Vector((lx, sy + 0.06, arm_z - 0.74)), (0.22, 0.22, 0.05), 0.0, iron_dark, iron_light)

    # 5. Lush climbing vines, delicate pointed leaves, cascading pink wisteria-style tendrils,
    #    and sculpted multi-petal pink/peach/cream flowers framing the wooden signpost!
    vine_stem_d, vine_stem_l = hex_col("#3b7338"), hex_col("#6da852")
    pink_vine_d, pink_vine_l = hex_col("#b8587b"), hex_col("#f29cb8")
    leaf_d, leaf_l = hex_col("#32783c"), hex_col("#82cc58")
    sign_flower_pals = [
        (hex_col("#ee5d92"), hex_col("#ffd8e8"), hex_col("#ffe066")),  # vibrant sakura pink
        (hex_col("#ff88b2"), hex_col("#fff0f6"), hex_col("#ffd859")),  # soft blush pink
        (hex_col("#ff8f72"), hex_col("#ffe3d6"), hex_col("#ffdc64")),  # warm coral-peach
        (hex_col("#f7c8dc"), hex_col("#ffffff"), hex_col("#f2b642")),  # pale pink-white
    ]

    def add_vine_leaf(pos, direction, scale=1.0):
        d = direction.normalized()
        up = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
        side = d.cross(up).normalized()
        nrm = side.cross(d).normalized()
        l = 0.22 * scale
        w = 0.085 * scale
        p0 = pos
        p1 = pos + d * (l * 0.48) + side * w + nrm * (0.025 * scale)
        p2 = pos + d * l - nrm * (0.015 * scale)
        p3 = pos + d * (l * 0.48) - side * w + nrm * (0.025 * scale)
        mb_smooth.add([p0, p1, p2, p3], [(0, 1, 2, 3)], [leaf_d, leaf_l, leaf_l, leaf_l])

    def add_sign_blossom(center, normal_dir, size=0.14):
        """Sculpted 6-petal pink/blush blossom with golden heart facing outward."""
        nrm = normal_dir.normalized()
        ref = Vector((0, 0, 1)) if abs(nrm.z) < 0.9 else Vector((1, 0, 0))
        ax1 = nrm.cross(ref).normalized()
        ax2 = nrm.cross(ax1).normalized()
        c0, c1, c_ct = rng.choice(sign_flower_pals)
        c_cd = scale_col(c_ct, 0.72)
        add_ellipsoid(mb_smooth, center + nrm * (size * 0.14), (size * 0.30, size * 0.30, size * 0.20),
                      c_cd, c_ct, rings=4, sides=7)
        rot0 = rng.uniform(0, 2 * math.pi)
        for k in range(6):
            a = rot0 + 2 * math.pi * k / 6
            rad = ax1 * math.cos(a) + ax2 * math.sin(a)
            side = -ax1 * math.sin(a) + ax2 * math.cos(a)
            p0 = center + rad * (size * 0.16)
            p1 = center + rad * (size * 0.62) + side * (size * 0.48) + nrm * (size * 0.16)
            p2 = center + rad * size + nrm * (size * 0.08)
            p3 = center + rad * (size * 0.62) - side * (size * 0.48) + nrm * (size * 0.16)
            mb_smooth.add([p0, p1, p2, p3], [(0, 1, 2, 3)], [c0, c1, c1, c1])

    # A) Twisting climbing vines spiraling up BOTH wooden posts from the meadow up to the signboard!
    for sgn in (-1.0, 1.0):
        px = sgn * post_x
        v_pts = []
        steps = 22
        for k in range(steps):
            u = k / (steps - 1)
            vz = ground_z + 0.15 + u * (post_top - ground_z - 0.10)
            theta = u * math.pi * 4.5 * sgn + (0.4 if sgn < 0 else 2.2)
            vr = 0.155
            v_pts.append(Vector((px + math.cos(theta) * vr, sy + 0.06 + math.sin(theta) * vr, vz)))
        radii = [0.028 * (1.0 - 0.35 * (k / (steps - 1))) for k in range(steps)]
        cols = [mix(vine_stem_d, vine_stem_l, k / (steps - 1)) for k in range(steps)]
        add_tube(mb_smooth, v_pts, radii, cols, sides=6, cap_top=True)

        # Leaves & pink flowers blooming along the climbing post vines
        for k in range(2, steps, 2):
            pt = v_pts[k]
            out = Vector((pt.x - px, pt.y - (sy + 0.06), 0.15)).normalized()
            add_vine_leaf(pt, out + Vector((rng.uniform(-0.4, 0.4), -0.35, rng.uniform(0.1, 0.5))),
                          scale=rng.uniform(0.85, 1.25))
            if k % 2 == 0:
                blossom_nrm = (out * 0.65 + Vector((0, -0.75, 0.15))).normalized()
                add_sign_blossom(pt + out * 0.05, blossom_nrm, size=rng.uniform(0.11, 0.165))

    # B) Graceful flowering pink-and-green vine garland draping across the TOP rim of the signboard!
    top_z = board_z + board_h * 0.5 + 0.04
    garland_pts = []
    g_steps = 26
    for k in range(g_steps):
        u = k / (g_steps - 1)
        gx = -board_w * 0.52 + u * (board_w * 1.04)
        # Gentle organic wave hugging the top wooden rail (keeping all lettering 100% clear!)
        gy = sy - 0.085 - 0.035 * math.sin(u * math.pi * 5.0)
        gz = top_z + 0.04 * math.sin(u * math.pi * 4.0) + 0.025 * math.cos(u * math.pi * 2.0)
        garland_pts.append(Vector((gx, gy, gz)))
    add_tube(mb_smooth, garland_pts, [0.024] * g_steps,
             [mix(pink_vine_d, pink_vine_l, abs(2 * (k / (g_steps - 1)) - 1)) for k in range(g_steps)],
             sides=6, cap_top=True)
    # Second woven green vine intertwined along the top rail
    garland_pts2 = [
        p + Vector((0.0, 0.03 * math.cos(i * 0.9), 0.035 * math.sin(i * 0.9 + 1.0)))
        for i, p in enumerate(garland_pts)
    ]
    add_tube(mb_smooth, garland_pts2, [0.020] * g_steps,
             [mix(vine_stem_d, vine_stem_l, k / (g_steps - 1)) for k in range(g_steps)],
             sides=6, cap_top=True)

    for i, pt in enumerate(garland_pts):
        # Denser blossoms at corners & gentle accent blooms across the top rail
        u = i / (g_steps - 1)
        is_corner = u < 0.24 or u > 0.76
        add_vine_leaf(pt, Vector((rng.uniform(-0.5, 0.5), -0.65, rng.uniform(0.25, 0.85))),
                      scale=rng.uniform(0.85, 1.3))
        if is_corner or i % 2 == 0:
            add_sign_blossom(
                pt + Vector((rng.uniform(-0.05, 0.05), -0.05, rng.uniform(-0.02, 0.07))),
                Vector((rng.uniform(-0.22, 0.22), -0.92, rng.uniform(0.1, 0.35))),
                size=rng.uniform(0.13, 0.19) if is_corner else rng.uniform(0.10, 0.145),
            )

    # C) Cascading hanging pink blossom & wisteria tendrils trailing softly off the outer edges & lantern arm!
    hang_specs = [
        (-board_w * 0.51, sy - 0.07, top_z - 0.02, 0.92),
        (-board_w * 0.46, sy - 0.08, top_z - 0.01, 0.56),
        (board_w * 0.50, sy - 0.07, top_z - 0.02, 0.84),
        (post_x + 0.46, sy + 0.02, arm_z - 0.02, 0.58),
    ]
    for hx, hy, hz, hlen in hang_specs:
        h_pts = []
        h_n = 10
        for k in range(h_n):
            u = k / (h_n - 1)
            h_pts.append(Vector((
                hx + math.sin(u * math.pi * 2.2) * 0.07,
                hy - 0.02 * math.sin(u * math.pi),
                hz - u * hlen,
            )))
        add_tube(mb_smooth, h_pts, [0.016 * (1.0 - 0.55 * (k / (h_n - 1))) for k in range(h_n)],
                 [mix(pink_vine_d, pink_vine_l, k / (h_n - 1)) for k in range(h_n)], sides=5, cap_top=True)
        for k in range(1, h_n):
            pt = h_pts[k]
            s_taper = 1.0 - 0.42 * (k / (h_n - 1))
            if k % 2 == 1:
                add_vine_leaf(pt, Vector((rng.uniform(-0.7, 0.7), -0.5, -0.55)), scale=0.8 * s_taper)
            # Soft cascading pink blossom buds hanging like sakura/wisteria bells!
            add_sign_blossom(pt + Vector((0, -0.04, 0)), Vector((rng.uniform(-0.3, 0.3), -0.92, -0.15)),
                             size=0.135 * s_taper)

    # D) Lush pink, blush & cream flower clusters hugging the stone base of both wooden posts!
    for sgn in (-1.0, 1.0):
        px = sgn * post_x
        for k in range(9):
            a = 2 * math.pi * k / 9 + rng.uniform(-0.18, 0.18)
            r = rng.uniform(0.22, 0.55)
            fx, fy = px + math.cos(a) * r, sy + 0.06 + math.sin(a) * r
            fz = hill_z(fx, fy)
            fh = rng.uniform(0.22, 0.46)
            top_f = Vector((fx, fy, fz + fh))
            add_cylinder(mb_smooth, Vector((fx, fy, fz - 0.02)), top_f, 0.012, 0.008, vine_stem_d, vine_stem_l, sides=5)
            add_vine_leaf(Vector((fx, fy, fz + 0.05)), Vector((math.cos(a), math.sin(a), 0.65)), scale=0.9)
            add_sign_blossom(top_f, Vector((math.cos(a) * 0.25, -0.55, 0.80)), size=rng.uniform(0.11, 0.16))

    # Export exact anchor Empty centered on the signboard so Three.js mounts the carved lettering cleanly!
    anchor = empty("SignBoardAnchor", coll, parent=parent)
    anchor.location = Vector((0.0, sy, board_z))

    sign_mat = material("GardenSignWood", roughness=0.72, vcol=True, emission_strength=0.05)
    detail_mat = material("GardenSignDetails", roughness=0.52, vcol=True, emission_strength=0.08)
    mb_sign.build("GardenSign", sign_mat, coll, parent=parent, smooth=False)
    mb_smooth.build("GardenSignDetails", detail_mat, coll, parent=parent, smooth=True)


# ---------------------------------------------------------------- lush trees, sakura trees & hillside cottages

def add_cottage(mb_cottage, mb_smooth, cx, cy, c_rot, scale, roof_low, roof_high, shutter_col, rng):
    """Detailed Studio Ghibli storybook cottage with stone base, half-timbering, tiled roof,
    dormer window, covered porch, arched door, shuttered mullioned windows with flower boxes,
    stone chimney with rising wisps, and climbing roses — detailed on all 4 sides!"""
    cz = hill_z(cx, cy) - 0.22 * scale
    wall_low, wall_high = hex_col("#ede0c8"), hex_col("#fffbf0")
    stone_low, stone_high = hex_col("#8f8679"), hex_col("#c8bfb0")
    timber_dark, timber_light = hex_col("#543828"), hex_col("#855d42")
    door_dark, door_light = hex_col("#754830"), hex_col("#ab724e")
    shutter_low, shutter_high = scale_col(shutter_col, 0.78), shutter_col
    win_glow_low, win_glow_high = hex_col("#ffd875"), hex_col("#fff8cc")
    lantern_col = hex_col("#fff2a8")
    ivy_d, ivy_l = hex_col("#2f7238"), hex_col("#7ec654")
    rose_d, rose_l = hex_col("#ed6896"), hex_col("#ffdfec")

    cz_r, sz_r = math.cos(c_rot), math.sin(c_rot)

    def rpt(lx, ly, lz):
        lx, ly, lz = lx * scale, ly * scale, lz * scale
        return Vector((cx + lx * cz_r - ly * sz_r, cy + lx * sz_r + ly * cz_r, cz + lz))

    def box_local(lx, ly, lz, sx, sy, sz, c0, c1):
        add_box(mb_cottage, rpt(lx, ly, lz), (sx * scale, sy * scale, sz * scale), c_rot, c0, c1)

    # 1. Mossy cobblestone foundation plinth + main cream stucco walls + gable triangles
    box_local(0.0, 0.0, 0.22, 3.62, 2.86, 0.56, stone_low, stone_high)
    box_local(0.0, 0.0, 1.38, 3.44, 2.68, 1.98, wall_low, wall_high)

    # Triangular cream gable walls closing both left/right ends cleanly under the pitched roof
    gw, gd, geave, gridge = 1.72, 1.34, 2.34, 3.92
    for sgn in (-1.0, 1.0):
        gv = [rpt(sgn * gw, -gd, geave), rpt(sgn * gw, gd, geave), rpt(sgn * gw, 0.0, gridge)]
        gfaces = [(0, 1, 2)] if sgn > 0 else [(1, 0, 2)]
        mb_cottage.add(gv, gfaces, [wall_low, wall_low, wall_high])

    # 2. Half-timbered Studio Ghibli oak beams (corners, belt beam, eaves trim, gable frame)
    for sx in (-1.71, 1.71):
        for sy in (-1.33, 1.33):
            box_local(sx, sy, 1.40, 0.16, 0.16, 2.02, timber_dark, timber_light)
    # Horizontal mid & upper timber trim bands on all 4 sides
    for hz in (0.52, 2.34):
        box_local(0.0, -1.35, hz, 3.56, 0.10, 0.13, timber_dark, timber_light)
        box_local(0.0, 1.35, hz, 3.56, 0.10, 0.13, timber_dark, timber_light)
        box_local(-1.73, 0.0, hz, 0.10, 2.80, 0.13, timber_dark, timber_light)
        box_local(1.73, 0.0, hz, 0.10, 2.80, 0.13, timber_dark, timber_light)
    # Vertical gable-end timber struts
    for sx in (-1.74, 1.74):
        box_local(sx, 0.0, 3.05, 0.10, 0.14, 1.45, timber_dark, timber_light)
        box_local(sx, -0.65, 2.75, 0.10, 0.12, 0.85, timber_dark, timber_light)
        box_local(sx, 0.65, 2.75, 0.10, 0.12, 0.85, timber_dark, timber_light)

    # 3. Generous overhanging pitched roof with stepped terracotta tile courses & timber rafters!
    rw, rd, eave_z, ridge_z = 2.12, 1.76, 2.18, 4.02
    # Main solid roof prism
    rv = [
        rpt(-rw, -rd, eave_z), rpt(rw, -rd, eave_z), rpt(rw, rd, eave_z), rpt(-rw, rd, eave_z),
        rpt(-rw, 0.0, ridge_z), rpt(rw, 0.0, ridge_z),
    ]
    rcols = [roof_low, roof_low, roof_low, roof_low, roof_high, roof_high]
    rfaces = [(0, 1, 5, 4), (2, 3, 4, 5), (3, 0, 4), (1, 2, 5), (0, 3, 2, 1)]
    mb_cottage.add(rv, rfaces, rcols)

    # Stepped overlapping tile courses along BOTH front and back roof slopes (rich sunlight catch!)
    for row in range(5):
        u = (row + 0.5) / 5.0
        y_off = rd * (1.0 - u)
        z_off = eave_z + (ridge_z - eave_z) * u + 0.055
        tile_c0 = mix(roof_low, roof_high, u * 0.75)
        tile_c1 = mix(roof_low, roof_high, min(1.0, u + 0.25))
        for sgn_y in (-1.0, 1.0):
            box_local(0.0, sgn_y * y_off, z_off, rw * 2.02, 0.36, 0.075, tile_c0, tile_c1)
    # Warm ridge cap beam along roof peak
    box_local(0.0, 0.0, ridge_z + 0.04, rw * 2.04, 0.22, 0.16, roof_low, roof_high)
    # Exposed wooden rafter tails peeking under front & back eaves
    for kx in range(7):
        rx = -1.85 + kx * (3.70 / 6.0)
        box_local(rx, -rd + 0.08, eave_z - 0.06, 0.11, 0.28, 0.11, timber_dark, timber_light)
        box_local(rx, rd - 0.08, eave_z - 0.06, 0.11, 0.28, 0.11, timber_dark, timber_light)

    # 4. Charming pitched roof dormer jutting out of the front slope!
    box_local(0.0, -0.95, 3.05, 1.04, 0.92, 0.78, wall_low, wall_high)
    # Dormer pitched gable roof
    dw, dd_f, dd_b, de_z, dr_z = 0.68, -1.52, -0.45, 3.40, 3.92
    dv = [
        rpt(-dw, dd_f, de_z), rpt(dw, dd_f, de_z), rpt(dw, dd_b, de_z), rpt(-dw, dd_b, de_z),
        rpt(0.0, dd_f, dr_z), rpt(0.0, dd_b, dr_z),
    ]
    dcols = [roof_low, roof_low, roof_low, roof_low, roof_high, roof_high]
    dfaces = [(0, 4, 5, 3), (4, 1, 2, 5), (0, 1, 4), (2, 3, 5), (0, 3, 2, 1)]
    mb_cottage.add(dv, dfaces, dcols)
    # Dormer glowing mullioned window
    box_local(0.0, -1.42, 3.06, 0.56, 0.08, 0.54, timber_dark, timber_light)
    box_local(0.0, -1.44, 3.06, 0.44, 0.07, 0.42, win_glow_low, win_glow_high)
    box_local(0.0, -1.47, 3.06, 0.04, 0.04, 0.44, timber_dark, timber_light)
    box_local(0.0, -1.47, 3.06, 0.46, 0.04, 0.04, timber_dark, timber_light)

    # 5. Welcoming covered wooden porch + stone steps + arched plank front door + porch lantern!
    # Stone stoop & steps
    box_local(0.0, -1.78, 0.16, 1.48, 0.92, 0.34, stone_low, stone_high)
    box_local(0.0, -2.28, 0.07, 1.18, 0.36, 0.18, stone_low, stone_high)
    # Porch timber posts & railing
    for sx in (-0.64, 0.64):
        box_local(sx, -2.14, 1.08, 0.12, 0.12, 1.56, timber_dark, timber_light)
    # Sloped porch canopy roof
    pw, py0, py1, pz0, pz1 = 0.88, -1.32, -2.34, 2.08, 1.78
    pv = [
        rpt(-pw, py1, pz1), rpt(pw, py1, pz1), rpt(pw, py0, pz0), rpt(-pw, py0, pz0),
        rpt(-pw, py1, pz1 + 0.12), rpt(pw, py1, pz1 + 0.12), rpt(pw, py0, pz0 + 0.12), rpt(-pw, py0, pz0 + 0.12),
    ]
    pfaces = [(4, 5, 6, 7), (0, 3, 2, 1), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    mb_cottage.add(pv, pfaces, [roof_low] * 4 + [roof_high] * 4)
    # Warm timber front door with upper arch trim & brass knob
    box_local(0.0, -1.36, 1.06, 0.84, 0.10, 1.48, timber_dark, timber_light)
    box_local(0.0, -1.39, 1.04, 0.68, 0.09, 1.36, door_dark, door_light)
    box_local(0.0, -1.42, 1.36, 0.30, 0.06, 0.32, win_glow_low, win_glow_high)
    add_ellipsoid(mb_cottage, rpt(0.24, -1.45, 0.96), (0.045 * scale, 0.045 * scale, 0.045 * scale),
                  hex_col("#b88228"), hex_col("#ffe075"), rings=4, sides=7)
    # Cute hanging glowing porch lantern beside door
    box_local(0.52, -1.52, 1.56, 0.05, 0.24, 0.05, timber_dark, timber_light)
    add_ellipsoid(mb_cottage, rpt(0.52, -1.62, 1.42), (0.09 * scale, 0.09 * scale, 0.13 * scale),
                  hex_col("#ffcf5e"), lantern_col, rings=5, sides=8)

    # 6. Helper for shuttered mullioned windows + overflowing flower boxes!
    def add_window(wx, wy, wz, face_axis="front"):
        if face_axis in ("front", "back"):
            sgn = -1.0 if face_axis == "front" else 1.0
            box_local(wx, wy + sgn * 0.02, wz, 0.72, 0.10, 0.76, timber_dark, timber_light)
            box_local(wx, wy + sgn * 0.05, wz, 0.58, 0.08, 0.62, win_glow_low, win_glow_high)
            # Cross mullions
            box_local(wx, wy + sgn * 0.08, wz, 0.045, 0.05, 0.64, timber_dark, timber_light)
            box_local(wx, wy + sgn * 0.08, wz, 0.60, 0.05, 0.045, timber_dark, timber_light)
            # Cute painted wooden shutters flanking window
            box_local(wx - 0.46, wy + sgn * 0.06, wz, 0.22, 0.07, 0.74, shutter_low, shutter_high)
            box_local(wx + 0.46, wy + sgn * 0.06, wz, 0.22, 0.07, 0.74, shutter_low, shutter_high)
            # Wooden window flower box filled with colorful blossoms & ivy!
            box_local(wx, wy + sgn * 0.16, wz - 0.42, 0.80, 0.24, 0.20, timber_dark, timber_light)
            for k in range(5):
                fx = wx - 0.28 + k * 0.14
                add_ellipsoid(mb_cottage, rpt(fx, wy + sgn * 0.18, wz - 0.27),
                              (0.11 * scale, 0.10 * scale, 0.09 * scale), ivy_d, ivy_l, rings=4, sides=6)
                fc0, fc1 = (rose_d, rose_l) if k % 2 == 0 else (hex_col("#f5c23b"), hex_col("#fff5b8"))
                add_ellipsoid(mb_cottage, rpt(fx, wy + sgn * 0.20, wz - 0.21),
                              (0.07 * scale, 0.07 * scale, 0.06 * scale), fc0, fc1, rings=4, sides=6)
        else:
            sgn = -1.0 if face_axis == "left" else 1.0
            box_local(wx + sgn * 0.02, wy, wz, 0.10, 0.72, 0.76, timber_dark, timber_light)
            box_local(wx + sgn * 0.05, wy, wz, 0.08, 0.58, 0.62, win_glow_low, win_glow_high)
            box_local(wx + sgn * 0.08, wy, wz, 0.05, 0.045, 0.64, timber_dark, timber_light)
            box_local(wx + sgn * 0.08, wy, wz, 0.05, 0.60, 0.045, timber_dark, timber_light)
            box_local(wx + sgn * 0.06, wy - 0.46, wz, 0.07, 0.22, 0.74, shutter_low, shutter_high)
            box_local(wx + sgn * 0.06, wy + 0.46, wz, 0.07, 0.22, 0.74, shutter_low, shutter_high)
            box_local(wx + sgn * 0.16, wy, wz - 0.42, 0.24, 0.80, 0.20, timber_dark, timber_light)
            for k in range(5):
                fy = wy - 0.28 + k * 0.14
                add_ellipsoid(mb_cottage, rpt(wx + sgn * 0.18, fy, wz - 0.27),
                              (0.10 * scale, 0.11 * scale, 0.09 * scale), ivy_d, ivy_l, rings=4, sides=6)
                fc0, fc1 = (rose_d, rose_l) if k % 2 == 0 else (hex_col("#8cc8ff"), hex_col("#e6f5ff"))
                add_ellipsoid(mb_cottage, rpt(wx + sgn * 0.20, fy, wz - 0.21),
                              (0.07 * scale, 0.07 * scale, 0.06 * scale), fc0, fc1, rings=4, sides=6)

    # Front shuttered windows flanking the porch
    add_window(-1.12, -1.34, 1.38, "front")
    add_window(1.12, -1.34, 1.38, "front")
    # Back & side windows (detailed from ALL 360° angles!)
    add_window(-0.88, 1.34, 1.38, "back")
    add_window(0.88, 1.34, 1.38, "back")
    add_window(-1.72, 0.0, 1.38, "left")
    add_window(1.72, 0.0, 1.38, "right")
    # Cute round attic window on each gable end
    for sx in (-1.75, 1.75):
        add_ellipsoid(mb_cottage, rpt(sx, 0.0, 2.95), (0.08 * scale, 0.30 * scale, 0.30 * scale),
                      timber_dark, timber_light, rings=5, sides=10)
        add_ellipsoid(mb_cottage, rpt(sx * 1.02, 0.0, 2.95), (0.06 * scale, 0.22 * scale, 0.22 * scale),
                      win_glow_low, win_glow_high, rings=5, sides=10)

    # 7. Tapered cobblestone chimney + terracotta chimney pot + soft rising smoke puffs!
    box_local(1.12, 0.52, 3.25, 0.64, 0.64, 1.55, stone_low, stone_high)
    box_local(1.12, 0.52, 4.08, 0.78, 0.78, 0.16, stone_low, stone_high)
    add_cylinder(mb_cottage, rpt(1.12, 0.52, 4.14), rpt(1.12, 0.52, 4.46),
                 0.18 * scale, 0.15 * scale, roof_low, roof_high, sides=8)
    # Soft whimsical Studio Ghibli smoke puffs drifting gently upward (smoothly shaded!)
    smoke_d, smoke_l = hex_col("#dfe9f2"), hex_col("#ffffff")
    for sx, sy, sz, sr in [
        (1.16, 0.54, 4.78, 0.22),
        (1.30, 0.62, 5.26, 0.32),
        (1.52, 0.72, 5.82, 0.42),
    ]:
        add_ellipsoid(mb_smooth, rpt(sx, sy, sz), (sr * scale, sr * scale, sr * 0.85 * scale),
                      smoke_d, smoke_l, rings=10, sides=16)

    # 8. Lush climbing green ivy & pink roses creeping up the cottage walls & porch!
    vine_spots = [
        (-1.74, -1.26, 0.55), (-1.70, -1.32, 0.95), (-1.62, -1.36, 1.38),
        (-1.48, -1.36, 1.85), (-1.22, -1.36, 2.15),
        (1.74, -1.24, 0.60), (1.68, -1.32, 1.05), (1.62, -1.35, 1.55),
        (-0.68, -2.14, 1.35), (-0.64, -2.14, 1.75), (0.66, -2.14, 1.55),
    ]
    for vx, vy, vz in vine_spots:
        add_ellipsoid(mb_smooth, rpt(vx, vy, vz),
                      (rng.uniform(0.18, 0.28) * scale, rng.uniform(0.16, 0.24) * scale, rng.uniform(0.16, 0.24) * scale),
                      ivy_d, ivy_l, rings=7, sides=10)
        if rng.random() < 0.75:
            add_ellipsoid(mb_smooth, rpt(vx, vy - 0.08, vz + 0.06),
                          (0.10 * scale, 0.10 * scale, 0.09 * scale), rose_d, rose_l, rings=6, sides=9)


def build_trees_and_cottage(rng, coll, parent):
    mb_wood = MeshBuilder()
    mb_canopy = MeshBuilder()
    mb_cottage = MeshBuilder()
    mb_cottage_smooth = MeshBuilder()

    bark_dark = hex_col("#614433")
    bark_light = hex_col("#9c7559")

    # 14 storybook trees encircling ALL 360° (mixing emerald leafy, sakura pink & soft peach blossom trees!)
    # (angle, radius, scale, canopy_kind: 'green' | 'sakura' | 'peach')
    tree_specs = [
        (0.18, 14.2, 1.15, "green"),
        (0.72, 15.2, 1.24, "sakura"),
        (1.25, 19.8, 1.48, "green"),
        (1.72, 16.4, 1.30, "green"),
        (2.45, 20.5, 1.42, "peach"),
        (2.92, 15.8, 1.28, "green"),
        (3.48, 14.4, 1.20, "sakura"),
        (3.98, 19.5, 1.46, "green"),
        (4.42, 15.6, 1.26, "green"),
        (4.72, 15.0, 1.22, "peach"),
        (5.42, 18.8, 1.38, "sakura"),
        (5.88, 15.4, 1.25, "green"),
        (0.45, 24.5, 1.65, "green"),
        (5.15, 24.0, 1.62, "green"),
    ]
    for ang, r, s, kind in tree_specs:
        tx, ty = r * math.cos(ang), r * math.sin(ang)
        tz = hill_z(tx, ty) - 0.16
        base = Vector((tx, ty, tz))
        trunk_h = 2.8 * s
        lean1 = Vector((rng.uniform(-0.22, 0.22), rng.uniform(-0.22, 0.22), 0)) * s
        lean2 = Vector((rng.uniform(-0.32, 0.32), rng.uniform(-0.32, 0.32), 0)) * s
        pts = [
            base,
            base + Vector((0, 0, trunk_h * 0.22)) + lean1 * 0.25,
            base + Vector((0, 0, trunk_h * 0.48)) + lean1 * 0.70,
            base + Vector((0, 0, trunk_h * 0.74)) + lean1 + lean2 * 0.4,
            base + Vector((0, 0, trunk_h * 1.00)) + lean1 + lean2,
        ]
        radii = [0.42 * s, 0.28 * s, 0.22 * s, 0.17 * s, 0.12 * s]
        cols = [mix(bark_dark, bark_light, k / 4) for k in range(5)]
        add_tube(mb_wood, pts, radii, cols, sides=9, cap_top=True)

        top = pts[-1]
        if kind == "sakura":
            c_shadow, c_sun = hex_col("#df6e9c"), hex_col("#ffe6f2")
        elif kind == "peach":
            c_shadow, c_sun = hex_col("#ea8c75"), hex_col("#ffece0")
        else:
            c_shadow, c_sun = hex_col("#2e7344"), hex_col("#9ad65c")

        puffs = [
            (0.0, 0.0, 1.05, 1.72),
            (-1.2, 0.48, 0.35, 1.32),
            (1.2, -0.35, 0.45, 1.38),
            (0.28, 1.15, 0.28, 1.26),
            (-0.38, -1.1, 0.32, 1.25),
            (0.58, 0.48, 1.72, 1.20),
            (-0.68, -0.38, 1.52, 1.14),
            (0.0, 0.0, 2.15, 0.98),
        ]
        for px, py, pz, pr in puffs:
            pos = top + Vector((px * s, py * s, pz * s))
            rad = (pr * s * rng.uniform(0.93, 1.07),
                   pr * s * rng.uniform(0.93, 1.07),
                   pr * s * 0.80 * rng.uniform(0.93, 1.07))
            add_ellipsoid(mb_canopy, pos, rad, c_shadow, c_sun, rings=9, sides=14, bump=0.05)

    # Front-left storybook terracotta cottage framed warmly toward the viewer +
    # second cozy sage-blue garden cottage perched on the back-right hill!
    c1_ang, c1_r = 2.02, 14.5
    add_cottage(mb_cottage, mb_cottage_smooth, c1_r * math.cos(c1_ang), c1_r * math.sin(c1_ang),
                0.38, 1.04, hex_col("#c45546"), hex_col("#f08268"),
                hex_col("#76a888"), rng)

    c2_ang, c2_r = 5.02, 16.8
    add_cottage(mb_cottage, mb_cottage_smooth, c2_r * math.cos(c2_ang), c2_r * math.sin(c2_ang),
                3.48, 0.96, hex_col("#548296"), hex_col("#8cc2d8"),
                hex_col("#e69aa8"), rng)

    wood_mat = material("TreeBark", roughness=0.86, vcol=True)
    canopy_mat = material("TreeCanopy", roughness=0.72, vcol=True, emission_strength=0.07)
    cottage_mat = material("CozyCottage", roughness=0.78, vcol=True, emission_strength=0.04)

    mb_wood.build("TreeTrunks", wood_mat, coll, parent=parent, smooth=True)
    mb_canopy.build("TreeCanopies", canopy_mat, coll, parent=parent, smooth=True)
    mb_cottage.build("CozyCottage", cottage_mat, coll, parent=parent, smooth=False)
    mb_cottage_smooth.build("CottageDetails", cottage_mat, coll, parent=parent, smooth=True)


# ---------------------------------------------------------------- build + export

def build():
    coll = reset_scene()
    rng = random.Random(2026)
    root = empty("GardenRoot", coll)

    build_sky_dome(coll, root)
    build_distant_hills(coll, root)
    build_clouds(rng, coll, root)
    build_meadow_terrain(coll, root)
    build_pond(rng, coll, root)
    build_stepping_stones(rng, coll, root)
    build_garden_flowers_and_bushes(rng, coll, root)
    build_fence_arch_and_bench(rng, coll, root)
    build_garden_sign(rng, coll, root)
    build_trees_and_cottage(rng, coll, root)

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
        export_vertex_color="ACTIVE",
        export_lights=False,
        export_cameras=False,
        export_animations=False,
        export_extras=False,
    )
    print("exported", GLB_PATH)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print("saved", BLEND_PATH)


collection = build()
if globals().get("EXPORT", True):
    export(collection)
