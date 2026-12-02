import { expect, test } from 'bun:test'
import * as THREE from 'three'
import { gearLabel } from './car-cockpit'
import {
  createBadge,
  createDial,
  createInstrumentMaterials,
  createReadout,
  revsMaximum,
} from './gauges'

test.each([140, 220, 340])(
  '%i km/h speedometer agrees with physical speed in either direction',
  (range) => {
    const theme = createInstrumentMaterials()
    const instrument = createDial({ kind: 'speed', radius: 0.08, maximum: range }, theme)
    instrument.update(0)
    expect(instrument.needle.rotation.z).toBeCloseTo((Math.PI * 2) / 3, 8)
    instrument.update(range / 2 / 3.6)
    expect(instrument.needle.rotation.z).toBeCloseTo(0, 8)
    instrument.update(-range / 2 / 3.6)
    expect(instrument.needle.rotation.z).toBeCloseTo(0, 8)
    instrument.update(range / 3.6)
    expect(instrument.needle.rotation.z).toBeCloseTo((-Math.PI * 2) / 3, 8)
    instrument.update(range)
    expect(instrument.needle.rotation.z).toBeCloseTo((-Math.PI * 2) / 3, 8)
    instrument.group.traverse((object) => {
      if (object instanceof THREE.Mesh) object.geometry.dispose()
    })
    for (const material of theme.materials) material.dispose()
  },
)

test('tachometer sweeps to its redline band and marks the red zone', () => {
  const theme = createInstrumentMaterials()
  const maximum = revsMaximum(6500)
  expect(maximum).toBe(8000)
  const instrument = createDial({ kind: 'revs', radius: 0.06, maximum, redline: 6500 }, theme)
  instrument.update(4000)
  expect(instrument.needle.rotation.z).toBeCloseTo(0, 8)
  instrument.update(9000)
  expect(instrument.needle.rotation.z).toBeCloseTo((-Math.PI * 2) / 3, 8)
  const red: THREE.Mesh[] = []
  instrument.group.traverse((object) => {
    if (object instanceof THREE.Mesh && object.material === theme.warning) red.push(object)
  })
  expect(red.length).toBeGreaterThan(3)
})

test('segment readout lights the right digits and right-aligns numbers', () => {
  const theme = createInstrumentMaterials()
  const readout = createReadout(3, 0.02, theme)
  const lit = () =>
    readout.group.children.filter(
      (child) => child instanceof THREE.Mesh && child.material === theme.lit,
    ).length
  readout.show('88')
  expect(lit()).toBe(14)
  readout.show('1')
  expect(lit()).toBe(2)
  readout.show('n')
  expect(lit()).toBe(3)
  readout.show('')
  expect(lit()).toBe(0)
})

test('gear readout shows neutral, reverse and the engaged gear', () => {
  expect(gearLabel(0, 3)).toBe('n')
  expect(gearLabel(3, 12)).toBe('3')
  expect(gearLabel(1, -2)).toBe('r')
})

test.each(['roundel', 'shield', 'oval', 'wings', 'wordmark'] as const)(
  '%s badge carries lettering inside its outline',
  (shape) => {
    const metal = new THREE.MeshStandardMaterial()
    const badge = createBadge({ text: 'HALDEN', shape, enamel: '#123456', size: 0.05 }, metal)
    const bounds = new THREE.Box3().setFromObject(badge.group).getSize(new THREE.Vector3())
    expect(bounds.x).toBeGreaterThan(0.01)
    expect(bounds.y).toBeGreaterThan(0.005)
    expect(bounds.x).toBeLessThan(shape === 'wordmark' ? 0.5 : 0.2)
  },
)

test('printed dial is drawn from the first frame so its texture never loads late', () => {
  const idle = () => {}
  const context = {
    fillStyle: '',
    translate: idle,
    scale: idle,
    rotate: idle,
    save: idle,
    restore: idle,
    fillRect: idle,
    beginPath: idle,
    moveTo: idle,
    lineTo: idle,
    closePath: idle,
    fill: idle,
    getImageData: () => ({ data: new Uint8ClampedArray(512 * 512 * 4) }),
  }
  const canvas = { width: 0, height: 0, getContext: () => context }
  Object.assign(globalThis, { document: { createElement: () => canvas } })
  const theme = createInstrumentMaterials()
  const instrument = createDial({ kind: 'speed', radius: 0.08, maximum: 140 }, theme, true)
  Reflect.deleteProperty(globalThis, 'document')
  const dial = instrument.group.getObjectByName('printed-dial')
  expect(dial).toBeInstanceOf(THREE.Mesh)
  expect(dial?.frustumCulled).toBe(false)
  instrument.group.traverse((object) => {
    if (object instanceof THREE.Mesh) object.geometry.dispose()
  })
  for (const material of theme.materials) material.dispose()
})
