import * as THREE from 'three'

export function heartShape() {
  const s = new THREE.Shape()
  s.moveTo(0, -0.5)
  s.bezierCurveTo(-0.12, -0.38, -0.5, -0.12, -0.5, 0.14)
  s.bezierCurveTo(-0.5, 0.4, -0.22, 0.55, 0, 0.3)
  s.bezierCurveTo(0.22, 0.55, 0.5, 0.4, 0.5, 0.14)
  s.bezierCurveTo(0.5, -0.12, 0.12, -0.38, 0, -0.5)
  return s
}

const flatHeart = new THREE.ShapeGeometry(heartShape(), 16)

export default function Heart({ color = '#ff85b3', ...props }) {
  return (
    <mesh geometry={flatHeart} {...props}>
      <meshBasicMaterial color={color} toneMapped={false} side={THREE.DoubleSide} />
    </mesh>
  )
}
