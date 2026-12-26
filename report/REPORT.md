# Full checks of the last two landing steps

| Step | Commit | Tree | Unit tests | Offline tests | Minutes | State |
| --- | --- | --- | --- | --- | --- | --- |
| 11 land/11-post-lean | d332606fd574 | 45bfd52979496bf6f0c720bcdcdca98c70a96faf | 5010 passed, 0 failed | 14 passed, 0 failed | 15 | ready to land |
| 12 land/12-upload-spikes | e733bc06f5f6 | 671bb68eda6eb1fb6bbd14756f2cb502146e1b6c | 5038 passed, 0 failed | 14 passed, 0 failed | 15 | checks passed, but the 1 MB limit does not hold, see part a |

## What failed and why

Nothing. Both full checks passed on the first run.
Step 10 is on main now as 216a02b54715. Its tree is the same as the one these two steps stand on.

## a. Uploads at 200 km/h

scripts/upload-log.ts with --check=60, 120 s at 200 km/h, by day, seed 42, two lanes. All numbers count from 5 s on, 6900 frames for each landscape.

| Landscape | Largest frame | Frames over 1 MB | Largest with the three patches | Over 1 MB with the three patches | Stale values | Programs made |
| --- | --- | --- | --- | --- | --- | --- |
| alpine | 1.44 MB | 189 | 0.71 MB | 0 | 0 | 0 |
| canyon | 1.59 MB | 571 | 0.83 MB | 0 | 0 | 0 |
| desert | 1.50 MB | 1461 | 0.81 MB | 0 | 0 | 0 |
| fjord | 1.15 MB | 6 | 0.89 MB | 0 | 0 | 0 |
| forest | 1.11 MB | 1 | 0.94 MB | 0 | 0 | 0 |
| highlands | 0.99 MB | 0 | 0.72 MB | 0 | 0 | 0 |
| jungle | 1.05 MB | 3 | 0.83 MB | 0 | 0 | 0 |

Stale values and programs are 0 with and without the patches. No frame met missing ground.

### Water breaks the limit

The title of step 12, no frame over 1 MB, is not true on this base in six of seven landscapes. The owner is the water of step 8, src/game/water.ts. That code is on main already, and step 12 does not touch it. Step 12 is still far better than step 10: in the first 30 s step 10 sent up to 3.6 MB at once.

- water.film: with no shoreline near, the outline queues a range of length 0. WebGL reads length 0 as "all that follows". So the whole buffer of 0.59 MB is sent for almost every new 3 m, and nothing of it is drawn. This made nearly all of the frames over 1 MB.
- water.shore: the depth map of 0.26 MB is sent whole for every 3 m, though only one or two rows are new.

### The patches

Three patches lie beside this report. Nothing of them is committed. Apply them on land/12-upload-spikes in this order:

1. water-film.patch: one line and one test. It sends nothing when there is no shoreline. It also applies alone, and on step 10.
2. water-shore.patch: sends only the new rows of the map. A step to the side still sends it whole, takes that off the budget of the queue, and waits one frame when the origin moves. Two tests. It needs the first patch and step 12.
3. far-shadows.patch: for the far shadows below. It also applies alone. One test, which fails without the change.

Drives of 300 s, 17,700 frames each:

| Landscape | Largest frame | Over 1 MB | Largest with patches | Over 1 MB with patches | Highest shadow place | Highest place with patches |
| --- | --- | --- | --- | --- | --- | --- |
| forest | 1.63 MB | 51 | 1.24 MB | 4 | 49,138 | 19,458 |
| jungle | 1.65 MB | 38 | 1.20 MB | 3 | 49,147 | 31,783 |

So the patches do not make the limit hold in every frame of a long drive. In jungle one frame still sends 1.02 MB of far shadows, because tiles that come into the middle of a closed list push the others on. In forest the far shores (three lists of 0.15 MB at once) and far shadows meet in the same frame.
No stale values in these drives either.

Tested with all three: 609 passed and 0 failed in the 31 test files about water, shadows, terrain and uploads, and the drives above. Types and lint pass for the changed files. Stills of fjord and highlands by day with the two water patches match step 12 in every pixel. No stills were taken with the third patch. The full check and the browser tests were not run with the patches.

### A late program

In the 300 s drive in forest one program was made at frame 13,356, after 222 s, for a MeshStandardMaterial. It comes with and without the patches. Whether step 10 does the same was not tested. In 120 s no program was made late in any landscape.

### Far shadows

Room is 49,152 places. "Used" counts real shadows. "Highest place" is the end of the list, and all places up to it are drawn, empty ones too.

| Landscape | Most used | Highest place in 120 s |
| --- | --- | --- |
| alpine | 13,042 | 35,362 |
| canyon | 101 | 286 |
| desert | 70 | 323 |
| fjord | 2,098 | 6,470 |
| forest | 15,765 | 47,060 |
| highlands | 3,131 | 7,510 |
| jungle | 15,508, and 24,020 in 300 s | 49,142 |

The room is enough: at most half is used, and it never grew. In 120 s shadows send at most about 0.42 MB in a frame.
But the list does not close up while driving. New tiles go to the end until the room is full, and then gaps are filled. In jungle that happened after 104 s. From then on about 49,000 places are drawn for 15,000 shadows. On step 10 it was 15,508 at most, in 30 s. An empty place costs four corners and no pixels, so it should be cheap, but look at it on a real graphics card in jungle and forest.

A longer drive of 300 s in jungle and forest shows more. From about 7300 frames on, when the list fills the room, gaps must be closed by moving many shadows at once. Then far shadows alone send up to 1.07 MB in a frame in jungle and 0.78 MB in forest. Over 1 MB in all, water included: 38 of 17,700 frames in jungle, 51 in forest, largest 1.65 MB. Most used in jungle was 24,020. The room did not grow. This is in the code of step 12. far-shadows.patch closes the list at each origin step, inside the copy that is sent ahead anyway.

### Waterfalls

The drives passed waterfalls in alpine, fjord, forest and jungle. There is none near this road in canyon, desert and highlands. No single upload of 65 KB or more is named after a waterfall. Pieces from the queue carry no name of their own, and the largest of those was 0.40 MB. So waterfalls did not push any frame over 1 MB.

### Memory

| Landscape | Buffers at 10 s | Buffers at 120 s | Most | Script memory, lowest and highest from 10 s on |
| --- | --- | --- | --- | --- |
| alpine | 129 | 132 | 134 | 501 to 603 |
| canyon | 123 | 128 | 129 | 440 to 606 |
| desert | 103 | 107 | 108 | 415 to 534 |
| fjord | 120 | 127 | 127 | 466 to 628 |
| forest | 114 | 123 | 125 | 495 to 887 |
| highlands | 117 | 117 | 119 | 435 to 569 |
| jungle | 138 | 145 | 146 | 511 to 759 |

Buffers in MB, counted from what is made and thrown away. In 300 s they reached 153 MB in jungle and 129 MB in forest, up from 138 and 114 at 10 s. Script memory swings with the collector and ended near its highest there, 978 and 1166 MB. The script itself keeps a log that grows, so this is no proof of a leak, but it was not ruled out.
Against step 10 in the first 30 s, step 12 holds more buffers, because of the larger rooms and the second copies: alpine 131 against 97 MB, forest 117 against 93, jungle 140 against 103, fjord 124 against 107.
Textures change between about 140 and 185 pieces with the landscape and the cast. Their bytes were not measured.

## b. Browser tests

bun run test:browser on land/12-upload-spikes, software renderer, no limit changed: 14 passed, 0 failed, none ran out of time. The tests took 180 s of the 360 s limit. The slowest one took 49.8 s, the garage stop.
So there was no failure to compare with main.

## c. Stills before and after

land/10-leaf-overdraw against land/12-upload-spikes. scripts/frame-cpu.ts with --shots, software renderer, 960 by 540, high detail, seed 42, chase view, 4 s after the start, same clock and frame. Sheets: stills-day.jpg and stills-other.jpg. Each row shows before, after and the difference made ten times stronger.

| Scene | Mean difference of 255 | Mean change of brightness | Largest difference | Pixels that differ by more than 8 |
| --- | --- | --- | --- | --- |
| alpine, day | 0.307 | 0.016 | 21 | 0.10 % |
| canyon, day | 0.144 | 0.002 | 28 | 0.05 % |
| desert, day | 0.099 | 0.004 | 34 | 0.02 % |
| fjord, day | 0.195 | 0.007 | 62 | 0.06 % |
| forest, day | 0.286 | -0.092 | 112 | 0.03 % |
| highlands, day | 0.144 | 0.005 | 65 | 0.03 % |
| jungle, day | 0.341 | -0.034 | 90 | 0.16 % |
| forest, sunset | 0.146 | -0.005 | 70 | 0.03 % |
| jungle, rain | 0.134 | -0.001 | 22 | 0.01 % |
| alpine, fog | 0.175 | 0.001 | 12 | 0.00 % |
| desert, night | 0.027 | 0.002 | 8 | 0.00 % |

No scene looks different to the eye. Nothing is missing or moved. The differences are fine grain in blurred grass and on edges, and faint patches among the trees in forest and jungle by day, where the haze and light beams are. Values over 40 were counted in five scenes: at most 35 pixels of 518,400.
The stills compare both steps together, not each alone. The Ultra level was not compared.

## Choices made

- Both full checks ran side by side on four cores. Nothing else heavy ran beside them.
- No package file differs from main, so every copy got the same install from bun.lock.
- For the far shadow and memory counts a scratch copy of the upload script was used. It only reads extra numbers. It is not committed.
- Each still was taken 4 s after the start, because the software renderer needs minutes for one picture.
- The builds for a and c were made with VITE_EXPOSE_VOYAGE=yes and --minify false, as docs/performance.md says.
- Bun here is 1.4.5. The project names 1.4.2.
- Both the limit of 1 MB and the numbers for it are from bytes, not times. How long such a frame takes was not measured.
- The landing branches were not changed. Files outside the list: none.

## Not tested

- Real frame times. This machine has no graphics card.
- The Ultra level in stills, and stills later on the road or at an origin step.
- The full check and the browser tests with the patches.

## Worth a look on a real graphics card

- The cost of far shadows in jungle after two minutes of driving.
- The light beams in forest and jungle, and Ultra, because step 11 changes those passes.
