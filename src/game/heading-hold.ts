import { angleDifference, clamp, type SteeringSource } from './world'

export const headingHold = {
  slowest: 0.5,
  blend: 1.5,
  centred: 0.012,
  quiet: 0.01,
  parallel: 0.005,
  recover: 0.4,
  damping: 0.3,
  gripShare: 0.5,
  most: 0.03,
  release: 0.2,
}

export interface HeldState {
  yaw: number
  yawRate: number
  speed: number
}

export function handsOff(steer: number, source: SteeringSource | null) {
  return steer === 0 && source !== 'mouse' && source !== 'automatic'
}

export class HeadingHold {
  heading: number | null = null

  reset() {
    this.heading = null
  }

  trim(
    state: HeldState,
    steering: number,
    free: boolean,
    wheelbase: number,
    gripSteering: number,
    road: number | null = null,
  ) {
    const speed = Math.abs(state.speed)
    if (!free || speed < headingHold.slowest || Math.abs(steering) > headingHold.centred) {
      this.reset()
      return 0
    }
    if (this.heading === null) {
      if (Math.abs(state.yawRate) > headingHold.quiet) return 0
      this.heading = state.yaw
    }
    if (road !== null && Math.abs(angleDifference(state.yaw, road)) < headingHold.parallel)
      this.heading = road
    const error = angleDifference(state.yaw, this.heading)
    if (Math.abs(error) > headingHold.release) {
      this.heading = state.yaw
      return 0
    }
    const wanted = -error / headingHold.recover - headingHold.damping * state.yawRate
    const limit = Math.min(headingHold.most, gripSteering * headingHold.gripShare)
    const reach = clamp((speed - headingHold.slowest) / headingHold.blend, 0, 1)
    return clamp((wheelbase * wanted) / state.speed, -limit, limit) * reach
  }
}
