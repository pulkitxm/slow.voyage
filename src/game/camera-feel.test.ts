import { expect, test } from 'bun:test'
import * as THREE from 'three'
import { cameraFeel, cameraReach, cameraRush, DrivingCamera, poise } from './camera'
import { defaults, World } from './world'

function roll(camera: THREE.PerspectiveCamera) {
  return new THREE.Euler().setFromQuaternion(camera.quaternion, 'YXZ').z
}

function drive(motion: number, turning: number, braking = 0) {
  const world = new World({ ...defaults })
  const camera = new THREE.PerspectiveCamera(68, 16 / 9, 0.1, 3000)
  const view = new DrivingCamera(camera)
  view.motion = motion
  const road = world.road(200)
  const subject = { x: road.x, y: road.y, s: 200, yaw: road.yaw, speed: 30 }
  let steepest = 0
  let widest = 0
  for (let step = 0; step < 90; step++) {
    subject.yaw += (turning * 1) / 60
    subject.speed = Math.max(5, subject.speed - (braking * 1) / 60)
    subject.s += (subject.speed * Math.cos(subject.yaw)) / 60
    subject.x -= (subject.speed * Math.sin(subject.yaw)) / 60
    view.update(subject, world, 'cockpit', 1 / 60)
    steepest = Math.max(steepest, Math.abs(roll(camera)))
    widest = Math.max(widest, camera.fov)
  }
  return { steepest, widest }
}

test('the view leans in a bend and stays level on the straight', () => {
  expect(drive(1, 0.5).steepest).toBeGreaterThan(0.01)
  expect(drive(1, 0.5).steepest).toBeLessThanOrEqual(cameraFeel.leanLimit + 0.005)
  expect(drive(1, 0).steepest).toBeLessThan(0.003)
})

test('steady camera motion removes the lean and narrows the speed widening', () => {
  expect(drive(0, 0.5).steepest).toBeLessThan(1e-6)
  expect(drive(0, 0).widest).toBeLessThan(drive(1, 0).widest)
})

function tilt(camera: THREE.PerspectiveCamera) {
  return new THREE.Euler().setFromQuaternion(camera.quaternion, 'YXZ').x
}

function surge(speed: number, push: number, boosting = false) {
  const world = new World({ ...defaults, roadMode: 'straight' })
  const camera = new THREE.PerspectiveCamera(68, 16 / 9, 0.1, 3000)
  const view = new DrivingCamera(camera)
  const road = world.road(200)
  const subject = { x: road.x, y: road.y, s: 200, yaw: road.yaw, speed, boosting }
  for (let step = 0; step < 120; step++) view.update(subject, world, 'chase', 1 / 60)
  const level = tilt(camera)
  let swing = 0
  let widest = camera.fov
  let narrowest = camera.fov
  for (let step = 0; step < 240; step++) {
    subject.speed += ((Math.floor(step / 30) % 2 ? -push : push) * 1) / 60
    view.update(subject, world, 'chase', 1 / 60)
    swing = Math.max(swing, Math.abs(tilt(camera) - level))
    widest = Math.max(widest, camera.fov)
    narrowest = Math.min(narrowest, camera.fov)
  }
  return {
    swing,
    pump: widest - narrowest,
    fov: camera.fov,
    back: camera.position.distanceTo(view.target),
  }
}

test('the view still tips under a hard push at town speed', () => {
  expect(surge(15, 10).swing).toBeGreaterThan(0.01)
  expect(surge(15, 10).swing).toBeLessThanOrEqual(cameraFeel.diveLimit + 0.005)
})

test('at speed the same pushes barely move the view', () => {
  expect(surge(110, 10).swing).toBeLessThan(0.006)
  expect(surge(110, 10).swing).toBeLessThan(surge(15, 10).swing / 3)
})

test('the view keeps its full feel through town speeds and a fifth of it when fast', () => {
  expect(poise(0)).toBe(1)
  expect(poise(cameraFeel.poiseFrom)).toBe(1)
  expect(poise(cameraFeel.poiseFrom + cameraFeel.poiseSpan)).toBeCloseTo(cameraFeel.poiseShare, 10)
  expect(poise(-200)).toBeCloseTo(cameraFeel.poiseShare, 10)
  expect(poise(45)).toBeLessThan(poise(35))
})

test('boost opens the view gently, less so when fast, and lets it close slowly', () => {
  const opened = (speed: number) => surge(speed, 0, true).fov - surge(speed, 0).fov
  expect(cameraRush.fall).toBeLessThan(cameraRush.rise)
  expect(opened(15)).toBeGreaterThan(2)
  expect(opened(15)).toBeLessThanOrEqual(cameraRush.fov + 0.01)
  expect(opened(110)).toBeLessThan(opened(15) * 0.6)
  expect(opened(110)).toBeGreaterThan(1)
})

test('the chase camera stops falling back once the car is very fast', () => {
  expect(surge(cameraReach.fastest * 2, 0).back).toBeCloseTo(surge(cameraReach.fastest, 0).back, 6)
  expect(surge(cameraReach.fastest, 0).back).toBeGreaterThan(surge(20, 0).back)
})
