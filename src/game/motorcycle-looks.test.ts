import { expect, test } from 'bun:test'
import type * as THREE from 'three'
import { GrimeUniforms } from './grime'
import { bikeLooks } from './motorcycle'

test('bike looks warm every shader a dressed bike draws', () => {
  const looks = bikeLooks(new GrimeUniforms())
  const variants = looks.specimens().map(({ material, rgba }) => {
    const look = material as THREE.MeshStandardMaterial
    return [
      look.vertexColors,
      rgba === true,
      look.transparent,
      look.customProgramCacheKey().replace(/^.*?\}/, ''),
    ].join(' ')
  })
  expect(variants.sort()).toEqual(
    [
      'false false false -grime-seated',
      'true false false -grime-seated',
      'true true false ',
      'true true false -grime-seated',
      'true true false -skyline-detailed',
      'true true false -skyline-detailed-grime-seated',
      'true true true ',
    ].sort(),
  )
  looks.dispose()
})
