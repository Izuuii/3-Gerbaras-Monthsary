import { Suspense, useCallback, useEffect, useState } from 'react'
import * as THREE from 'three'
import { Canvas } from '@react-three/fiber'
import Experience from './components/Experience.jsx'
import MessageOverlay from './components/MessageOverlay.jsx'
import Lightbox from './components/Lightbox.jsx'
import Loader from './components/Loader.jsx'
import Music from './components/Music.jsx'
import { FOV } from './components/layout.js'
import { gerberaMessages } from './message.js'

export default function App() {
  const [sceneLoaded, setSceneLoaded] = useState(false)
  const [introDone, setIntroDone] = useState(false)
  const [activeIndex, setActiveIndex] = useState(null)
  const [photoIndex, setPhotoIndex] = useState(null)
  const [readIds, setReadIds] = useState(() => new Set())

  // Give the blooming 3-Gerbera loader a smooth moment to unfurl before revealing the garden
  useEffect(() => {
    const id = setTimeout(() => setIntroDone(true), 1200)
    return () => clearTimeout(id)
  }, [])

  const ready = sceneLoaded && introDone

  const handleSelectGerbera = useCallback((index) => {
    setPhotoIndex(null)
    setActiveIndex(index)
    const id = gerberaMessages[index]?.id
    if (!id) return
    setReadIds((prev) => {
      if (prev.has(id)) return prev
      const next = new Set(prev)
      next.add(id)
      return next
    })
  }, [])

  const handleSelectPhoto = useCallback((index) => {
    setActiveIndex(null)
    setPhotoIndex(index)
  }, [])

  const handleClose = useCallback(() => {
    setActiveIndex(null)
  }, [])

  return (
    <>
      <Canvas
        style={{ position: 'fixed', inset: 0 }}
        dpr={[1, 2]}
        camera={{ position: [0, 0.35, 7], fov: FOV, near: 0.1, far: 110 }}
        gl={{ antialias: true, alpha: true }}
        onCreated={({ gl }) => {
          gl.toneMapping = THREE.NeutralToneMapping
          gl.toneMappingExposure = 1.04
        }}
      >
        <Suspense fallback={null}>
          <Experience
            activeIndex={activeIndex}
            onSelectGerbera={handleSelectGerbera}
            onPhotoClick={handleSelectPhoto}
            onReady={() => setSceneLoaded(true)}
          />
        </Suspense>
      </Canvas>

      <MessageOverlay
        index={activeIndex}
        readIds={readIds}
        onSelect={handleSelectGerbera}
        onClose={handleClose}
      />

      <Lightbox index={photoIndex} onChange={setPhotoIndex} />

      <Music />
      <Loader ready={ready} />
    </>
  )
}
