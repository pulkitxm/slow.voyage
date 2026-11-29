import {
  bodiesGap,
  bodyGap,
  bodyMarkGap,
  clearance,
  lineMarks,
  type Mark,
  markGap,
  type Solid,
} from './garage-clearance'
import { cameraRoom, crewSpace } from './garage-plan'
import type { Audit, GarageSession } from './garage-session'

const moved = new Set(['car', 'wheel', 'arm', 'pad', 'carriage'])

function at(mark: Mark) {
  return `${mark.u.toFixed(2)}, ${mark.v.toFixed(2)}, ${mark.y.toFixed(2)}`
}

export function inspect(session: GarageSession, audit: Audit = session.audit(), most = 1) {
  const found: string[] = []
  const fail = (_: GarageSession, text: string) => {
    found.push(text)
  }
  const { solids, people, lens } = audit
  const slack = clearance.slack
  for (const person of people) {
    const { body, index } = person
    const touching = (solid: Solid) => person.touch.includes(solid.name)
    const give = (solid: Solid) => (solid.name === 'wheel' ? clearance.dish : clearance.touch)
    for (const solid of solids) {
      const gap = bodyGap(solid, body)
      if (gap < -slack)
        fail(
          session,
          `Mechanic ${index} at ${body.u.toFixed(2)}, ${body.v.toFixed(2)} is ${(-gap).toFixed(3)} m inside the ${solid.name}`,
        )
      if (audit.moving && moved.has(solid.name) && gap < crewSpace.clear - 0.02)
        fail(session, `Mechanic ${index} stands ${gap.toFixed(2)} m from the moving ${solid.name}`)
      for (const knee of person.knees)
        if (markGap(solid, knee, clearance.knee) < -slack)
          fail(session, `Mechanic ${index} has a knee in the ${solid.name} at ${at(knee)}`)
      for (const hand of person.hands)
        if (markGap(solid, hand, clearance.hand) < -(touching(solid) ? give(solid) + 0.02 : slack))
          fail(session, `Mechanic ${index} has a hand in the ${solid.name} at ${at(hand)}`)
      for (const arm of person.arms)
        for (const mark of arm)
          if (markGap(solid, mark, clearance.arm) < -(touching(solid) ? give(solid) + 0.02 : slack))
            fail(session, `Mechanic ${index} has an arm in the ${solid.name} at ${at(mark)}`)
      if (person.tool)
        for (const mark of lineMarks(person.tool.from, person.tool.to))
          if (markGap(solid, mark, clearance.tool) < -(touching(solid) ? give(solid) : slack))
            fail(session, `Mechanic ${index} has a tool in the ${solid.name} at ${at(mark)}`)
      for (const item of person.carried)
        for (const mark of item.marks)
          if (markGap(solid, mark) < -(touching(solid) ? give(solid) : slack))
            fail(
              session,
              `Mechanic ${index} carries the ${item.name} through the ${solid.name} at ${at(mark)}`,
            )
    }
    for (const item of person.carried)
      for (const mark of item.marks)
        if (bodyMarkGap(body, mark) < -slack)
          fail(
            session,
            `Mechanic ${index} carries the ${item.name} through his own body at ${at(mark)}`,
          )
    for (const solid of solids)
      if (markGap(solid, person.head, clearance.head) < -slack)
        fail(session, `Mechanic ${index} has his head in the ${solid.name} at ${at(person.head)}`)
    for (const other of people) {
      if (other.index === index) continue
      const head = (mark: Mark, radius: number) =>
        Math.hypot(mark.u - person.head.u, mark.v - person.head.v, mark.y - person.head.y) <
        clearance.head + radius
      for (const arm of other.arms)
        for (const mark of arm)
          if (head(mark, clearance.arm))
            fail(
              session,
              `Mechanic ${other.index} has an arm through the head of mechanic ${index}`,
            )
      if (other.tool)
        for (const mark of lineMarks(other.tool.from, other.tool.to))
          if (head(mark, clearance.tool))
            fail(
              session,
              `Mechanic ${other.index} has a tool through the head of mechanic ${index}`,
            )
      for (const item of other.carried)
        for (const mark of item.marks)
          if (head(mark, 0))
            fail(
              session,
              `Mechanic ${other.index} carries the ${item.name} through the head of mechanic ${index}`,
            )
      if (bodiesGap(body, other.body) < 0)
        fail(session, `Mechanics ${index} and ${other.index} overlap`)
      for (const hand of other.hands)
        if (bodyMarkGap(body, hand, clearance.hand) < 0)
          fail(session, `Mechanic ${other.index} has a hand in mechanic ${index}`)
      for (const arm of other.arms)
        for (const mark of arm)
          if (bodyMarkGap(body, mark, clearance.arm) < 0)
            fail(session, `Mechanic ${other.index} has an arm in mechanic ${index} at ${at(mark)}`)
      if (person.tool)
        for (const mark of lineMarks(person.tool.from, person.tool.to))
          if (bodyMarkGap(other.body, mark, clearance.tool) < 0)
            fail(session, `Mechanic ${index} has a tool in mechanic ${other.index} at ${at(mark)}`)
      for (const item of other.carried)
        for (const mark of item.marks)
          if (bodyMarkGap(body, mark) < 0)
            fail(
              session,
              `Mechanic ${other.index} carries the ${item.name} through mechanic ${index}`,
            )
    }
    const away = Math.hypot(body.u - lens.u, body.v - lens.v)
    if (session.inside && away < cameraRoom.people)
      fail(session, `The lens is ${away.toFixed(2)} m from mechanic ${index}`)
  }
  for (const solid of solids) {
    const gap = markGap(solid, lens)
    if (gap < cameraRoom.solid - 0.02)
      fail(session, `The lens at ${at(lens)} is ${gap.toFixed(2)} m from the ${solid.name}`)
    if (solid.name === 'car' && session.inside && gap < cameraRoom.car - 0.02)
      fail(session, `The lens at ${at(lens)} is ${gap.toFixed(2)} m from the car`)
  }
  return found.slice(0, most)
}
