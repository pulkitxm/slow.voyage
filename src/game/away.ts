export const away = { still: 0.3, idle: 45 }

export interface Presence {
  speed: number
  throttle: number
  brake: number
  steer: number
  handbrake: boolean
}

export function resting(presence: Presence) {
  return (
    Math.abs(presence.speed) < away.still &&
    !presence.throttle &&
    !presence.brake &&
    !presence.steer &&
    !presence.handbrake
  )
}

export function idleTime(idle: number, elapsed: number, still: boolean) {
  return still ? idle + elapsed : 0
}
