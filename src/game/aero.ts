export const aero = { downforce: 0.00125, onset: 70, gravity: 9.81 }

export function downforce(speed: number) {
  return aero.downforce * Math.max(0, speed * speed - aero.onset * aero.onset)
}

export function gravityShare(speed: number) {
  return aero.gravity / (aero.gravity + downforce(speed))
}
