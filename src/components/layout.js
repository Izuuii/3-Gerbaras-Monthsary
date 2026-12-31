// Shared camera & responsive staging values for desktop and mobile screens.

export const FOV = 40

export function cameraDistance(aspect) {
  if (aspect < 0.6) return 9.6
  if (aspect < 0.9) return 8.6
  if (aspect < 1.3) return 7.6
  return 7.1
}
