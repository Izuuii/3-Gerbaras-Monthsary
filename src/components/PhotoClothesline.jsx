import { useMemo, useRef, useState } from 'react'
import * as THREE from 'three'
import { useFrame } from '@react-three/fiber'
import { useCursor, useTexture } from '@react-three/drei'
import Heart from './Heart.jsx'
import { photos } from '../message.js'

const CARD_W = 0.88
const CARD_H = 1.06
const CARD_D = 0.018
const PHOTO_SIZE = 0.74
const SAG = 0.42 // gentle catenary rope sag between wooden posts

// Evaluate a gently curved hanging rope between p0 and p1 (with slight outward arc & gravity sag).
function catenaryPoint(p0, p1, t, bulgeOut = 0.45) {
  const pt = new THREE.Vector3().lerpVectors(p0, p1, t)
  // Outward curve away from origin so the clothesline bows softly around the meadow
  const mid = new THREE.Vector3().addVectors(p0, p1).multiplyScalar(0.5)
  const out = new THREE.Vector3(mid.x, 0, mid.z).normalize()
  const arc = 4 * t * (1 - t)
  pt.addScaledVector(out, bulgeOut * arc)
  pt.y -= SAG * arc
  return pt
}

// Single hanging Polaroid clipped by a tiny 3D wooden clothespin, swaying gently in the garden breeze.
function HangingPolaroid({
  url,
  index,
  position,
  yaw,
  baseTilt,
  phase,
  onSelect,
}) {
  const rawTex = useTexture(url)
  const texture = useMemo(() => {
    const t = rawTex.clone()
    t.colorSpace = THREE.SRGBColorSpace
    t.needsUpdate = true
    // Center-crop ("cover") into the square Polaroid opening so faces are never squished
    const img = t.image
    if (img?.width && img?.height) {
      const ratio = img.width / img.height
      if (ratio > 1) {
        t.repeat.set(1 / ratio, 1)
        t.offset.set((1 - 1 / ratio) * 0.5, 0)
      } else if (ratio < 1) {
        t.repeat.set(1, ratio)
        t.offset.set(0, (1 - ratio) * 0.62) // favor faces near upper-center on vertical portraits
      }
    }
    return t
  }, [rawTex])

  const pivotRef = useRef()
  const cardScaleRef = useRef()
  const [hovered, setHovered] = useState(false)
  useCursor(hovered)

  useFrame((state, dt) => {
    const t = state.clock.elapsedTime
    if (pivotRef.current) {
      // Gentle breeze swing hanging from the top clothespin
      const swingX = Math.sin(t * 1.45 + phase) * 0.085 + Math.sin(t * 2.7 + phase * 1.6) * 0.025
      const swingZ = baseTilt + Math.cos(t * 1.15 + phase) * 0.045
      pivotRef.current.rotation.x = THREE.MathUtils.damp(pivotRef.current.rotation.x, hovered ? -0.14 : swingX, 6, dt)
      pivotRef.current.rotation.z = THREE.MathUtils.damp(pivotRef.current.rotation.z, hovered ? 0 : swingZ, 6, dt)
    }
    if (cardScaleRef.current) {
      const s = THREE.MathUtils.damp(cardScaleRef.current.scale.x, hovered ? 1.12 : 1.0, 9, dt)
      cardScaleRef.current.scale.setScalar(s)
    }
  })

  return (
    <group position={position} rotation={[0, yaw, 0]}>
      {/* Tiny 3D wooden clothespin gripping the twine rope right at the top pivot */}
      <group position={[0, 0.02, 0]} rotation={[0, 0, baseTilt * 0.4]}>
        {/* Front & back honey-wood clip arms */}
        <mesh position={[0, 0.015, 0.016]}>
          <boxGeometry args={[0.042, 0.145, 0.016]} />
          <meshStandardMaterial color="#d8a96c" roughness={0.74} />
        </mesh>
        <mesh position={[0, 0.015, -0.016]}>
          <boxGeometry args={[0.042, 0.145, 0.016]} />
          <meshStandardMaterial color="#c49356" roughness={0.76} />
        </mesh>
        {/* Tiny metallic clothespin spring coil */}
        <mesh position={[0, 0.015, 0]} rotation={[0, 0, Math.PI * 0.5]}>
          <cylinderGeometry args={[0.018, 0.018, 0.048, 8]} />
          <meshStandardMaterial color="#b8bcc4" metalness={0.7} roughness={0.3} />
        </mesh>
      </group>

      {/* Swinging Polaroid body hung from top center */}
      <group ref={pivotRef}>
        <group
          ref={cardScaleRef}
          position={[0, -CARD_H * 0.5 - 0.015, 0]}
          onPointerOver={(e) => {
            e.stopPropagation()
            setHovered(true)
          }}
          onPointerOut={() => setHovered(false)}
          onClick={(e) => {
            e.stopPropagation()
            if (e.delta <= 6) onSelect?.(index, e.point.clone())
          }}
        >
          {/* Warm cream Polaroid paper frame */}
          <mesh>
            <boxGeometry args={[CARD_W, CARD_H, CARD_D]} />
            <meshStandardMaterial
              color="#fffcf5"
              roughness={0.82}
              emissive="#ffe2ec"
              emissiveIntensity={hovered ? 0.16 : 0.02}
            />
          </mesh>

          {/* Front photo surface */}
          <mesh position={[0, 0.085, CARD_D * 0.5 + 0.002]}>
            <planeGeometry args={[PHOTO_SIZE, PHOTO_SIZE]} />
            <meshBasicMaterial map={texture} toneMapped={false} />
          </mesh>

          {/* Tiny pink heart accent in the bottom white Polaroid margin */}
          <Heart position={[0, -0.39, CARD_D * 0.5 + 0.003]} scale={0.082} color="#f06292" />

          {/* Back side subtle heart stamp so 360° behind-the-line views look polished */}
          <Heart position={[0, 0, -CARD_D * 0.5 - 0.003]} rotation={[0, Math.PI, 0]} scale={0.12} color="#f8bbd0" />
        </group>
      </group>
    </group>
  )
}

// One wooden clothesline span: two timber posts, curved twine rope, twinkling fairy lights, and 3 hanging Polaroids.
function ClotheslineSpan({ start, end, photoIndices, onSelect }) {
  const bulbMesh = useRef()
  const haloMesh = useRef()

  // Build smooth catenary tube geometry for the twine rope
  const { ropeGeom, bulbPoints, cardSlots } = useMemo(() => {
    const p0 = new THREE.Vector3(...start)
    const p1 = new THREE.Vector3(...end)
    const curvePts = Array.from({ length: 28 }, (_, i) => catenaryPoint(p0, p1, i / 27))
    const curve = new THREE.CatmullRomCurve3(curvePts)
    const geom = new THREE.TubeGeometry(curve, 32, 0.014, 6, false)

    // Warm fairy-light bulbs evenly strung along the twine
    const bulbs = Array.from({ length: 13 }, (_, i) => {
      const t = (i + 1) / 14
      const pos = catenaryPoint(p0, p1, t)
      pos.y -= 0.032
      return { pos, phase: i * 0.75 + p0.x }
    })

    // 3 evenly spaced Polaroid attachment points along the sagging twine
    const slots = photoIndices.map((photoIdx, k) => {
      const t = 0.22 + k * 0.28 // 0.22, 0.50, 0.78
      const pos = catenaryPoint(p0, p1, t)
      const ahead = catenaryPoint(p0, p1, Math.min(1, t + 0.02))
      const behind = catenaryPoint(p0, p1, Math.max(0, t - 0.02))
      const tang = ahead.clone().sub(behind).normalize()
      // Normal facing inward toward the center bouquet / viewer
      let nrm = new THREE.Vector3(-tang.z, 0, tang.x).normalize()
      const toCenter = new THREE.Vector3(-pos.x, 0, -pos.z).normalize()
      if (nrm.dot(toCenter) < 0) nrm.negate()
      const yaw = Math.atan2(nrm.x, nrm.z)
      return {
        photoIdx,
        position: [pos.x, pos.y, pos.z],
        yaw,
        baseTilt: (k - 1) * 0.055,
        phase: photoIdx * 1.3 + 0.4,
      }
    })

    return { ropeGeom: geom, bulbPoints: bulbs, cardSlots: slots }
  }, [start, end, photoIndices])

  const dummy = useMemo(() => new THREE.Object3D(), [])

  useFrame((state) => {
    const t = state.clock.elapsedTime
    bulbPoints.forEach((b, i) => {
      const pulse = 0.88 + 0.18 * Math.sin(t * 2.6 + b.phase)
      dummy.position.copy(b.pos)
      dummy.scale.setScalar(0.034 * pulse)
      dummy.updateMatrix()
      bulbMesh.current?.setMatrixAt(i, dummy.matrix)

      dummy.scale.setScalar(0.075 * pulse)
      dummy.updateMatrix()
      haloMesh.current?.setMatrixAt(i, dummy.matrix)
    })
    if (bulbMesh.current) bulbMesh.current.instanceMatrix.needsUpdate = true
    if (haloMesh.current) haloMesh.current.instanceMatrix.needsUpdate = true
  })

  const postGroundY = -2.65
  const posts = [start, end]

  return (
    <group>
      {/* Sturdy honey-oak clothesline posts rooted cleanly in the flower meadow */}
      {posts.map((top, idx) => {
        const h = top[1] + 0.22 - postGroundY
        return (
          <group key={idx} position={[top[0], 0, top[2]]}>
            <mesh position={[0, postGroundY + h * 0.5, 0]}>
              <cylinderGeometry args={[0.068, 0.082, h, 8]} />
              <meshStandardMaterial color="#8f613d" roughness={0.82} />
            </mesh>
            {/* Cute chamfered wooden post cap */}
            <mesh position={[0, top[1] + 0.24, 0]}>
              <boxGeometry args={[0.19, 0.07, 0.19]} />
              <meshStandardMaterial color="#754c2d" roughness={0.78} />
            </mesh>
            {/* Brass eyelet hook holding the twine */}
            <mesh position={[0, top[1], 0]}>
              <sphereGeometry args={[0.038, 8, 8]} />
              <meshStandardMaterial color="#d8a84e" metalness={0.65} roughness={0.35} />
            </mesh>
          </group>
        )
      })}

      {/* Sagging natural twine rope */}
      <mesh geometry={ropeGeom}>
        <meshStandardMaterial color="#7d593c" roughness={0.9} />
      </mesh>

      {/* Warm glowing twinkling fairy-light bulbs along the rope */}
      <instancedMesh ref={bulbMesh} args={[undefined, undefined, bulbPoints.length]} frustumCulled={false}>
        <sphereGeometry args={[1, 8, 8]} />
        <meshBasicMaterial color="#fff6cc" toneMapped={false} />
      </instancedMesh>
      <instancedMesh ref={haloMesh} args={[undefined, undefined, bulbPoints.length]} frustumCulled={false}>
        <sphereGeometry args={[1, 8, 8]} />
        <meshBasicMaterial
          color="#ffd878"
          transparent
          opacity={0.32}
          toneMapped={false}
          blending={THREE.AdditiveBlending}
          depthWrite={false}
        />
      </instancedMesh>

      {/* 3 Hanging Polaroids clipped to the rope */}
      {cardSlots.map((slot) => (
        <HangingPolaroid
          key={slot.photoIdx}
          url={photos[slot.photoIdx]}
          index={slot.photoIdx}
          position={slot.position}
          yaw={slot.yaw}
          baseTilt={slot.baseTilt}
          phase={slot.phase}
          onSelect={onSelect}
        />
      ))}
    </group>
  )
}

// Two scenic fairy-light Polaroid clotheslines curving gracefully along the left & right meadow paths.
export default function PhotoClothesline({ onSelectPhoto }) {
  return (
    <group>
      {/* Left garden clothesline (photos 1–3) */}
      <ClotheslineSpan
        start={[-5.45, 1.38, -0.35]}
        end={[-2.95, 1.28, -3.55]}
        photoIndices={[0, 1, 2]}
        onSelect={onSelectPhoto}
      />

      {/* Right garden clothesline (photos 4–6) */}
      <ClotheslineSpan
        start={[2.95, 1.28, -3.55]}
        end={[5.45, 1.38, -0.35]}
        photoIndices={[3, 4, 5]}
        onSelect={onSelectPhoto}
      />
    </group>
  )
}
