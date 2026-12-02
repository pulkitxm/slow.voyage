export const away = { idle: 45 }

export interface Presence {
  throttle: number
  brake: number
  steer: number
  handbrake: boolean
  boost: boolean
}

export function untouched(presence: Presence) {
  return (
    !presence.throttle &&
    !presence.brake &&
    !presence.steer &&
    !presence.handbrake &&
    !presence.boost
  )
}

export function idleTime(idle: number, elapsed: number, untended: boolean) {
  return untended ? idle + elapsed : 0
}
