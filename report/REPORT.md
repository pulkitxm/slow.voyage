| branch | commit | tree | unit tests | offline tests | minutes | state |
| --- | --- | --- | --- | --- | --- | --- |
| 17 land/17-start-speed | e65965dd6653 | 37d010f76bf9aab3f9f455cef64614df6b008aff | 5085 passed, 0 failed | 14 passed, 0 failed | 15 | passed |
| 18 land/18-drive-spikes | 11b66a6dfe7d | 28f547a0e36c4a88d10841db42421a2a92863073 | 5104 passed, 0 failed | 14 passed, 0 failed | 18 | passed |
| 19 land/19-first-files | 51363fe1aff7 | 57b689eff94d9dcdecf3bb57263f0f04eb3a08c3 | 5114 passed, 0 failed | 14 passed, 0 failed | 17 | passed |
| 20 land/20-beams | eb8dcef2bd53 | 4ae0d13b688ca8fee3a5cd0d9a25c69c770583f7 | 5115 passed, 0 failed | 14 passed, 0 failed | 15 | passed |

A count stands in the table only when that run has ended.

## Failures

None. All four full checks passed at the first run. 17 and 20 ran alone, 18 and 19 side by side. No file had to be run again.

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

`bun test --timeout 60000 src scripts`, limit 30 minutes. More runs are going.

| Run | Result |
| --- | --- |
| 1 | hung in rock-shapes.test.ts after 2414 passed. Every case that loads a model waited 60 s. Stopped by hand after 19 minutes to look into the process |
| 2 | the same place, 2414 passed, 16 cases ran into their 60 s before the limit of 30 minutes |
| 3 and 4, side by side | the same place, 2414 passed, stopped by the limit of 30 minutes |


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

## a, c, d, e

Not ended.
