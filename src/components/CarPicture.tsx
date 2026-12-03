import { CarFront, type LucideIcon } from 'lucide-react'
import { useState } from 'react'
import { carPicture, warmedPictures } from '../game/car-pictures'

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
  const ready = warmedPictures.has(picture.base)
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
              warmedPictures.add(picture.base)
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
