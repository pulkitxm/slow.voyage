# The last picture pass at high

## In short

- By count the last pass now does about half of its former work: 51.7 percent in the forest and in the jungle by day (chase, 2937 by 1700), 50.4 percent in the forest cockpit. At night and in rain it is 53 to 59 percent.
- The goal of one half is met by day within two points. It is not met at night and in rain.
- The count rests on weights I had to assume. No real graphics card was at hand. If the reference Mac follows the count, forest goes from 2.9 to about 1.5 ms and jungle from 2.4 to about 1.25 ms. If reads weigh twice as much as assumed, it is about 1.75 and 1.45 ms.
- The picture stays the same. In 41 compared pictures the worst has 0.009 percent of its pixels off by more than one step of 255. The limit was 0.5 percent.
- No new program is made while driving. No new full size target.
- **Please time patch 07 first.** It is the one saving that trades sums for reads and could lose on a card with slow reads.

## What was wrong

Much of the pass was spent on work whose result was thrown away or already known. The three largest cases:

- The blur worked out the real place of every tap with a matrix, only to ask whether it is near enough and low enough.
- Clouds in the air took 330 units a pixel (10 percent) in the forest and jungle pictures and changed no pixel there.
- Grading, film curve and screen levels went through seven colour steps and three powers per pixel, though they depend only on the colour and the time of day.

There is no edge smoothing and no sharpening in this pass. Edges are smoothed by the two samples of the scene target.

## Count per part

Counted by running the compiled text for 627 pixels spread over each picture and tallying every step it really takes, loops and branches included. The text goes through a general optimiser first, as a driver would do.

Assumed weights: read 16, sum or product 1, division 6, root 8, exponent or logarithm 5, sine 14, branch 2. A power counts as two of the fives. Numbers are per pixel, before to after.

The game lowers its own scale on a machine without a graphics card. The pictures came out at 1011 by 569. For this count they were enlarged to 2937 by 1700 so that the blur takes as many taps as on the Mac.

| part | forest day chase | forest day cockpit | forest night chase | jungle day chase | jungle day cockpit | jungle rain chase | desert day chase |
| --- | --- | --- | --- | --- | --- | --- | --- |
| motion blur | 1300 to 893 | 414 to 273 | 1302 to 895 | 1334 to 915 | 413 to 271 | 1261 to 866 | 1071 to 734 |
| cloud shadows | 330 to 28 | 334 to 29 | 97 to 1 | 310 to 26 | 326 to 28 | 100 to 8 | 248 to 21 |
| haze: air | 320 to 184 | 314 to 178 | 303 to 177 | 310 to 173 | 310 to 174 | 298 to 193 | 280 to 152 |
| occlusion and shafts | 281 to 158 | 281 to 184 | 281 to 157 | 281 to 156 | 281 to 186 | 281 to 131 | 280 to 135 |
| grading | 213 to 64 | 213 to 64 | 172 to 63 | 213 to 68 | 213 to 65 | 172 to 66 | 213 to 78 |
| haze: sky colour behind it | 203 to 74 | 205 to 74 | 203 to 89 | 190 to 70 | 200 to 72 | 195 to 72 | 152 to 57 |
| noon grading | 188 to 32 | 188 to 29 | 5 to 3 | 188 to 46 | 188 to 35 | 188 to 41 | 188 to 36 |
| tone curve | 161 to 118 | 161 to 108 | 161 to 133 | 161 to 96 | 161 to 102 | 161 to 104 | 161 to 96 |
| depth to metres | 105 to 18 | 36 to 18 | 105 to 18 | 107 to 19 | 35 to 19 | 165 to 71 | 86 to 22 |
| screen encoding | 102 to 37 | 102 to 32 | 102 to 47 | 102 to 33 | 102 to 33 | 102 to 34 | 102 to 29 |
| display curve and contrast | 61 to 23 | 61 to 23 | 61 to 23 | 61 to 23 | 61 to 23 | 61 to 34 | 61 to 23 |
| grain | 50 to 36 | 50 to 36 | 50 to 36 | 50 to 36 | 50 to 36 | 52 to 38 | 48 to 34 |
| scene and depth read | 37 to 37 | 37 to 37 | 37 to 37 | 37 to 37 | 37 to 37 | 37 to 37 | 38 to 38 |
| vignette | 25 to 22 | 25 to 22 | 25 to 22 | 25 to 22 | 25 to 22 | 25 to 22 | 25 to 22 |
| glow | 22 to 22 | 22 to 22 | 22 to 22 | 22 to 22 | 22 to 22 | 22 to 22 | 22 to 22 |
| closure mist | 13 to 0 | 13 to 0 | 13 to 0 | 12 to 0 | 12 to 0 | 12 to 0 | 10 to 0 |
| sun flare | 9 to 9 | 9 to 9 | 9 to 9 | 9 to 9 | 9 to 9 | 9 to 9 | 9 to 9 |
| body blur | 7 to 7 | 147 to 147 | 7 to 7 | 7 to 7 | 147 to 147 | 7 to 7 | 6 to 6 |
| exposure | 7 to 7 | 7 to 7 | 7 to 7 | 7 to 7 | 7 to 7 | 7 to 7 | 7 to 7 |
| rain on the lens | 6 to 6 | 6 to 6 | 6 to 6 | 6 to 6 | 6 to 6 | 319 to 97 | 6 to 6 |
| wet and water reflections | 6 to 6 | 6 to 6 | 6 to 6 | 6 to 6 | 6 to 6 | 532 to 415 | 6 to 6 |
| valley mist | 4 to 0 | 4 to 0 | 71 to 1 | 4 to 0 | 4 to 0 | 73 to 5 | 4 to 0 |
| wheel blur | 3 to 3 | 47 to 47 | 3 to 3 | 3 to 3 | 47 to 47 | 5 to 5 | 5 to 5 |
| all | 3453 to 1786 | 2681 to 1351 | 3049 to 1762 | 3445 to 1780 | 2661 to 1347 | 4083 to 2284 | 3027 to 1540 |

**forest day chase**

| part | reads | reads placed by a result | sums | divisions | roots | powers | sines | branches | weighted |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| motion blur | 23.5 to 23.4 | 23.5 to 23.4 | 684.7 to 336.7 | 14.1 to 6.6 | 2.8 to 2.8 | 0 | 0 | 66.4 to 60.3 | 1300 to 893 |
| cloud shadows | 0.0 to 1.0 | 0.0 to 1.0 | 166.6 to 12.7 | 0 | 0 | 0 | 11.7 to 0.0 | 0 | 330 to 28 |
| haze: air | 0 | 0 | 190.8 to 110.3 | 7.8 to 1.9 | 2.9 to 2.9 | 9.8 to 3.8 | 0 | 4.9 to 9.8 | 320 to 184 |
| occlusion and shafts | 4.0 to 4.0 | 0 | 168.9 to 77.5 | 3.0 to 0.5 | 0 | 2.0 to 0.9 | 0 | 10.0 to 4.5 | 281 to 158 |
| grading | 2.0 to 2.0 | 2.0 to 2.0 | 159.0 to 28.3 | 3.0 to 0.0 | 0 | 0 | 0 | 2.0 to 2.0 | 213 to 64 |
| haze: sky colour behind it | 0 | 0 | 160.8 to 59.2 | 0 | 1.9 to 0.7 | 4.9 to 0.0 | 0 | 1.0 to 4.9 | 203 to 74 |
| noon grading | 0 | 0 | 164.0 to 23.6 | 2.0 to 0.1 | 1.0 to 0.0 | 0 | 0 | 2.0 to 4.0 | 188 to 32 |
| tone curve | 0.0 to 3.0 | 0.0 to 3.0 | 116.0 to 37.0 | 0 | 0 | 9.0 to 6.2 | 0 | 0.0 to 1.0 | 161 to 118 |
| depth to metres | 0 | 0 | 43.2 to 12.2 | 10.3 to 1.0 | 0 | 0 | 0 | 0 | 105 to 18 |
| screen encoding | 0 | 0 | 42.0 to 34.6 | 0 | 0 | 12.0 to 0.0 | 0 | 0.0 to 1.0 | 102 to 37 |
| display curve and contrast | 0 | 0 | 31.0 to 21.0 | 0 | 0 | 6.0 to 0.0 | 0 | 0.0 to 1.0 | 61 to 23 |
| grain | 0 | 0 | 49.8 to 33.8 | 0 | 0 | 0 | 0 | 0.0 to 1.0 | 50 to 36 |
| scene and depth read | 2.0 to 2.0 | 0 | 3.1 to 3.1 | 0 | 0 | 0 | 0 | 1.0 to 1.0 | 37 to 37 |
| vignette | 0 | 0 | 17.0 to 14.9 | 0 | 1.0 to 0.7 | 0 | 0 | 0.0 to 1.0 | 25 to 22 |
| glow | 1.0 to 1.0 | 0 | 6.0 to 6.0 | 0 | 0 | 0 | 0 | 0 | 22 to 22 |
| closure mist | 0 | 0 | 8.8 to 0.0 | 0 | 0 | 0 | 0 | 1.9 to 0.0 | 13 to 0 |
| sun flare | 0 | 0 | 7.0 to 7.0 | 0 | 0 | 0 | 0 | 1.0 to 1.0 | 9 to 9 |
| body blur | 0.2 to 0.2 | 0.2 to 0.2 | 3.4 to 3.4 | 0.1 to 0.1 | 0 | 0 | 0 | 0.3 to 0.3 | 7 to 7 |
| exposure | 0 | 0 | 7.0 to 7.0 | 0 | 0 | 0 | 0 | 0 | 7 to 7 |
| rain on the lens | 0 | 0 | 2.0 to 2.0 | 0 | 0 | 0 | 0 | 2.0 to 2.0 | 6 to 6 |
| wet and water reflections | 0 | 0 | 4.0 to 4.0 | 0 | 0 | 0 | 0 | 1.0 to 1.0 | 6 to 6 |
| valley mist | 0 | 0 | 2.0 to 0.0 | 0 | 0 | 0 | 0 | 1.0 to 0.0 | 4 to 0 |
| wheel blur | 0 | 0 | 1.2 to 1.2 | 0 | 0.1 to 0.1 | 0 | 0 | 0.5 to 0.5 | 3 to 3 |
| all | 32.6 to 36.5 | 25.6 to 29.5 | 2038.4 to 835.5 | 40.3 to 10.2 | 9.9 to 7.3 | 43.7 to 11.0 | 11.7 to 0.0 | 95.0 to 96.3 | 3453 to 1786 |

**jungle rain chase**

| part | reads | reads placed by a result | sums | divisions | roots | powers | sines | branches | weighted |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| motion blur | 22.8 to 22.7 | 22.8 to 22.7 | 663.7 to 325.8 | 13.6 to 6.3 | 2.7 to 2.7 | 0 | 0 | 64.5 to 58.6 | 1261 to 866 |
| cloud shadows | 0 | 0 | 44.0 to 3.4 | 0 | 0 | 0 | 4.0 to 0.3 | 0 | 100 to 8 |
| haze: air | 0 | 0 | 177.3 to 115.4 | 6.7 to 1.8 | 2.9 to 3.0 | 9.6 to 4.6 | 0 | 4.8 to 9.6 | 298 to 193 |
| occlusion and shafts | 4.0 to 3.8 | 0 | 168.9 to 55.8 | 3.0 to 0.4 | 0 | 2.0 to 0.9 | 0 | 10.0 to 4.2 | 281 to 131 |
| grading | 1.0 to 2.0 | 1.0 to 2.0 | 134.0 to 30.0 | 3.0 to 0.0 | 0.0 to 0.1 | 0 | 0 | 2.0 to 2.0 | 172 to 66 |
| haze: sky colour behind it | 0 | 0 | 154.7 to 57.0 | 0 | 1.9 to 0.7 | 4.7 to 0.0 | 0 | 0.9 to 4.7 | 195 to 72 |
| noon grading | 0 | 0 | 164.0 to 31.3 | 2.0 to 0.3 | 1.0 to 0.0 | 0 | 0 | 2.0 to 4.0 | 188 to 41 |
| tone curve | 0.0 to 3.0 | 0.0 to 3.0 | 116.0 to 32.6 | 0 | 0 | 9.0 to 4.2 | 0 | 0.0 to 1.0 | 161 to 104 |
| depth to metres | 0 | 0 | 73.3 to 33.5 | 15.2 to 6.3 | 0 | 0 | 0 | 0 | 165 to 71 |
| screen encoding | 0 | 0 | 42.0 to 32.2 | 0 | 0 | 12.0 to 0.0 | 0 | 0.0 to 1.0 | 102 to 34 |
| display curve and contrast | 0 | 0 | 31.0 to 32.0 | 0 | 0 | 6.0 to 0.0 | 0 | 0.0 to 1.0 | 61 to 34 |
| grain | 0 | 0 | 51.6 to 35.6 | 0 | 0 | 0 | 0 | 0.0 to 1.0 | 52 to 38 |
| scene and depth read | 2.0 to 2.0 | 0 | 3.1 to 3.1 | 0 | 0 | 0 | 0 | 1.0 to 1.0 | 37 to 37 |
| vignette | 0 | 0 | 17.0 to 14.9 | 0 | 1.0 to 0.7 | 0 | 0 | 0.0 to 1.0 | 25 to 22 |
| glow | 1.0 to 1.0 | 0 | 6.0 to 6.0 | 0 | 0 | 0 | 0 | 0 | 22 to 22 |
| closure mist | 0 | 0 | 8.4 to 0.0 | 0 | 0 | 0 | 0 | 1.9 to 0.0 | 12 to 0 |
| sun flare | 0 | 0 | 7.0 to 7.0 | 0 | 0 | 0 | 0 | 1.0 to 1.0 | 9 to 9 |
| body blur | 0.2 to 0.2 | 0.2 to 0.2 | 3.3 to 3.3 | 0.1 to 0.1 | 0 | 0 | 0 | 0.3 to 0.3 | 7 to 7 |
| exposure | 0 | 0 | 7.0 to 7.0 | 0 | 0 | 0 | 0 | 0 | 7 to 7 |
| rain on the lens | 0 | 0 | 173.0 to 49.5 | 6.0 to 0.3 | 2.0 to 0.1 | 0 | 6.0 to 2.2 | 5.0 to 7.0 | 319 to 97 |
| wet and water reflections | 6.1 to 6.1 | 6.1 to 6.1 | 322.5 to 205.2 | 6.3 to 6.3 | 0.8 to 0.8 | 0 | 0 | 33.5 to 33.5 | 532 to 415 |
| valley mist | 0 | 0 | 47.6 to 3.4 | 1.0 to 0.1 | 0 | 3.0 to 0.2 | 0 | 2.0 to 0.2 | 73 to 5 |
| wheel blur | 0 | 0 | 2.0 to 2.0 | 0 | 0.1 to 0.1 | 0 | 0 | 0.5 to 0.5 | 5 to 5 |
| all | 37.1 to 40.8 | 30.1 to 34.0 | 2417.5 to 1086.1 | 56.9 to 22.0 | 12.4 to 8.2 | 46.3 to 9.9 | 10.0 to 2.6 | 129.4 to 131.6 | 4083 to 2284 |

### All pictures counted

The two columns with other weights show how much the result leans on the price of a read.

| picture | weighted count | after, share | reads a pixel | share if a read weighs 32 | share if it weighs 64 | blur alone |
| --- | --- | --- | --- | --- | --- | --- |
| forest day chase | 3453.2 to 1786.3 | 51.7% | 32.6 to 36.5 | 60% | 71% | 1300.2 to 893.3 |
| jungle day chase | 3444.7 to 1780.4 | 51.7% | 33.8 to 37.6 | 60% | 71% | 1334.4 to 914.7 |
| desert day chase | 3026.8 to 1540.3 | 50.9% | 28.9 to 32.6 | 59% | 70% | 1070.6 to 734.3 |
| forest night chase | 3048.8 to 1762.5 | 57.8% | 31.7 to 35.6 | 66% | 76% | 1302.1 to 894.9 |
| jungle rain chase | 4083.1 to 2284.1 | 55.9% | 37.1 to 40.8 | 63% | 72% | 1261.4 to 865.9 |
| jungle night chase | 3356.5 to 1765.3 | 52.6% | 32.6 to 37.4 | 61% | 72% | 1322.7 to 907.6 |
| forest day cockpit | 2681.4 to 1350.6 | 50.4% | 17.8 to 21.8 | 57% | 68% | 414.1 to 273.2 |
| jungle day cockpit | 2661.0 to 1346.6 | 50.6% | 17.9 to 21.9 | 58% | 68% | 412.9 to 270.8 |
| forest sunset chase | 3446.3 to 1816.7 | 52.7% | 31.8 to 36.7 | 61% | 72% | 1307.4 to 898.9 |
| jungle rain cockpit | 2861.3 to 1681.4 | 58.8% | 20.5 to 24.5 | 65% | 74% | 436.9 to 287.2 |
| forest night cockpit | 2176.3 to 1236.6 | 56.8% | 13.9 to 17.7 | 63% | 73% | 427.5 to 278.9 |

Reads go up by about four a pixel: one for the clouds, three for the film strip. The strip and the tables are small and read in order, so they should come from the cache.

## How many pixels each part changes

Share of pixels in percent that move by more than half a step of 255 when the part is left out of the old pass.

| part | forest day chase | jungle day chase | desert day chase | forest night chase | jungle rain chase | forest day cockpit |
| --- | --- | --- | --- | --- | --- | --- |
| road and scenery motion blur | 60.5 | 83.5 | 62.7 | 41.8 | 81.6 | 29.1 |
| wheel blur | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| haze and air | 18.4 | 16.2 | 5.4 | 1.0 | 10.3 | 12.8 |
| sky colour behind the haze | 16.0 | 6.2 | 4.4 | 0.5 | 2.9 | 10.9 |
| cloud shadows | 0.0 | 0.0 | 2.1 | 0.0 | 0.0 | 0.1 |
| far closing mist | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| valley mist | 0.0 | 0.0 | 0.0 | 0.1 | 7.9 | 0.0 |
| occlusion | 30.6 | 39.9 | 21.1 | 20.1 | 36.6 | 69.5 |
| light shafts | 28.8 | 80.9 | 67.0 | 28.8 | 0.0 | 25.0 |
| wet and water reflections | 0.0 | 0.0 | 0.0 | 0.0 | 7.5 | 0.0 |
| glow | 4.9 | 1.1 | 0.0 | 11.9 | 1.4 | 0.0 |
| sun flare | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| rain on the lens | 0.0 | 0.0 | 0.0 | 0.0 | 0.1 | 0.0 |
| exposure | 89.9 | 99.8 | 98.8 | 70.5 | 99.8 | 93.1 |
| tone curve | 99.9 | 100.0 | 100.0 | 99.3 | 99.9 | 97.2 |
| contrast | 99.4 | 90.3 | 99.0 | 95.0 | 93.2 | 95.8 |
| noon grading | 99.6 | 95.8 | 99.6 | 0.0 | 97.8 | 99.5 |
| grading table and white | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| day tone | 99.8 | 94.3 | 99.6 | 0.0 | 98.1 | 99.4 |
| golden tone | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| night tone | 0.0 | 0.0 | 0.0 | 100.0 | 0.0 | 0.0 |
| vignette | 52.4 | 59.7 | 61.2 | 45.2 | 56.0 | 54.2 |
| grain | 81.2 | 85.6 | 85.4 | 73.3 | 84.6 | 83.1 |

Worth knowing: clouds in the air change nothing in the forest and jungle pictures and 2 percent in the desert. Haze changes 1 percent of the forest at night but costs the same as by day. The parts at 0.0 were off or out of view in these pictures.

## Every saving alone

Each patch in `drop/` puts the old way back for one part and leaves the rest. Apply it with `git apply report/drop/NAME.patch` on the final code. The count is the pass with that patch, then without it, at 2937 by 1700. Each patch was drawn in three pictures and stays inside the limits. Patches 01 and 10 touch one shared line, so apply only one of these two at a time.

| patch | part | what changed | forest day | jungle day | jungle rain | tests that name the new text |
| --- | --- | --- | --- | --- | --- | --- |
| drop/01-motion-blur.patch | Motion blur | Depth and height of a tap were worked out with a full matrix each time. Both are now one straight line in depth and step number. Place and height are stepped, not worked out again. A hidden tap no longer reads its colour. | 2259 to 1786 (-473) | 2269 to 1780 (-488) | 2744 to 2284 (-460) | tests: four in shutter.test.ts and post-lean.test.ts |
| drop/02-clouds.patch | Clouds in the air | Three layers of noise per pixel are now one read of a 640 by 640 map around the car. | 2102 to 1786 (-316) | 2075 to 1780 (-294) | 2284 to 2284 (+0) | none |
| drop/03-sky-behind-haze.patch | Sky colour behind the haze | The sky was worked out in full with clouds and stars turned off. Now only the plain sky is worked out, with products in place of powers. Close to the sun or moon the full sky is still used. | 1943 to 1786 (-156) | 1927 to 1780 (-146) | 2435 to 2284 (-150) | one line in last-pass.test.ts |
| drop/04-haze-air.patch | Haze and air | One light lobe in place of two, one exponent fewer, valley haze, thin air, mist and closing mist only where they are on. | 1862 to 1786 (-76) | 1852 to 1780 (-71) | 2497 to 2284 (-213) | one line in last-pass.test.ts |
| drop/05-occlusion.patch | Occlusion and light shafts | The four reads are joined as one sum. Where all four say open (about half of the forest and jungle pixels) the weights and the power are skipped. | 1900 to 1786 (-114) | 1897 to 1780 (-116) | 2425 to 2284 (-140) | one line in last-pass.test.ts |
| drop/06-tone-table.patch | Colour grading | White, day, golden and night tone plus the grading table are one table of 63 steps a side, made again only when a tone moves. | 1936 to 1786 (-150) | 1927 to 1780 (-147) | 2390 to 2284 (-106) | one line in last-pass.test.ts |
| drop/07-film-strip.patch | Film curve and display curve | Read from a strip of 1024 cells. This adds three reads. | 1859 to 1786 (-73) | 1875 to 1780 (-95) | 2372 to 2284 (-87) | none |
| drop/08-screen-curve.patch | Screen levels | A power up and a power down again are now one curve of third degree. | 1852 to 1786 (-66) | 1849 to 1780 (-69) | 2352 to 2284 (-68) | none |
| drop/09-noon.patch | Noon grading | The leaf part runs only on green pixels, the sky part only on sky. | 1937 to 1786 (-151) | 1914 to 1780 (-133) | 2423 to 2284 (-139) | one line in last-pass.test.ts |
| drop/10-view-place.patch | Place of the pixel | Worked out once and shared by blur, haze and occlusion. | 1819 to 1786 (-32) | 1812 to 1780 (-32) | 2316 to 2284 (-31) | none |
| drop/11-small-parts.patch | Contrast, vignette, grain, saturation | Fewer sums, and stepped over where they do nothing. | 1814 to 1786 (-28) | 1808 to 1780 (-28) | 2301 to 2284 (-17) | one line in last-pass.test.ts |
| drop/12-wet-reflections.patch | Wet and water reflections | The march steps along a line on the screen, no matrix per step. | 1786 to 1786 (+0) | 1780 to 1780 (+0) | 2399 to 2284 (-115) | none |
| drop/13-lens-rain.patch | Rain on the lens | A cell without a drop is left after its first random number. | 1786 to 1786 (+0) | 1780 to 1780 (+0) | 2506 to 2284 (-222) | none |
| drop/14-sun-flare.patch | Sun flare | No root outside a ghost. The flare was not in the counted pictures, so the count shows nothing. | 1786 to 1786 (+0) | 1780 to 1780 (+0) | 2284 to 2284 (+0) | none |

The savings do not add up exactly, because some share work.

If a patch is kept, the test lines named beside it have to follow.

## Cost of what is new

- Tone table: 4032 by 63 pixels, 2.0 MB. Making it costs less than 1 percent of one pass. It is made once for a fixed time of day, and at most twice a second while the day cycle changes the light.
- Cloud map: 640 by 640 pixels, 0.8 MB (3.3 MB where a card cannot draw to one channel). Making it costs about 2 percent of one pass. It is made about 2.2 times a kilometre, once in 16 seconds at 100 km/h.
- Film strip: 1024 cells, 4 KB, made once.
- Work on the processor: about 1 microsecond a frame for the whole chain of passes, the same as before within the noise of the timer.
- Two more programs, both drawn once in the warm-up before the first drive. They are made at Ultra too, since the high chain exists there as well.

## How it was tested

**Pictures.** The real inputs of the pass were taken from the running game: colour, depth, glow, occlusion, exposure and all settings of the frame. The old and the new pass then drew from the same inputs, on a software renderer. All seven landscapes by day, forest, jungle and desert at sunset, night and rain, each chase and cockpit, and ten frames in a row at 100 km/h.

| picture | pixels one step off | pixels more than one step off | largest step |
| --- | --- | --- | --- |
| alpine day chase | 26.9% | 0.0010% | 5 |
| alpine day cockpit | 26.8% | 0.0005% | 2 |
| canyon day chase | 30.7% | 0.0003% | 2 |
| canyon day cockpit | 28.5% | 0.0000% | 1 |
| desert day chase | 29.3% | 0.0050% | 2 |
| desert day cockpit | 30.2% | 0.0003% | 2 |
| desert night chase | 25.1% | 0.0000% | 1 |
| desert night cockpit | 26.8% | 0.0000% | 1 |
| desert rain chase | 25.1% | 0.0000% | 1 |
| desert rain cockpit | 24.8% | 0.0000% | 1 |
| desert sunset chase | 27.0% | 0.0000% | 1 |
| desert sunset cockpit | 26.6% | 0.0002% | 14 |
| fjord day chase | 30.7% | 0.0076% | 2 |
| fjord day cockpit | 27.5% | 0.0003% | 2 |
| forest day chase 0 | 21.9% | 0.0003% | 2 |
| forest day chase 1 | 21.8% | 0.0002% | 2 |
| forest day chase 2 | 21.9% | 0.0005% | 2 |
| forest day chase 3 | 22.0% | 0.0005% | 2 |
| forest day chase 4 | 22.2% | 0.0003% | 13 |
| forest day chase 5 | 22.3% | 0.0002% | 3 |
| forest day chase 6 | 22.2% | 0.0002% | 2 |
| forest day chase 7 | 22.2% | 0.0000% | 1 |
| forest day chase 8 | 22.2% | 0.0002% | 2 |
| forest day chase 9 | 22.1% | 0.0000% | 1 |
| forest day cockpit | 28.5% | 0.0009% | 2 |
| forest night chase | 30.6% | 0.0061% | 2 |
| forest night cockpit | 24.9% | 0.0000% | 1 |
| forest rain chase | 29.7% | 0.0000% | 1 |
| forest rain cockpit | 25.9% | 0.0000% | 1 |
| forest sunset chase | 27.5% | 0.0000% | 1 |
| forest sunset cockpit | 27.4% | 0.0000% | 1 |
| highlands day chase | 28.1% | 0.0030% | 28 |
| highlands day cockpit | 28.1% | 0.0000% | 1 |
| jungle day chase | 26.3% | 0.0090% | 11 |
| jungle day cockpit | 27.3% | 0.0016% | 2 |
| jungle night chase | 22.7% | 0.0000% | 1 |
| jungle night cockpit | 24.4% | 0.0000% | 1 |
| jungle rain chase | 28.6% | 0.0000% | 1 |
| jungle rain cockpit | 25.4% | 0.0000% | 1 |
| jungle sunset chase | 31.2% | 0.0002% | 2 |
| jungle sunset cockpit | 26.8% | 0.0002% | 2 |

- The first column is rounding: the mean change is about 0.15 of a step.
- The few pixels with a larger step are single ones at edges in the motion blur, where a tap falls exactly between near and far. With patch 01 the largest step was 2 in the three pictures drawn. A first version had up to 91 steps on such pixels. The second commit removed the cause for most of them.
- Six pictures enlarged to 2937 by 1700, with the long blur: worst 0.0093 percent, largest step 57 on single pixels.
- Heavy clouds by hand over five landscapes: worst 0.009 percent, largest step 11.
- Infinite, negative and very bright light gives the same result in both.

**Sky.** Without grain, the sky at sunset and at night differs by at most 0.38 of a step, and the slope from row to row turns round in 2 of about 1.15 million places. No bands to be seen in the stretched picture `skies.jpg`. By day the largest gap is 1.35 steps.

**Ultra.** The text of its air is letter for letter the same, held by a test. It shares the blur, the wet reflections and the flare, so those savings apply there unchanged. One held frame drawn with both texts: 0.014 percent of pixels (forest, day) and 0.020 percent (jungle, rain) differ, by one step, one single pixel by three.

**Low** does not use this pass and is unchanged. The game has no medium setting. The plain mode of this pass, with all effects off, differs by at most one step. That was drawn before the second commit, which does not touch it, since it has no blur.

**Programs.** The game was driven at high through cockpit, chase, rain, sunset, night and day. The number of programs stayed at 132 from start to end (130 before). The tone table was made once per change of light.

**Tests.** The full check passed with both code commits: 5124 tests, 0 failed, and 14 offline tests, 0 failed. New: eight tests in `last-pass.test.ts` for the film strip and the screen curve (within a quarter of a step), the place in the cloud map, when the tables are made again, no new program, the warm-up, parts at zero, and the air of Ultra. One new test in `shutter.test.ts` compares the short depth and height test with the full one at 4000 points. Four older tests named text that is gone. They now hold the new text and as much as before or more. The test for 14 passes now looks at the second frame and also checks that the first adds only the two tables.

## Not tested

- No timing on a real graphics card. All shares are counts, not times.
- The browser tests were not run, as asked for commits here.
- No full size picture straight from the game, only enlarged ones.
- The path for cards that cannot draw to a one channel half float target was not drawn.
- Loss and return of the graphics context: the tables are marked to be made again, but this was not tried in a browser.
- Snow, fog and storm were not compared.

## Choices made

- Haze at a quarter of the size: not done. What is left of haze and sky is about 260 units. Reading four small pixels back with their depths costs by estimate 150 to 200, plus the small pass itself, plus wrong edges at leaves.
- Splitting the pass: not done. Every full size step would write and read 20 to 40 MB a frame at this size.
- Fewer blur taps or a depth test only at every fourth tap: not done. Either breaks the one step limit at thin branches. The blur is now half of the whole pass, and most of that is its reads.
- A formula for the film curve in place of the strip: tried. It needs degree nine or ten to stay within a step.
- The tone table is made again when a tone moves by more than 0.002. That is far below one step.
- The cap of 1000 m on the height of a blur tap looks odd but shapes the smear at the edge of the sky, so it was kept.

## Files outside the list

- `src/game/last-pass.ts` and `src/game/last-pass.test.ts`: new, the tables and curves.
- `src/game/post-lean.test.ts`: two tests that name the text and the number of draws of this pass.

`shafts.ts` was not changed. No material of any landscape was changed, so their compiled text is the same.

## Worth a look on a real card

- Patch 07 first, then 02 and 05: they lean most on the price of a read or of a branch.
- Patch 01: it should save the most, and it also changes Ultra.
- A fault that was there before: in the forest at sunset a small bright object left of the road writes a colour beyond what the target can hold. It turns black in the middle of its glow, and the blur draws it out into a black streak. Old and new do the same with such a pixel. The source is a material in the scene and was not looked for.
- A forest frame at night: haze still costs 266 units with the sky behind it for 1 percent of the pixels.

## Contact sheets

Each row shows before, after and the difference times 64.

- `day-chase.jpg`, `day-cockpit.jpg`: all seven landscapes
- `sunset.jpg`, `night.jpg`, `rain.jpg`: forest, jungle, desert, chase and cockpit
- `ten-frames.jpg`: ten frames in a row at 100 km/h
- `skies.jpg`: skies at sunset and at night, contrast stretched, before and after
