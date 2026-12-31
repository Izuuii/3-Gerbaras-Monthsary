import { useMemo, useRef, useState } from 'react'
import * as THREE from 'three'
import { useFrame, useThree } from '@react-three/fiber'
import { useCursor, useGLTF } from '@react-three/drei'
import { MODEL_URL, gerberaMessages } from '../message.js'

useGLTF.preload(MODEL_URL)

// Centered Blender 3D 3-Gerbera bouquet; each bloom reacts to hover/tap and opens its message.
export default function GerberaBouquet({ portrait, activeIndex, onSelectGerbera }) {
  const { nodes } = useGLTF(MODEL_URL)
  const { BouquetRoot: bouquet } = nodes
  const clock = useThree((s) => s.clock)

  const bouquetRef = useRef()
  const [hoveredIdx, setHoveredIdx] = useState(null)
  useCursor(hoveredIdx !== null)

  const gerberas = useMemo(
    () =>
      gerberaMessages.map((msg, index) => {
        const obj = bouquet.children.find((c) => c.name === msg.id)
        return {
          index,
          msg,
          obj,
          rest: obj ? obj.quaternion.clone() : new THREE.Quaternion(),
          axis: new THREE.Vector3(1, 0, 0),
          tappedAt: -Infinity,
          grow: 0,
        }
      }),
    [bouquet],
  )

  const wobble = useMemo(() => new THREE.Quaternion(), [])

  const findGerbera = (object) => {
    while (object && object.parent !== bouquet) object = object.parent
    return gerberas.find((g) => g.obj === object)
  }

  useFrame((state, dt) => {
    const t = state.clock.elapsedTime
    if (bouquetRef.current) {
      bouquetRef.current.rotation.y = Math.sin(t * 0.28) * 0.22
      bouquetRef.current.position.y = Math.sin(t * 0.7) * 0.035
    }

    for (const g of gerberas) {
      if (!g.obj) continue
      const isHighlight = hoveredIdx === g.index || activeIndex === g.index
      g.grow = THREE.MathUtils.damp(g.grow, isHighlight ? 1 : 0, 8, dt)
      const age = t - g.tappedAt
      const angle = age < 3.6 ? Math.sin(age * 12) * Math.exp(-age * 2.1) * 0.26 : 0
      g.obj.quaternion.copy(g.rest).multiply(wobble.setFromAxisAngle(g.axis, angle))
      g.obj.scale.setScalar(1 + g.grow * 0.13)
    }
  })

  const scale = portrait ? 4.65 : 5.15
  const baseY = portrait ? -1.48 : -1.58

  return (
    <group position={[0, baseY, 0]}>
      <group ref={bouquetRef}>
        <group scale={scale}>
          <primitive
            object={bouquet}
            onPointerMove={(e) => {
              e.stopPropagation()
              const hit = findGerbera(e.object)
              setHoveredIdx(hit ? hit.index : null)
            }}
            onPointerOut={() => setHoveredIdx(null)}
            onClick={(e) => {
              e.stopPropagation()
              if (e.delta > 6) return
              const hit = findGerbera(e.object)
              if (!hit) return
              hit.tappedAt = clock.elapsedTime
              hit.axis.set(Math.random() - 0.5, 0, Math.random() - 0.5).normalize()
              onSelectGerbera?.(hit.index, e.point.clone(), hit.msg.heartColor)
            }}
          />
        </group>
      </group>
    </group>
  )
}
