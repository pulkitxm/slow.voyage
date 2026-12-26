# Long drives stay level

Work branch `work/long-drive`, started from `land/20-beams`.

## In short

- Memory no longer grows on a long drive. Script arrays in the jungle went from 200 to 570 MB in eight minutes. Now they stay near 200 MB for thirty minutes.
- Graphics buffers no longer grow. This leak only shows after ten minutes or more.
- In these drives far shadows cause no frame above 1 MB. The largest far shadow change is 0.32 MB. Before it was 1.62 MB.
- No shader program is made after the first five seconds, in any landscape.
- Three frames in 450,000 still send more than 1 MB. None has to do with far shadows. One of them is repaired in the last code commit. The other two are left, see below.
- The pictures are the same.

## What was wrong

1. **Old tiles stayed alive.** `SectionBatch` kept a list of all shapes it had seen. It only forgot a shape that had been placed. An empty shape is never placed, so it stayed in the list, and through its parent it kept the whole old tile. This was about 12 MB in 1,000 frames.
2. **Buffers of old tiles stayed on the graphics card.** The upload desk gives buffers back through one helper mesh. The renderer listens for that only once per frame. So the first shape of a frame was freed and the others were not. After 75,000 frames the forest held 13,900 buffers, now it holds 3,700.
3. **Far villages, tunnels and bridges behind the car were never forgotten.**
4. **Far shadows were sent almost whole.** One new tile moved many others in the list. At each origin step the whole list was laid at once, which took 2 ms.
5. **Late program.** In the forest it came at frame 13,356, which is 222 seconds. The object is the meadow of a tile in which no grass grows, for example at a tunnel or bridge. It had no colors per blade, so the renderer needed another version of the grass program. It also sent 0.91 MB for nothing.
6. **Other large frames.** Far shore houses moved many neighbours for one new house, up to 1.2 MB. The shore map sent 0.26 MB without telling the desk. The roaming meadow sent 0.37 MB again at an origin step. A tree pool moved its anchor in a frame that was already full.

## What changed

### Commit 1: tiles are forgotten, far shadows move a little at a time

| Saving | Count |
| --- | --- |
| Script arrays, jungle | grew 12 MB per 1,000 frames, now level |
| Far shadow bytes in a jungle drive of 28,800 frames | 186 MB before, 81 MB now |
| Largest far shadow change in a frame | 1.62 MB before, 0.32 MB now |
| Places drawn by far shadows, mean | 42,800 before, 14,600 now |
| Late programs | one in jungle, forest and alpine before, none now |

- A tile of far shadows keeps its place. New tiles go into gaps. One tile moves down in a quiet frame when the list has too many gaps.
- The copy for the next origin is laid in parts of 2,048 rows, up to 40 m ahead.
- Far shores wait when far shadows have changed in the same frame.
- In rain and at night hidden far shadows no longer hold up the desk.
- The empty meadow is not drawn at all.
- Far villages out of reach are forgotten. Tunnels and bridges have a limit of 256.

### Commit 2: buffers leave the card, no frame sends too much

| Saving | Count |
| --- | --- |
| Buffers after 75,000 frames in the forest | 13,900 before, 3,700 now |
| Bytes in those buffers | 197 MB before, 119 MB now |
| Far shore houses, bytes in 40,000 frames of forest | 41 MB before, 15 MB now |
| Far shore houses, largest frame in the test | 1.22 MB before, below 0.41 MB now |
| Roaming meadow at an origin step in the test | 0.19 MB before, below 0.05 MB now |

### Commit 3: tree pools wait for a quiet frame

A pool that moves its anchor waits when the desk already sends more than 0.1 MB. It never waits beyond the reach it was already allowed. This can be dropped alone by reverting the commit.

## Numbers on a long drive

200 km/h, seed 42, day. Each row compares the first, middle and last third of the samples after the first five minutes. A sample was taken every 1,000 frames after a forced clean up of memory.

| Landscape | Frames | Script memory MB | Script arrays MB | Buffers | Buffers MB | Textures | Textures MB | Geometries | Programs | Scene objects | Frames over 1 MB | Late programs |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| jungle | 108,000 | 82 / 83 / 84 | 199 / 201 / 201 | 3448 / 3487 / 3560 | 137 / 138 / 140 | 157 / 162 / 159 | 264 / 264 / 264 | 411 / 411 / 425 | 214 / 214 / 214 | 2220 / 2345 / 2213 | 1 | 0 |
| forest | 108,000 | 106 / 105 / 106 | 188 / 189 / 191 | 3724 / 3592 / 3899 | 118 / 118 / 121 | 166 / 165 / 164 | 264 / 264 / 264 | 432 / 414 / 446 | 214 / 214 / 214 | 2500 / 2324 / 2411 | 0 | 0 |
| alpine | 54,000 | 80 / 81 / 81 | 194 / 196 / 195 | 3519 / 3549 / 3455 | 127 / 127 / 127 | 160 / 168 / 159 | 270 / 271 / 270 | 434 / 425 / 422 | 215 / 215 / 215 | 2105 / 2429 / 2079 | 1 | 0 |
| fjord | 54,000 | 81 / 81 / 81 | 191 / 191 / 193 | 3343 / 3211 / 3519 | 122 / 121 / 124 | 178 / 177 / 172 | 266 / 266 / 266 | 437 / 418 / 448 | 215 / 215 / 215 | 2904 / 2826 / 2622 | 1 | 0 |
| desert | 54,000 | 73 / 72 / 72 | 166 / 166 / 166 | 3129 / 3025 / 3104 | 106 / 105 / 106 | 184 / 181 / 177 | 272 / 272 / 272 | 420 / 414 / 416 | 212 / 212 / 212 | 2960 / 2828 / 2662 | 0 | 0 |
| canyon | 36,000 | 72 / 71 / 71 | 175 / 176 / 180 | 2816 / 2689 / 2678 | 112 / 112 / 114 | 191 / 187 / 193 | 266 / 266 / 266 | 358 / 352 / 346 | 212 / 212 / 212 | 2815 / 2554 / 2589 | 0 | 0 |
| highlands | 36,000 | 79 / 77 / 77 | 184 / 181 / 182 | 3801 / 3642 / 3669 | 116 / 115 / 116 | 196 / 182 / 183 | 269 / 269 / 269 | 472 / 458 / 461 | 215 / 215 / 215 | 3627 / 3156 / 3160 | 0 | 0 |

All numbers are level after the first five minutes. Before this work script memory, script arrays, buffers and bytes of buffers were not level.

Before, for comparison, from frame 2,000 on:

| Landscape | Frames | Script memory MB | Script arrays MB | Buffers | Buffers MB | Textures | Textures MB | Geometries | Programs | Scene objects | Frames over 1 MB | Late programs |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| jungle | 29,000 | 86 / 94 / 100 | 261 / 387 / 516 | 3860 / 4683 / 5264 | 142 / 150 / 152 | 156 / 156 / 157 | 264 / 264 / 264 | 415 / 412 / 410 | 214 / 214 / 215 | 2376 / 2291 / 2200 | 16 | 1 |
| forest | 21,000 | 119 / 146 / 177 | 206 / 242 / 288 | 4132 / 4500 / 5227 | 120 / 124 / 132 | 148 / 160 / 164 | 263 / 264 / 264 | 440 / 399 / 360 | 214 / 214 / 215 | 2191 / 2429 / 2279 | 1 | 1 |
| alpine | 21,000 | 85 / 91 / 98 | 222 / 280 / 342 | 4036 / 4516 / 4896 | 131 / 135 / 136 | 168 / 161 / 162 | 271 / 270 / 270 | 442 / 431 / 427 | 215 / 216 / 216 | 2518 / 2200 / 2149 | 0 | 1 |
| fjord | 11,000 | 81 / 84 / 85 | 198 / 213 / 226 | 3606 / 3542 / 3571 | 121 / 121 / 123 | 165 / 178 / 176 | 266 / 266 / 266 | 451 / 440 / 439 | 215 / 215 / 215 | 2614 / 2973 / 2819 | 4 | 0 |
| desert | 11,000 | 74 / 75 / 76 | 173 / 179 / 182 | 3206 / 3280 / 3060 | 106 / 107 / 106 | 188 / 187 / 189 | 272 / 272 / 272 | 431 / 433 / 396 | 212 / 212 / 212 | 3176 / 3084 / 3095 | 0 | 0 |
| canyon | 11,000 | 73 / 76 / 78 | 190 / 205 / 220 | 3143 / 3251 / 3065 | 116 / 118 / 116 | 177 / 190 / 200 | 266 / 266 / 266 | 397 / 405 / 376 | 212 / 212 / 212 | 2748 / 3044 / 3051 | 1 | 0 |
| highlands | 11,000 | 77 / 80 / 82 | 188 / 202 / 219 | 3781 / 3814 / 3977 | 117 / 117 / 118 | 182 / 189 / 178 | 269 / 269 / 269 | 457 / 448 / 456 | 215 / 215 / 215 | 3147 / 3337 / 2985 | 1 | 0 |

The drives before were stopped early, since the growth was plain. Fjord, desert, canyon and highlands ran for three minutes before.

### Small lists that still rise

They all have a limit or come to rest.

| List | From | To | Why it may stay |
| --- | --- | --- | --- |
| Free rooms in section batches | 75 | 270 | Comes to rest. The batches themselves stay at about 20. |
| Parked cars by stretch | 10 | 154 | Limit 256, with a test |
| Houses, farms and landmarks by stretch | 5 | 90 | Limit 256 each |
| Waterfalls by stretch | 4 | 9 | Limit 64 |
| Road bends for traffic | 0 | 3,900 | Limit 4,000, with a test |
| Landmarks found on the small map | 0 | 7 | One small number for each landmark found. It is the memory of the map. |

## Frames over 1 MB that are left

- Alpine, frame 28,876: 1.13 MB. Fjord, frame 11,888: 1.82 MB. In both the tree pool of the mirror becomes too small and doubles its room, so it is sent whole. It happens once for each doubling. It was there before. A repair would fill the larger pool ahead of time, and that means rebuilding a part of the tree pool. I left it.
- Jungle, frame 6,986: 1.10 MB. This is repaired by commit 3. I drove 9,000 frames of jungle again with commit 3 and there was none.

## Cost

- Far shadows take 0.0020 ms a frame on average, 0.0038 ms before. The 2 ms step at each origin step (every 1,106 frames) is gone. This was measured alone on a quiet machine with a recorded jungle drive, twice for each version.
- In each run one or two frames took 2 to 5 ms, each time at another place. That is the machine cleaning memory. They were there before too.
- The other changes send less and do nothing in most frames. I did not measure them one by one.
- Estimate for the graphics card: less work. Far shadows draw a third of the places. No new texture, pass, program or shader line.

## How it was tested

- The full local check passed before each of the three code commits. On the last one 5,137 unit tests and 14 offline tests passed and none failed, with formatting, YAML and types.
- New tests drive past many tiles without a page. The tests for the repairs were run against the old code and failed there. The two tests for limits that were already in place pass on both.
  - Forest and jungle forget the tiles behind the car.
  - A shape that is never shown lets its tile go.
  - A drive past 200 tiles leaves no buffer on the card. The old code kept 1,008.
  - An empty meadow asks for no program and no upload.
  - Far shadows: a long drive with an origin step. None is missing, double or old on the card, and no change is large.
  - Far shores: 5.6 km of forest. A house that stays is there exactly once in each frame.
  - Far shores and far shadows do not change in one frame.
  - Limits for tunnels, parked cars and bends.
- Stills of forest and jungle, chase view, day, seed 42, at 20 and at 60 seconds. Three of the four are the same in every pixel. In the jungle at 60 seconds 3 of 518,400 pixels differ by 1 of 255.
- `sheet-20s.png` and `sheet-60s.png` show before, after and the difference made 32 times stronger.

## What was not tested

- No real graphics card. All drives used a stand-in for the card. The stills came from a software renderer.
- The thirty minute drives ran on the state of commit 2. The stills are from the state of commit 2 too. Commit 3 had a drive of 9,000 frames in the jungle and the full check.
- Night, rain and winter were not driven for long.
- The browser tests of the project were not run.

## Choices

- Far shadows darken the ground by multiplying, so their order in the list does not matter. The old test compared the rows in order. It now compares them sorted.
- The empty meadow stays in its tile and is only hidden from all cameras. Taking it out changed the stored record of the tile stream.
- Far shore houses may now appear a few frames later, since they come in parts. They stand beyond the near scenery.

## Files outside the list

- `src/game/section-batch.ts`, `src/game/crossings.ts`, `src/game/terrain.ts`: the places where something grew, and the empty meadow.
- `src/game/shore-depth.ts`, `src/game/roaming-meadow.ts`, `src/game/tree-pool.ts` and their tests in `water.test.ts`, `roaming-meadow.test.ts`, `tree-pool.test.ts`: large frames.
- New: `src/game/loose-places.ts` and its test, `src/game/long-drive.test.ts`.
- New: `scripts/level-drive.ts`, `scripts/level-drive-page.ts`, `scripts/level-drive.test.ts`. This is the drive that made the numbers above.
- `scripts/upload-log.ts`: one function is now shared.

## Worth a look on a real graphics card

- Drive the jungle for ten minutes and watch the memory of the tab.
- Far shadows on open ground while the car passes a kilometre mark. They must not blink.
- Houses on far shores in the alpine landscape while driving fast.
