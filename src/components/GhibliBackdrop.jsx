import { useEffect, useLayoutEffect, useMemo, useState } from 'react'
import * as THREE from 'three'
import { useFrame } from '@react-three/fiber'
import { useCursor, useGLTF } from '@react-three/drei'
import { GARDEN_MODEL_URL, message } from '../message.js'

useGLTF.preload(GARDEN_MODEL_URL)

const INTERACTIVE_NAMES = new Set([
  'MeadowTerrain',
  'GardenFlowers',
  'GardenBushes',
  'GardenFoliage',
  'SteppingStones',
  'TreeCanopies',
  'TreeTrunks',
  'GardenPond',
  'CozyCottage',
  'CottageDetails',
  'FenceAndBench',
  'ArchBlooms',
  'GardenSign',
  'GardenSignDetails',
  'Clouds',
])

// Paints crisp wood-carved lettering onto a transparent CanvasTexture for the 3D oak signpost.
function drawSignTexture(canvas, { title, subtitle, isBack = false }) {
  const ctx = canvas.getContext('2d')
  const W = canvas.width
  const H = canvas.height
  ctx.clearRect(0, 0, W, H)
  ctx.textAlign = 'center'
  ctx.textBaseline = 'middle'

  // Subtle hand-carved wood grain lines matching the horizontal oak planks
  ctx.strokeStyle = 'rgba(72, 40, 18, 0.14)'
  ctx.lineWidth = 3
  for (let i = 1; i <= 4; i++) {
    const y = (H / 5) * i
    ctx.beginPath()
    ctx.moveTo(42, y)
    ctx.lineTo(W - 42, y)
    ctx.stroke()
  }

  if (isBack) {
    ctx.font = 'italic 600 94px "Fraunces", Georgia, serif'
    // Soft warm wood bevel highlight underneath carved text
    ctx.fillStyle = 'rgba(255, 236, 198, 0.55)'
    ctx.fillText('♥  Dan & Antine · 20 Months  ♥', W / 2, H * 0.44 + 4)
    ctx.fillStyle = '#3c1e12'
    ctx.fillText('♥  Dan & Antine · 20 Months  ♥', W / 2, H * 0.44)

    ctx.font = '700 44px "Quicksand", system-ui, sans-serif'
    ctx.fillStyle = 'rgba(255, 236, 198, 0.45)'
    ctx.fillText('always yours', W / 2, H * 0.68 + 2)
    ctx.fillStyle = '#5a311e'
    ctx.fillText('always yours', W / 2, H * 0.68)
    return
  }

  // Front face: "Happy 20th Monthsary Antine" in Fraunces italic + helpful garden hint underneath
  ctx.font = 'italic 600 118px "Fraunces", Georgia, serif'
  ctx.fillStyle = 'rgba(255, 240, 206, 0.65)'
  ctx.fillText(title, W / 2, H * 0.39 + 4)
  ctx.fillStyle = '#3d1924'
  ctx.fillText(title, W / 2, H * 0.39)

  // Delicate carved horizontal flourish divider
  ctx.strokeStyle = 'rgba(92, 46, 30, 0.45)'
  ctx.lineWidth = 3
  ctx.beginPath()
  ctx.moveTo(W * 0.24, H * 0.59)
  ctx.lineTo(W * 0.76, H * 0.59)
  ctx.stroke()

  ctx.font = '700 41px "Quicksand", system-ui, sans-serif'
  ctx.fillStyle = 'rgba(255, 240, 206, 0.55)'
  ctx.fillText(subtitle, W / 2, H * 0.75 + 2)
  ctx.fillStyle = '#4a2618'
  ctx.fillText(subtitle, W / 2, H * 0.75)
}

// Crisp carved lettering planes mounted flush onto the front & back of the Blender 3D oak signpost.
function WoodenSignLettering({ anchor, onSignClick }) {
  const { frontTex, backTex, frontCanvas, backCanvas } = useMemo(() => {
    const fc = document.createElement('canvas')
    fc.width = 2048
    fc.height = 512
    const bc = document.createElement('canvas')
    bc.width = 2048
    bc.height = 512

    const subtitle = 'tap each gerbera  ·  click the garden to bloom flowers  ·  drag to look around'
    drawSignTexture(fc, { title: message.title, subtitle })
    drawSignTexture(bc, { isBack: true })

    const ft = new THREE.CanvasTexture(fc)
    ft.colorSpace = THREE.SRGBColorSpace
    ft.anisotropy = 8
    const bt = new THREE.CanvasTexture(bc)
    bt.colorSpace = THREE.SRGBColorSpace
    bt.anisotropy = 8
    return { frontTex: ft, backTex: bt, frontCanvas: fc, backCanvas: bc }
  }, [])

  // Redraw cleanly once Fraunces & Quicksand web fonts finish loading so glyphs are razor sharp!
  useEffect(() => {
    let active = true
    const subtitle = 'tap each gerbera  ·  click the garden to bloom flowers  ·  drag to look around'
    document.fonts?.ready?.then(() => {
      if (!active) return
      drawSignTexture(frontCanvas, { title: message.title, subtitle })
      drawSignTexture(backCanvas, { isBack: true })
      frontTex.needsUpdate = true
      backTex.needsUpdate = true
    })
    return () => {
      active = false
      frontTex.dispose()
      backTex.dispose()
    }
  }, [frontCanvas, backCanvas, frontTex, backTex])

  const pos = anchor ? [anchor.position.x, anchor.position.y, anchor.position.z] : [0, 2.62, -4.65]
  const boardW = 4.92
  const boardH = 1.12
  const faceOffset = 0.088

  return (
    <group position={pos}>
      {/* Front carved lettering facing camera (+Z) */}
      <mesh
        position={[0, 0, faceOffset]}
        onClick={(e) => {
          e.stopPropagation()
          if (e.delta <= 6) onSignClick?.('GardenSign', e.point.clone())
        }}
      >
        <planeGeometry args={[boardW, boardH]} />
        <meshBasicMaterial map={frontTex} transparent depthWrite={false} polygonOffset polygonOffsetFactor={-1} />
      </mesh>

      {/* Secret carved message on the back face (-Z) when orbiting behind the sign */}
      <mesh
        position={[0, 0, -faceOffset]}
        rotation={[0, Math.PI, 0]}
        onClick={(e) => {
          e.stopPropagation()
          if (e.delta <= 6) onSignClick?.('GardenSign', e.point.clone())
        }}
      >
        <planeGeometry args={[boardW, boardH]} />
        <meshBasicMaterial map={backTex} transparent depthWrite={false} polygonOffset polygonOffsetFactor={-1} />
      </mesh>
    </group>
  )
}

// Full 360-degree sunlit Studio Ghibli flower garden built in Blender — interactive on click!
export default function GhibliBackdrop({ onGardenClick }) {
  const { nodes } = useGLTF(GARDEN_MODEL_URL)
  const {
    GardenRoot: garden,
    Clouds: clouds,
    SkyDome: sky,
    SunDisc: sun,
    DistantHills: distantHills,
    SignBoardAnchor: signAnchor,
  } = nodes

  const [hovered, setHovered] = useState(false)
  useCursor(hovered)

  useLayoutEffect(() => {
    for (const obj of [sky, clouds, sun, distantHills]) {
      if (!obj?.isMesh) continue
      obj.material = new THREE.MeshBasicMaterial({
        vertexColors: true,
        side: THREE.DoubleSide,
        toneMapped: false,
      })
    }
  }, [sky, clouds, sun, distantHills])

  useFrame((_, dt) => {
    if (clouds) {
      clouds.rotation.y += Math.min(dt, 0.1) * 0.012
    }
  })

  return (
    <group>
      <primitive
        object={garden}
        onPointerMove={(e) => {
          e.stopPropagation()
          setHovered(INTERACTIVE_NAMES.has(e.object?.name))
        }}
        onPointerOut={() => setHovered(false)}
        onClick={(e) => {
          e.stopPropagation()
          if (e.delta > 6) return
          const name = e.object?.name || ''
          onGardenClick?.(name, e.point.clone())
        }}
      />

      <WoodenSignLettering anchor={signAnchor} onSignClick={onGardenClick} />
    </group>
  )
}
