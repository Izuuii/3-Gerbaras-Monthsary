import { useLayoutEffect, useMemo, useRef } from 'react'
import * as THREE from 'three'
import { useFrame } from '@react-three/fiber'

// Soft Pink, Coral-Peach & Warm Cream gerbera ligule petals drifting in the night breeze
const COLORS = ['#ff9ac2', '#ffad8f', '#fff0d6', '#ffb7d5', '#ffd2be']
const rand = (a, b) => a + Math.random() * (b - a)

export default function FallingPetals({ count = 38 }) {
  const mesh = useRef()

  const geometry = useMemo(() => {
    // Elongated slender Gerbera petal silhouette
    const shape = new THREE.Shape()
    shape.moveTo(0, -0.5)
    shape.bezierCurveTo(0.24, -0.25, 0.26, 0.3, 0, 0.52)
    shape.bezierCurveTo(-0.26, 0.3, -0.24, -0.25, 0, -0.5)
    const g = new THREE.ShapeGeometry(shape, 10)
    const pos = g.attributes.position
    for (let i = 0; i < pos.count; i++) {
      const x = pos.getX(i)
      const y = pos.getY(i)
      pos.setZ(i, x * x * 0.55 - y * y * 0.12)
    }
    g.computeVertexNormals()
    g.scale(0.11, 0.2, 0.11)
    return g
  }, [])

  const petals = useMemo(
    () =>
      Array.from({ length: count }, () => ({
        x: rand(-6.5, 6.5),
        y: rand(-3.5, 4.5),
        z: rand(-3.5, 2.6),
        fall: rand(0.14, 0.34),
        drift: rand(0.12, 0.28),
        sway: rand(0.35, 0.85),
        phase: rand(0, Math.PI * 2),
        spin: [rand(-1.1, 1.1), rand(-1.1, 1.1), rand(-1.1, 1.1)],
        size: rand(0.65, 1.2),
      })),
    [count],
  )
  const dummy = useMemo(() => new THREE.Object3D(), [])

  useLayoutEffect(() => {
    const color = new THREE.Color()
    petals.forEach((_, i) => mesh.current.setColorAt(i, color.set(COLORS[i % COLORS.length])))
    mesh.current.instanceColor.needsUpdate = true
  }, [petals])

  useFrame((state, delta) => {
    const t = state.clock.elapsedTime
    const dt = Math.min(delta, 0.1)
    petals.forEach((p, i) => {
      p.y -= p.fall * dt
      p.x += p.drift * dt
      if (p.y < -3.6 || p.x > 7) {
        p.y = 4.6
        p.x = rand(-7, 5.5)
      }
      dummy.position.set(p.x + Math.sin(t * p.sway + p.phase) * 0.35, p.y, p.z)
      dummy.rotation.set(t * p.spin[0] + p.phase, t * p.spin[1], t * p.spin[2])
      dummy.scale.setScalar(p.size)
      dummy.updateMatrix()
      mesh.current.setMatrixAt(i, dummy.matrix)
    })
    mesh.current.instanceMatrix.needsUpdate = true
  })

  return (
    <instancedMesh ref={mesh} args={[geometry, undefined, count]} frustumCulled={false}>
      <meshStandardMaterial side={THREE.DoubleSide} roughness={0.5} emissive="#ff9db8" emissiveIntensity={0.08} />
    </instancedMesh>
  )
}
