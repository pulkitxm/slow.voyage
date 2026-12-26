| branch | commit | tree | unit tests | offline tests | minutes | state |
| --- | --- | --- | --- | --- | --- | --- |
| 17 land/17-start-speed | e65965dd6653 | 37d010f76bf9aab3f9f455cef64614df6b008aff | 5085 passed, 0 failed | 14 passed, 0 failed | 15 | passed |
| 18 land/18-drive-spikes | 11b66a6dfe7d | 28f547a0e36c4a88d10841db42421a2a92863073 | 5104 passed, 0 failed | 14 passed, 0 failed | 18 | passed |
| 19 land/19-first-files | 51363fe1aff7 | 57b689eff94d9dcdecf3bb57263f0f04eb3a08c3 | 5114 passed, 0 failed | 14 passed, 0 failed | 17 | passed |
| 20 land/20-beams | eb8dcef2bd53 | 4ae0d13b688ca8fee3a5cd0d9a25c69c770583f7 | 5115 passed, 0 failed | 14 passed, 0 failed | 15 | passed |

A count stands in the table only when that run has ended.

17 and 18 landed on main while this work went on, as #457 and #458. Their trees on main are the two trees in the table. leftover-documents.patch can go on main now. 19 and 20 still wait, at the commits in the table.

## Failures

None. All four full checks passed at the first run. 17 ran alone, 18 and 19 side by side, 20 beside a run of the unit tests of land/18. No file had to be run again.

One warning for 19 and 20: the browser tests of land/19 fail in two cases, see part a. The full check does not run them, but the commit hook does. land/19 needs browser-tests-light-pictures.patch, or the hook will stop it.

## The case that hung for 600 seconds

Found, and it can be repeated at will. It is not a loop in the game. It is a fault of the tests, and most of it is older than land/18.

- src/game/terrain-light.test.ts puts a stand-in for the page (`document`) on the global object and never takes it away. The stand-in makes picture elements that never say that they are loaded.
- Every later test in the same process that loads a model with pictures then waits for ever, until its own limit of 60 s. "highlands smallBush" is such a case. Ten of them in a row make 600 s.
- src/game/shore.test.ts leaves the same thing behind after its last tests.
- src/game/life.test.ts, in the new test of land/18, puts back an empty `document` where there was none. That does not hang, but later files believe that a page is there.
- The normal check runs every file apart from the others, so it cannot meet this. Nothing speaks against landing.

Proof: `bun test src/game/terrain-light.test.ts src/game/roadside-solids.test.ts` on land/18 stops at "highlands smallBush" every time. With the patch all 94 pass.

leftover-documents.patch repairs the three test files. It changes no game code and no limit. It applies on land/18, 19 and 20. Lint passes with it. The full check was not run with it.

The self-driving car, the overtaking view, the people and animals and the stones were read. No loop there can run without end, and this test calls only the stones.

### Runs of land/18 in one process

`bun test --timeout 60000 src scripts`, limit 30 minutes each. No run finished inside the limit, with or without the repair: this machine needs longer than that for all tests in one process.

| Run | Result |
| --- | --- |
| 1 | hung in rock-shapes.test.ts after 2414 passed. Every case that loads a model waited 60 s. Stopped by hand after 19 minutes to look into the process |
| 2 | the same place, 2414 passed, 16 cases ran into their 60 s, stopped by the limit |
| 3 and 4, side by side | the same place, 2414 passed, 7 and 6 cases ran into their 60 s, stopped by the limit |
| 5 | the same place, 2414 passed, 17 cases ran into their 60 s, stopped by the limit |
| Files in reverse order | no hang, 2589 passed, 0 failed, stopped by the limit in the slow self-driving tests, one of which took 324 s. What comes after them was not reached |
| Usual order with leftover-documents.patch | no hang, 4013 passed, no case ran into its 60 s, well past rock-shapes.test.ts, stopped by the limit |

Two other things fail only when all files share one process:

- Ten cases about the finish of the cars. The same stand-in is the cause. They pass with the patch.
- "every shared light uniform of the renderer is known". Other test files add their own entries to the shared list. It still fails with the patch. It cannot happen in the normal check.

## a. Browser tests on land/19, software renderer

12 passed, 2 failed, 91 expectations. The tests took 188 s, the limit of the script is 360 s. No limit was changed. The machine did nothing else.

- "a failed terrain image shows a recoverable error": the fault message never came within 60 s.
- "a car model and a terrain image that answer 503 once are fetched again": the terrain picture was never asked for under the expected name.

Cause: the fault is in the tests, not in the game. At the lowest quality, on slow links and on the software renderer the game loads small copies of the pictures. They are still WebP, for example rock-normal-light-....webp. The tests looked for rock-normal....webp, which found both kinds. land/19 changed that to .avif, which finds only the large one. The second case chooses the lowest quality itself, so it should fail on every machine, with a graphics card too. That was not tried on one.

browser-tests-light-pictures.patch lets the four patterns find both kinds again, as before. It is not looser than on land/16. It applies on land/19 and 20.

The two cases were run alone three times on land/19: both failed each time. With the patch the whole browser run passes: 14 passed, 0 failed, 161 s.

## b. Bytes until the first drive

Files that arrived over the network before the game was ready, each counted once, compressed as the server sends them, first visit, summer, 20 Mbps, scripts/start-line.ts. One run each.

| Landscape | land/16 | land/19 | Saved |
| --- | --- | --- | --- |
| alpine | 4.08 MB | 2.86 MB | 30.0 % |
| canyon | 3.89 MB | 2.72 MB | 30.0 % |
| desert | 3.95 MB | 2.79 MB | 29.4 % |
| fjord | 4.16 MB | 2.89 MB | 30.6 % |
| forest | 3.88 MB | 2.73 MB | 29.7 % |
| highlands | 4.03 MB | 2.83 MB | 29.8 % |
| jungle | 3.95 MB | 2.79 MB | 29.5 % |

The title holds: 29.4 to 30.6 percent in every landscape. The files on disk give the same. The pictures and models of the first scene alone are 40 to 41 percent smaller.

In forest one file of 0.04 MB, a person, came just before ready on land/16 and just after it on land/19. It is left out of both. With it land/16 has 3.93 MB.

The table in docs/performance.md still holds within 2 percent, and its share saved is right. Its numbers are 0.02 to 0.07 MB low. first-files-table.patch puts in the measured numbers and adds the three landscapes that were missing. It applies on land/19 and 20.

## d. First drawn frame after the start on land/17

The page was stopped after exactly one drawn frame after Start, on the real clock, and looked at. first-frame.jpg shows land/16 left and land/17 right: fjord in rain, alpine in clear weather, highlands in rain.

| In the first frame of land/17 | Result |
| --- | --- |
| Shore of the fjord | there, its depth map is ready |
| Puddles | there |
| Map | there, with road, water and heights |
| Light on the hills | there in 12 of 12 starts on a quiet machine |

The car stands still in all of them. The two pictures of one landscape can be up to 3 m apart, because the car rolls behind the cover until Start. So they are for looking, not for counting pixels.

Worth knowing: the light on the hills is not promised. The page waits up to 0.7 s for its helper, then works on the light itself for up to 0.4 s, then opens without it. While other tests kept the machine very busy, the light was missing in the first frame in 2 of 4 starts of land/17 (alpine and fjord), and it was still missing 30 frames later. On land/16 it was missing in 3 of 3 under the same load. So land/17 is not worse here, but a very slow machine can still see the light come in late.

## e. Uploads while driving on land/19

scripts/upload-log.ts, two minutes at 200 km/h, self-driving, two landscapes at a time, --check=60. The script ended without an error.

| Landscape | Largest frame of all | Largest after 5 s | Frames over 1 MB, all | Frames over 1 MB after 5 s | Draws checked | Stale values | Programs made after 5 s |
| --- | --- | --- | --- | --- | --- | --- | --- |
| forest | 4.95 MB | 0.94 MB | 3 | 0 | 70477 | 0 | 0 |
| jungle | 5.05 MB | 0.91 MB | 2 | 0 | 69858 | 0 | 0 |
| desert | 4.77 MB | 0.86 MB | 2 | 0 | 50033 | 0 | 0 |
| fjord | 5.06 MB | 1.14 MB | 6 | 4 | 59842 | 0 | 0 |

The largest frame is always frame 9, in the first moments after the start.

The fjord breaks the rule of docs/performance.md that no frame of a drive sends more than 1 MB. It does so in 4 of 6900 frames after 5 s: 1.03, 1.14, 1.03 and 1.08 MB, at frames 3013, 3318, 3522 and 5530. No single part is at fault. Several come together in one frame: the shore map (0.26 MB), the water film (0.15 to 0.18 MB), and either new ground (about 0.4 MB) or tyre marks and particles, which are sent whole when the origin moves (0.21 MB). Nothing was changed.

This is not new. The same drive on land/16 has 3 such frames after 5 s, 1.15, 1.03 and 1.16 MB, at frames 3318, 3522 and 5530, and also 0 stale values.

## c. Stills, land/16 against land/19

Same seed (42), place (1000 m), time and frame, by day, clear weather, 1280 x 720, high quality, software renderer. Every number is on the scale 0 to 255, after minus before. The block is the largest change of green averaged over a square of 16 x 16 pixels.

| View | Mean difference | Change of brightness | Change of red / green / blue | Pixels changed by more than 40 | Largest block |
| --- | --- | --- | --- | --- | --- |
| alpine summer chase | 0.54 | -0.02 | -0.02 / -0.02 / 0.01 | 0.00 % | 7.6 |
| canyon summer chase | 1.26 | 0.05 | 0.05 / 0.05 / 0.04 | 0.00 % | 4.1 |
| desert summer chase | 1.25 | -0.08 | -0.07 / -0.08 / -0.08 | 0.01 % | 15.5 |
| fjord summer chase | 0.22 | -0.00 | 0.00 / -0.01 / -0.00 | 0.01 % | 2.4 |
| fjord winter chase | 0.77 | 0.00 | 0.02 / -0.00 / -0.02 | 0.01 % | 27.1 |
| forest summer chase | 1.41 | -0.01 | -0.01 / -0.01 / 0.05 | 0.00 % | 4.8 |
| highlands summer chase | 0.18 | -0.00 | 0.00 / -0.00 / -0.00 | 0.00 % | 7.3 |
| jungle summer chase | 0.35 | -0.02 | 0.01 / -0.03 / -0.01 | 0.01 % | 6.9 |
| alpine summer rock | 0.98 | -0.04 | -0.04 / -0.05 / 0.06 | 0.00 % | 6.2 |
| canyon summer rock | 1.61 | -0.17 | -0.12 / -0.18 / -0.16 | 0.00 % | 7.4 |
| desert summer rock | 1.43 | 0.05 | -0.04 / 0.07 / 0.07 | 0.00 % | 10.2 |
| fjord summer rock | 0.46 | 0.14 | 0.06 / 0.16 / 0.11 | 0.00 % | 4.3 |
| fjord winter rock | 0.83 | 0.38 | 0.33 / 0.40 / 0.35 | 0.02 % | 16.9 |
| forest summer rock | 1.58 | -0.01 | 0.05 / -0.06 / 0.21 | 0.00 % | 3.9 |
| highlands summer rock | 0.43 | 0.04 | 0.07 / 0.04 / 0.04 | 0.00 % | 12.8 |
| jungle summer rock | 0.87 | -0.24 | -0.22 / -0.26 / -0.12 | 0.03 % | 29.3 |
| fjord winter drift | 0.34 | 0.17 | 0.17 / 0.18 / 0.16 | 0.00 % | 4.5 |
| fjord winter road | 0.76 | 0.11 | 0.11 / 0.11 / 0.11 | 0.00 % | 1.6 |
| forest summer bark | 1.08 | 0.04 | 0.07 / 0.03 / 0.09 | 0.01 % | 8.1 |
| forest summer leaf | 1.51 | 0.05 | 0.11 / 0.03 / 0.13 | 0.01 % | 7.3 |
| highlands summer grass | 0.24 | -0.01 | -0.01 / -0.02 / -0.01 | 0.00 % | 4.1 |
| jungle summer bark | 0.81 | 0.10 | 0.13 / 0.09 / 0.11 | 0.12 % | 48.0 |
| jungle summer grass | 0.21 | 0.00 | 0.01 / -0.00 / 0.01 | 0.00 % | 2.8 |
| jungle summer leaf | 0.26 | 0.04 | 0.05 / 0.04 / 0.02 | 0.01 % | 6.5 |

Sheets, each row before, after and the difference ten times stronger: stills-chase.jpg, stills-rocks.jpg, stills-trees-ground.jpg.

Looked at one by one:

- No colour shift. The brightness of a view moves by 0.4 at most, a colour by 0.4 at most.
- No visible blocks, no halo around leaves, no stone or leaf missing. The rocks differ in grain.
- The dark trunk in the forest leaf view has soft streaks that differ by up to 8. They cannot be seen by eye.
- The bright spots behind the car are puffs of exhaust and dust. They are thrown at random.
- A mean difference of about 1.2 is the film grain alone: two runs of the same build can differ by that much.

All pictures were also compared at the source: 141 re-encoded pictures, visible pixels only. The mean colour of each moves by less than 0.8, in the middle 0.05. The outline changes in 0.12 percent of the pixels at most.

### One difference that is more than grain

On the near pachira tree in the jungle some whole leaves get lighter or darker, by up to 48 in one square of the bark view and up to 29 in the rock view. The shape and place of the leaves stay the same. The brightness of the whole view changes by 0.24 at most, and 0.12 percent of the pixels at most change by more than 40. It is hard to see without the two pictures side by side.

It is real and comes with land/19: land/16, 17 and 18 give the same jungle pictures to the last pixel, and land/19 gives its own picture again each time.

| land/18 with one part of land/19 | Largest block, bark view | Largest block, rock view |
| --- | --- | --- |
| only the new picture of pachira.glb | 2.5 | 1.7 |
| only the rounded points of pachira.glb | 48.9 | 28.7 |

So the cause is the rounding of the points in tools/assets/pack.ts, not the pictures. The points move by about 0.2 mm on a tree of 2 m. The angles of the leaves change by 0.25 degrees at most, too little to explain it. The likely reason is that the thin leaves throw a shadow on themselves, and that this shadow sits on the edge between on and off. The fine pattern on these leaves is there on land/16 too. This reason was not proven.

It does not speak against landing. If the leaves should stay exactly as they were, leave the points of pachira.glb unrounded. Other plants with rounded points can do the same. They were not looked at one by one.

## What was wrong, what changed, cost

- Wrong: tests that leave a stand-in page behind (old, and land/18), two browser tests that look for the wrong picture name (land/19), a table in docs/performance.md that is slightly low (land/19).
- Changed: nothing on the land branches. The repairs are the three patch files beside this report. They touch tests and one document, no game code, so they cost nothing in the game.
- Before landing land/19, put in browser-tests-light-pictures.patch. The other two can wait.

## Not tested

- The full check with any of the three patches. leftover-documents.patch was run on its test files and in one long run, browser-tests-light-pictures.patch with the whole browser run, first-files-table.patch changes only a document.
- The browser tests on land/17, 18 and 20.
- Whether all tests in one process ever finish. 30 minutes were not enough here.
- The branches land/21-blur, land/22-hold and land/23-corner. They came while this work went on and are not part of it.
- A real graphics card, and real frame rates. All pictures are from the software renderer.
- Bark and leaves close up in alpine, fjord, highlands, canyon and desert. There was no tree near the road at the chosen place, or the view hit a building. The chase views show the trees there from afar.

## Choices made

- The checks used Bun 1.4.5, which is installed here. package.json names 1.4.2.
- The bytes were counted with a new process for each build and landscape. With two builds in one process the script stopped at the second. The reason was not looked for.
- The stills wait 90 frames after the start. With 8 frames trees were still fading in, and the views differed by up to 1 in brightness for that reason alone.
- For the stills, part d and part e the game was built with VITE_EXPOSE_VOYAGE=yes, which the scripts need.
- No safety branch was needed.

Files changed outside report/: none.

## Worth a look on a real graphics card

- The leaves of the pachira trees beside the jungle road, land/18 against land/19, standing still and driving slowly: do the light and dark patches flicker more than before?
- The light on the hills right after the start on a slow machine.
- The browser tests of land/19 with the patch.
