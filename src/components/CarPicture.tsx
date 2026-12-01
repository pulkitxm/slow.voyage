import { CarFront, type LucideIcon } from 'lucide-react'
import { useState } from 'react'
import { bodyFor, carSlug } from '../game/car-bodies'
import type { SupercarModel } from '../game/supercars'
import type { Settings } from '../game/world'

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
  const base = files[`../assets/models/cars/thumbs/${id}.webp`]
  const mask = files[`../assets/models/cars/thumbs/${id}-mask.webp`]
  return base && mask ? { base, mask } : null
}

export const supercarPicture = (model: SupercarModel) =>
  model === 'classic' ? 'supercar' : `supercar-${model}`

export function carPictureFor(settings: Settings) {
  const body = bodyFor(settings)
  if (body) return carSlug(body.name)
  return settings.vehicle === 'supercar'
    ? supercarPicture(settings.supercarModel)
    : settings.vehicle
}

const warmed = new Set<string>()

export function warmCarPicture(id: string) {
  const picture = carPicture(id)
  if (!picture || warmed.has(picture.base)) return
  const mask = new Image()
  mask.src = picture.mask
  const base = new Image()
  base.src = picture.base
  void Promise.all([base.decode(), mask.decode()])
    .then(() => warmed.add(picture.base))
    .catch(() => {})
}

export function CarPicture({
  id,
  paint,
  icon: Icon,
}: {
  id: string
  paint: string
  icon?: LucideIcon
}) {
  const [shown, setShown] = useState('')
  const picture = carPicture(id)
  const Placeholder = Icon ?? CarFront
  if (!picture)
    return (
      <span className="car-picture is-icon">
        <Placeholder size={34} />
      </span>
    )
  const mask = `url(${picture.mask})`
  const ready = warmed.has(picture.base)
  const loaded = ready || shown === picture.base
  return (
    <span className="car-picture" data-loaded={loaded}>
      {!loaded && <Placeholder size={34} className="car-picture-wait" />}
      <img
        src={picture.base}
        alt=""
        loading={ready ? 'eager' : 'lazy'}
        decoding={ready ? 'sync' : 'async'}
        draggable={false}
        onLoad={() => {
          const mask = new Image()
          mask.src = picture.mask
          void mask
            .decode()
            .catch(() => {})
            .finally(() => {
              warmed.add(picture.base)
              setShown(picture.base)
            })
        }}
      />
      <span
        className="car-picture-paint"
        style={{ backgroundColor: paint, maskImage: mask, WebkitMaskImage: mask }}
      />
    </span>
  )
}
