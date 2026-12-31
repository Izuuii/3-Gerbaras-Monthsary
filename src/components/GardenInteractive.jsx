import { useImperativeHandle, useMemo, useRef, useState } from 'react'
import * as THREE from 'three'
import { useFrame } from '@react-three/fiber'

const MAX_BLOOMS = 40
const MAX_SPARKS = 140
const MAX_RIPPLES = 12
const AMBIENT_BUTTERFLIES = 7
const EXTRA_BUTTERFLIES = 12

const FLOWER_COLORS = [
  { petal: '#ff85b3', center: '#ffd85c' }, // blush pink
  { petal: '#ff9675', center: '#ffdf6b' }, // coral peach
  { petal: '#ffe052', center: '#c97b18' }, // sunny yellow
  { petal: '#b89eff', center: '#ffe266' }, // lavender
  { petal: '#7cc8ff', center: '#ffe775' }, // sky blue
  { petal: '#fff6e0', center: '#f2a92c' }, // warm cream
  { petal: '#ff6e7f', center: '#ffe26b' }, // poppy rose
]

const BUTTERFLY_COLORS = ['#ffd46b', '#ff9ac4', '#9cd8ff', '#ffba94', '#d8b8ff']
const rand = (a, b) => a + Math.random() * (b - a)

// Single cute planted 3D flower that springs up smoothly out of the clicked garden spot!
function PlantedFlower({ position, color, center, height, rotationY, bornAt }) {
  const group = useRef()
  const petals = useMemo(() => Array.from({ length: 7 }, (_, i) => (i / 7) * Math.PI * 2), [])

  useFrame((state) => {
    if (!group.current) return
    const t = state.clock.elapsedTime
    const age = Math.max(0, t - bornAt)
    // Elastic spring-in bloom curve
    const grow = Math.min(1, age * 2.8)
    const bounce = age < 1.8 ? 1 + Math.sin(age * 11) * Math.exp(-age * 3.8) * 0.28 : 1
    const s = grow * bounce
    group.current.scale.setScalar(Math.max(0.001, s))
    // Gentle breeze sway
    group.current.rotation.z = Math.sin(t * 2.0 + position[0] * 1.3) * 0.06
    group.current.rotation.x = Math.cos(t * 1.7 + position[2] * 1.3) * 0.05
  })

  return (
    <group ref={group} position={position} rotation={[0, rotationY, 0]} scale={0.001}>
      {/* Green stem */}
      <mesh position={[0, height * 0.5, 0]}>
        <cylinderGeometry args={[0.014, 0.022, height, 6]} />
        <meshStandardMaterial color="#4f9b42" roughness={0.7} />
      </mesh>
      {/* Two cheerful little basal leaves */}
      <mesh position={[0.07, 0.08, 0]} rotation={[0, 0, -0.7]} scale={[0.14, 0.04, 0.07]}>
        <sphereGeometry args={[1, 6, 6]} />
        <meshStandardMaterial color="#67b34c" roughness={0.72} />
      </mesh>
      <mesh position={[-0.07, 0.09, 0.02]} rotation={[0, 0.5, 0.7]} scale={[0.14, 0.04, 0.07]}>
        <sphereGeometry args={[1, 6, 6]} />
        <meshStandardMaterial color="#67b34c" roughness={0.72} />
      </mesh>
      {/* Blooming flower head */}
      <group position={[0, height, 0]} rotation={[0.22, 0, 0]}>
        <mesh position={[0, 0.02, 0]}>
          <sphereGeometry args={[0.068, 8, 8]} />
          <meshStandardMaterial color={center} roughness={0.55} />
        </mesh>
        {petals.map((ang, i) => (
          <mesh
            key={i}
            position={[Math.cos(ang) * 0.125, 0.015, Math.sin(ang) * 0.125]}
            rotation={[0, -ang, 0.18]}
            scale={[0.135, 0.026, 0.068]}
          >
            <sphereGeometry args={[1, 8, 6]} />
            <meshStandardMaterial color={color} roughness={0.45} emissive={color} emissiveIntensity={0.08} />
          </mesh>
        ))}
      </group>
    </group>
  )
}

// Fluttering 3D butterfly wing pair dancing smoothly around the sunlit flower garden.
function Butterfly({ config }) {
  const root = useRef()
  const leftWing = useRef()
  const rightWing = useRef()

  useFrame((state) => {
    const t = state.clock.elapsedTime
    const age = t - config.bornAt
    if (config.ephemeral && age > 9) {
      if (root.current) root.current.visible = false
      return
    }
    if (!root.current) return
    root.current.visible = true

    const flap = Math.sin(t * config.flapSpeed + config.phase) * 0.95
    if (leftWing.current) leftWing.current.rotation.z = flap
    if (rightWing.current) rightWing.current.rotation.z = -flap

    if (config.ephemeral) {
      const a = config.phase + age * config.orbitSpeed
      const r = 0.25 + age * 0.52
      const fade = age < 0.6 ? age / 0.6 : age > 7.2 ? Math.max(0, (9 - age) / 1.8) : 1
      root.current.position.set(
        config.origin[0] + Math.cos(a) * r,
        config.origin[1] + 0.3 + age * 0.42 + Math.sin(t * 3.5 + config.phase) * 0.18,
        config.origin[2] + Math.sin(a) * r,
      )
      root.current.rotation.y = -a + Math.PI * 0.5
      root.current.scale.setScalar(config.scale * fade)
    } else {
      const a = config.phase + t * config.orbitSpeed
      const r = config.radius + Math.sin(t * 0.45 + config.phase) * 1.1
      root.current.position.set(
        Math.cos(a) * r,
        config.altitude + Math.sin(t * 1.4 + config.phase) * 0.48,
        Math.sin(a) * r,
      )
      root.current.rotation.y = -a
      root.current.scale.setScalar(config.scale)
    }
  })

  return (
    <group ref={root}>
      <mesh ref={leftWing} position={[-0.06, 0, 0]} rotation={[Math.PI * 0.5, 0, 0]}>
        <circleGeometry args={[0.085, 8]} />
        <meshBasicMaterial color={config.color} side={THREE.DoubleSide} />
      </mesh>
      <mesh ref={rightWing} position={[0.06, 0, 0]} rotation={[Math.PI * 0.5, 0, 0]}>
        <circleGeometry args={[0.085, 8]} />
        <meshBasicMaterial color={config.color} side={THREE.DoubleSide} />
      </mesh>
    </group>
  )
}

// Handles all interactive 3D garden reactions: planting flowers on click, fluttering butterflies,
// swirling petal showers from trees, twinkling sky sparkles, and pond water ripples!
export default function GardenInteractive({ ref }) {
  const [blooms, setBlooms] = useState([])
  const [extraButterflies, setExtraButterflies] = useState([])
  const sparkMesh = useRef()
  const rippleMesh = useRef()
  const nextSpark = useRef(0)
  const nextRipple = useRef(0)
  const bloomSeq = useRef(0)
  const bflySeq = useRef(0)
  const clockRef = useRef(0)

  const ambientButterflies = useMemo(
    () =>
      Array.from({ length: AMBIENT_BUTTERFLIES }, (_, i) => ({
        id: `amb-${i}`,
        ephemeral: false,
        bornAt: 0,
        phase: (i / AMBIENT_BUTTERFLIES) * Math.PI * 2,
        radius: rand(3.5, 8.8),
        altitude: rand(-0.6, 1.8),
        orbitSpeed: rand(0.14, 0.28) * (i % 2 === 0 ? 1 : -1),
        flapSpeed: rand(12, 17),
        scale: rand(0.95, 1.35),
        color: BUTTERFLY_COLORS[i % BUTTERFLY_COLORS.length],
      })),
    [],
  )

  const sparks = useMemo(
    () =>
      Array.from({ length: MAX_SPARKS }, () => ({
        life: 0,
        maxLife: 1.8,
        size: 0.08,
        gravity: 0.4,
        pos: new THREE.Vector3(),
        vel: new THREE.Vector3(),
        spin: 0,
      })),
    [],
  )

  const ripples = useMemo(
    () =>
      Array.from({ length: MAX_RIPPLES }, () => ({
        life: 0,
        maxLife: 1.8,
        pos: new THREE.Vector3(),
      })),
    [],
  )

  const dummy = useMemo(() => new THREE.Object3D(), [])
  const tmpColor = useMemo(() => new THREE.Color(), [])

  const emitSparks = (point, count, palette, spread = 1.6, upBias = 1.4, gravity = 0.55) => {
    for (let i = 0; i < count; i++) {
      const idx = nextSpark.current++ % MAX_SPARKS
      const p = sparks[idx]
      p.pos.copy(point)
      p.vel.set((Math.random() - 0.5) * spread, upBias * rand(0.45, 1.25), (Math.random() - 0.5) * spread)
      p.maxLife = rand(1.4, 2.5)
      p.life = p.maxLife
      p.size = rand(0.055, 0.12)
      p.gravity = gravity
      p.spin = rand(-4, 4)
      if (sparkMesh.current) {
        tmpColor.set(palette[i % palette.length])
        sparkMesh.current.setColorAt(idx, tmpColor)
      }
    }
    if (sparkMesh.current?.instanceColor) sparkMesh.current.instanceColor.needsUpdate = true
  }

  const spawnButterflies = (point, count = 2) => {
    const now = clockRef.current
    const batch = Array.from({ length: count }, (_, i) => ({
      id: `click-bf-${bflySeq.current++}`,
      ephemeral: true,
      bornAt: now,
      origin: [point.x, point.y, point.z],
      phase: Math.random() * Math.PI * 2 + i * 2.1,
      orbitSpeed: rand(0.9, 1.5) * (i % 2 === 0 ? 1 : -1),
      flapSpeed: rand(14, 19),
      scale: rand(1.0, 1.35),
      color: BUTTERFLY_COLORS[(bflySeq.current + i) % BUTTERFLY_COLORS.length],
    }))
    setExtraButterflies((prev) => [...prev.slice(-(EXTRA_BUTTERFLIES - count)), ...batch])
  }

  const spawnRipple = (point) => {
    for (let k = 0; k < 2; k++) {
      const idx = nextRipple.current++ % MAX_RIPPLES
      const r = ripples[idx]
      r.pos.set(point.x, point.y + 0.03 + k * 0.005, point.z)
      r.maxLife = 1.6 + k * 0.45
      r.life = r.maxLife
    }
  }

  useImperativeHandle(
    ref,
    () => ({
      plantFlower(point) {
        const pal = FLOWER_COLORS[bloomSeq.current % FLOWER_COLORS.length]
        const next = {
          id: bloomSeq.current++,
          position: [point.x, point.y - 0.02, point.z],
          color: pal.petal,
          center: pal.center,
          height: rand(0.32, 0.56),
          rotationY: rand(0, Math.PI * 2),
          bornAt: clockRef.current,
        }
        setBlooms((prev) => [...prev.slice(-(MAX_BLOOMS - 1)), next])
        emitSparks(point, 16, [pal.petal, '#fff5b8', '#ffffff'], 1.8, 1.4, 0.55)
        if (Math.random() < 0.55) spawnButterflies(point, 1)
      },
      shakeTree(point) {
        emitSparks(
          point,
          28,
          ['#ffb5d0', '#ffcab8', '#fff5e0', '#b8e878'],
          3.4,
          0.35,
          0.38,
        )
        spawnButterflies(point, 2)
      },
      splashPond(point) {
        spawnRipple(point)
        emitSparks(point, 18, ['#c8f5ff', '#ffffff', '#ffbad6'], 2.0, 1.5, 1.4)
      },
      sparkleProp(point) {
        emitSparks(point, 20, ['#ffe785', '#ff9ec4', '#ffffff', '#ffba94'], 2.2, 1.7, 0.35)
        spawnButterflies(point, 2)
      },
      twinkleSky(point) {
        emitSparks(point, 18, ['#fff9cc', '#ffffff', '#ffd4e6'], 3.2, 0.6, 0.12)
      },
    }),
    [sparks, ripples],
  )

  useFrame((state, delta) => {
    const t = state.clock.elapsedTime
    clockRef.current = t
    const dt = Math.min(delta, 0.1)

    // Update petal/sparkle particles
    for (let i = 0; i < MAX_SPARKS; i++) {
      const p = sparks[i]
      if (p.life > 0) {
        p.life = Math.max(0, p.life - dt)
        p.vel.multiplyScalar(Math.exp(-1.15 * dt))
        p.vel.y -= p.gravity * dt
        p.pos.addScaledVector(p.vel, dt)
        const norm = p.life / p.maxLife
        const s = p.size * Math.min(1, (1 - norm) * 10) * Math.pow(norm, 0.55)
        dummy.position.copy(p.pos)
        dummy.rotation.set(t * p.spin, t * p.spin * 0.7, t * p.spin * 0.5)
        dummy.scale.set(s * 1.4, s * 0.6, s)
      } else {
        dummy.position.set(0, -60, 0)
        dummy.scale.setScalar(0)
      }
      dummy.updateMatrix()
      sparkMesh.current.setMatrixAt(i, dummy.matrix)
    }
    sparkMesh.current.instanceMatrix.needsUpdate = true

    // Update expanding pond water ripples
    for (let i = 0; i < MAX_RIPPLES; i++) {
      const r = ripples[i]
      if (r.life > 0) {
        r.life = Math.max(0, r.life - dt)
        const prog = 1 - r.life / r.maxLife
        const radius = 0.12 + prog * 1.25
        dummy.position.copy(r.pos)
        dummy.rotation.set(-Math.PI * 0.5, 0, 0)
        dummy.scale.set(radius, radius, Math.max(0.01, (1 - prog) * 0.8))
      } else {
        dummy.position.set(0, -60, 0)
        dummy.scale.setScalar(0)
      }
      dummy.updateMatrix()
      rippleMesh.current.setMatrixAt(i, dummy.matrix)
    }
    rippleMesh.current.instanceMatrix.needsUpdate = true
  })

  return (
    <group>
      {/* Newly bloomed 3D flowers planted wherever the user clicks the garden */}
      {blooms.map((b) => (
        <PlantedFlower key={b.id} {...b} />
      ))}

      {/* Ambient + click-spawned fluttering 3D butterflies */}
      {ambientButterflies.map((bf) => (
        <Butterfly key={bf.id} config={bf} />
      ))}
      {extraButterflies.map((bf) => (
        <Butterfly key={bf.id} config={bf} />
      ))}

      {/* Swirling petals & sparkles */}
      <instancedMesh ref={sparkMesh} args={[undefined, undefined, MAX_SPARKS]} frustumCulled={false}>
        <octahedronGeometry args={[1, 0]} />
        <meshBasicMaterial color="#ffffff" toneMapped={false} />
      </instancedMesh>

      {/* Expanding sunlit water ripples on the pond */}
      <instancedMesh ref={rippleMesh} args={[undefined, undefined, MAX_RIPPLES]} frustumCulled={false}>
        <ringGeometry args={[0.86, 1.0, 28]} />
        <meshBasicMaterial color="#e8fcff" transparent opacity={0.68} side={THREE.DoubleSide} toneMapped={false} />
      </instancedMesh>
    </group>
  )
}
