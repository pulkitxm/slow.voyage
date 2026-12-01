export const roadLayout = {
  shoulder: 0.4,
  verge: 0.8,
  surfaceRecess: 0.02,
  railGap: 0.4,
  railHeight: 0.78,
  railSegmentLength: 5,
  edgeWidth: 0.06,
  centerWidth: 0.12,
  dashLength: 3,
  dashPeriod: 6,
}

export const roadWidths = ['narrow', 'normal', 'wide'] as const
export type RoadWidth = (typeof roadWidths)[number]

export interface Roadway {
  halfWidth: number
  edgeInset: number
  lane: number
  railOffset: number
  widening: number
}

const slimmest = 3

function roadway(halfWidth: number, edgeInset: number, lane: number): Roadway {
  return {
    halfWidth,
    edgeInset,
    lane,
    railOffset: halfWidth + roadLayout.railGap,
    widening: halfWidth - slimmest,
  }
}

export const roadways: Record<RoadWidth, Roadway> = {
  narrow: roadway(slimmest, 0.14, 1.5),
  normal: roadway(4, 0.14, 2),
  wide: roadway(5.5, 1.3, 2.1),
}

export function guardrailAt(
  world: { guardrail(s: number, side: number): boolean },
  s: number,
  side: number,
) {
  const midpoint =
    (Math.floor(s / roadLayout.railSegmentLength) + 0.5) * roadLayout.railSegmentLength
  return world.guardrail(midpoint, side)
}

export interface RoadSample {
  x: number
  y: number
  dx: number
  dy: number
  yaw: number
}

export function roadPoint(road: RoadSample, s: number, distance: number) {
  return {
    x: road.x + Math.cos(road.yaw) * distance,
    y: road.y,
    s: s + Math.sin(road.yaw) * distance,
  }
}

export function roadCoordinates(
  world: { road(s: number): RoadSample },
  x: number,
  s: number,
  start?: RoadSample,
) {
  let along = s
  let road = start ?? world.road(along)
  for (let iteration = 0; iteration < 5; iteration++) {
    const correction = ((x - road.x) * road.dx + s - along) / (1 + road.dx * road.dx)
    if (Math.abs(correction) < 0.000001) break
    along += correction
    road = world.road(along)
  }
  return {
    road,
    s: along,
    distance: (x - road.x) * Math.cos(road.yaw) + (s - along) * Math.sin(road.yaw),
  }
}
