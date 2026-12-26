# Full checks of the last two landing steps

| Step | Commit | Tree | Unit tests | Offline tests | Minutes | State |
| --- | --- | --- | --- | --- | --- | --- |
| 11 land/11-post-lean | d332606fd574 | 45bfd52979496bf6f0c720bcdcdca98c70a96faf | 5010 passed, 0 failed | 14 passed, 0 failed | 15 | ready to land |
| 12 land/12-upload-spikes | e733bc06f5f6 | 671bb68eda6eb1fb6bbd14756f2cb502146e1b6c | 5038 passed, 0 failed | 14 passed, 0 failed | 15 | full check passed, further runs under way |

## What failed and why

Nothing. Both full checks passed on the first run.
Step 10 is on main now as 216a02b54715. Its tree is the same as the one these two steps stand on.

## a. Uploads at 200 km/h

scripts/upload-log.ts with --check=60, 120 s at 200 km/h, by day, seed 42, two lanes. All numbers count from 5 s on.

| Landscape | Largest frame | Frames over 1 MB of 6900 | Stale values | Programs made | Missing ground |
| --- | --- | --- | --- | --- | --- |
| alpine | 1.44 MB | 189 | 0 | 0 | 0 |
| canyon | 1.59 MB | 571 | 0 | 0 | 0 |
| desert | 1.50 MB | 1461 | 0 | 0 | 0 |
| fjord | 1.15 MB | 6 | 0 | 0 | 0 |
| forest | 1.11 MB | 1 | 0 | 0 | 0 |
| highlands | 0.99 MB | 0 | 0 | 0 | 0 |
| jungle | 1.05 MB | 3 | 0 | 0 | 0 |

The promise of step 12, no frame over 1 MB, does not hold in six landscapes on this base. The owner is the new water of step 8, water.film in src/game/water.ts. The upload code of step 12 itself is not at fault.
When no shoreline is near, the outline queues a range of length 0. WebGL reads length 0 as "all that follows". So the whole empty buffer of 0.59 MB is sent each time, and nothing of it is drawn. This also happens on main.
Patches are beside this report. The measurement with them is running.

## b. Browser tests

bun run test:browser on land/12-upload-spikes, software renderer, no limit changed: 14 passed, 0 failed, none ran out of time. The tests took 180 s of the 360 s limit. The slowest one took 49.8 s, the garage stop.
So there was no failure to compare with main.

## c. Stills before and after

Not run yet.
