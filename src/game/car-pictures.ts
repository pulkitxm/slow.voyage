import { type BodyChoice, bodyFor, carSlug } from './car-bodies'
import type { SupercarModel } from './supercars'
import type { Settings } from './world'

const folder = '../assets/models/cars/thumbs/'
let pictures: Record<string, string> | null = null

function pictureFiles() {
  if (!pictures) {
    try {
      pictures = import.meta.glob<string>('../assets/models/cars/thumbs/*.webp', {
        query: '?url',
        import: 'default',
        eager: true,
      })
    } catch {
      pictures = {}
    }
  }
  return pictures
}

export function carPicture(id: string) {
  const files = pictureFiles()
  const base = files[`${folder}${id}.webp`]
  const mask = files[`${folder}${id}-mask.webp`]
  return base && mask ? { base, mask } : null
}

export function carPictureIds() {
  return Object.keys(pictureFiles())
    .map((path) => path.slice(folder.length, -'.webp'.length))
    .filter((id) => !id.endsWith('-mask'))
    .sort()
}

export const warmedPictures = new Set<string>()

export function warmCarPicture(id: string) {
  const picture = carPicture(id)
  if (!picture || warmedPictures.has(picture.base)) return Promise.resolve()
  const mask = new Image()
  mask.src = picture.mask
  const base = new Image()
  base.src = picture.base
  return Promise.all([base.decode(), mask.decode()])
    .then(() => {
      warmedPictures.add(picture.base)
    })
    .catch(() => {})
}

export const supercarPicture = (model: SupercarModel) =>
  model === 'classic' ? 'supercar' : `supercar-${model}`

export function carPictureFor(settings: BodyChoice & Pick<Settings, 'supercarModel'>) {
  const body = bodyFor(settings)
  if (body) return carSlug(body.name)
  return settings.vehicle === 'supercar'
    ? supercarPicture(settings.supercarModel)
    : settings.vehicle
}
