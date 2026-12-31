import { useEffect, useRef } from 'react'
import { useThree } from '@react-three/fiber'
import { ContactShadows, Environment, Lightformer, OrbitControls, Sparkles } from '@react-three/drei'
import GhibliBackdrop from './GhibliBackdrop.jsx'
import GardenInteractive from './GardenInteractive.jsx'
import GerberaBouquet from './GerberaBouquet.jsx'
import PhotoClothesline from './PhotoClothesline.jsx'
import FallingPetals from './FallingPetals.jsx'
import HeartBurst from './HeartBurst.jsx'
import { cameraDistance } from './layout.js'

export default function Experience({ activeIndex, onSelectGerbera, onPhotoClick, onReady }) {
  const hearts = useRef()
  const gardenFx = useRef()
  const portrait = useThree((s) => s.size.width / s.size.height < 0.9)

  useEffect(() => {
    onReady?.()
  }, []) // eslint-disable-line react-hooks/exhaustive-deps

  const handleGerberaSelect = (index, point, heartColor) => {
    hearts.current?.burst(point, 14, heartColor)
    onSelectGerbera?.(index)
  }

  const handlePhotoSelect = (index, point) => {
    hearts.current?.burst(point, 10, '#ff8cb8')
    onPhotoClick?.(index)
  }

  const handleGardenClick = (partName, point) => {
    if (
      partName === 'MeadowTerrain' ||
      partName === 'GardenFlowers' ||
      partName === 'GardenFoliage' ||
      partName === 'SteppingStones'
    ) {
      gardenFx.current?.plantFlower(point)
      hearts.current?.burst(point, 6)
    } else if (partName === 'GardenBushes') {
      gardenFx.current?.plantFlower(point)
      gardenFx.current?.sparkleProp(point)
    } else if (partName === 'TreeCanopies' || partName === 'TreeTrunks') {
      gardenFx.current?.shakeTree(point)
      hearts.current?.burst(point, 8, '#ff9ac4')
    } else if (partName === 'GardenPond') {
      gardenFx.current?.splashPond(point)
    } else if (
      partName === 'CozyCottage' ||
      partName === 'CottageDetails' ||
      partName === 'FenceAndBench' ||
      partName === 'ArchBlooms' ||
      partName === 'GardenSign' ||
      partName === 'GardenSignDetails'
    ) {
      gardenFx.current?.sparkleProp(point)
      hearts.current?.burst(point, 10, '#ff8cb8')
    } else if (partName === 'Clouds' || partName === 'SkyDome' || partName === 'SunDisc') {
      gardenFx.current?.twinkleSky(point)
    }
  }

  return (
    <>
      <ResponsiveCamera />

      {/* Warm cozy sunny-day lighting + soft rose-cream bounce so angled bouquet wrap glows warmly */}
      <hemisphereLight args={['#fffef8', '#ffe2ec', 0.95]} />
      <ambientLight intensity={0.48} color="#fff9f0" />
      <directionalLight position={[4, 6, 4.5]} intensity={1.95} color="#fff8e8" />
      <directionalLight position={[-3.5, 1.5, 5.2]} intensity={1.15} color="#ffedf2" />
      <directionalLight position={[0, 3.5, -5]} intensity={1.15} color="#e4f3ff" />

      {/* Soft sunlit sky & meadow reflections (offline procedural environment) */}
      <Environment resolution={256} frames={1} environmentIntensity={1.1}>
        <Lightformer form="rect" intensity={2.6} color="#fffcf0" position={[2, 6, 2]} scale={[10, 4, 1]} />
        <Lightformer form="circle" intensity={1.7} color="#dff2ff" position={[-6, 3, 2]} scale={5} />
        <Lightformer form="rect" intensity={1.3} color="#ffe0ea" position={[5, 0, -2]} scale={[5, 4, 1]} />
      </Environment>

      <GhibliBackdrop onGardenClick={handleGardenClick} />
      <GardenInteractive ref={gardenFx} />
      <PhotoClothesline onSelectPhoto={handlePhotoSelect} />

      <GerberaBouquet
        portrait={portrait}
        activeIndex={activeIndex}
        onSelectGerbera={handleGerberaSelect}
      />

      <FallingPetals count={36} />
      <HeartBurst ref={hearts} />

      {/* Gentle sunlit pollen motes drifting in the cozy garden breeze */}
      <Sparkles count={60} scale={[10, 5.5, 10]} size={2.7} speed={0.28} opacity={0.78} color="#fff6c4" />

      <ContactShadows position={[0, -1.85, 0]} opacity={0.22} scale={5} blur={2.8} far={3} color="#4e6b3f" />

      {/* Full 360-degree horizontal orbit so you can look all around the flower garden */}
      <OrbitControls
        makeDefault
        enablePan={false}
        enableDamping
        dampingFactor={0.07}
        minDistance={3.8}
        maxDistance={12.0}
        minPolarAngle={Math.PI * 0.20}
        maxPolarAngle={Math.PI * 0.68}
      />
    </>
  )
}

function ResponsiveCamera() {
  const camera = useThree((s) => s.camera)
  const controls = useThree((s) => s.controls)
  const distance = useThree((s) => cameraDistance(s.size.width / s.size.height))

  useEffect(() => {
    camera.position.setLength(distance)
    camera.updateProjectionMatrix()
    controls?.update()
  }, [camera, controls, distance])

  return null
}
