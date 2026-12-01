# Bike voice lab

`scripts/bike-voice-lab.ts` compares a motorcycle voice from the synth with a real recording. It estimates the recording's rpm from its firing rate, renders the synth at the same rpm and load, measures both with the same metrics and writes listening files and a picture under `.review/bike-lab/`.

## One-line commands

```sh
bun scripts/bike-voice-lab.ts --bike bullet350 --recording .review/recordings/bullet350/calcuttan-bullet-1986-start-idle.mp3 --from 8 --to 12
bun scripts/bike-voice-lab.ts --bike bullet350 --exhaust punjab --recording .review/recordings/bullet350/yt-mini-punjab-classic350.wav --from 5 --to 9
bun scripts/bike-voice-lab.ts --bike rx100 --recording .review/recordings/rx100/commons-rx100-accelerates.ogg --from 4 --to 10 --track --load 0.9
bun scripts/bike-voice-lab.ts --bike ninjazx10r --exhaust full-system --rpm 9000 --load 0.8 --to 3
bun scripts/bike-voice-lab.ts --bike bullet350 --recording <file> --from 8 --to 12 --set silencer.ring=0.08 --set 'pulse=[0.012,0.004]'
```

Add `--json` to print the whole report as one JSON line for scripts.

## Options

| option                          | meaning                                                                                                          |
| ------------------------------- | ---------------------------------------------------------------------------------------------------------------- |
| `--bike <id>`                   | bike id from `src/game/motorcycles.ts` (required)                                                                |
| `--exhaust <id>`                | exhaust id, default `stock`; it must be offered by that bike                                                     |
| `--recording <file>`            | any audio file ffmpeg can decode                                                                                 |
| `--from`, `--to`                | window in seconds; pick a steady stretch of 3 to 6 seconds                                                       |
| `--rpm <n>`                     | skip the estimate and use this rpm                                                                               |
| `--hint <n>`                    | search only within 30 percent of this rpm (use when the estimate locks onto a wrong multiple)                    |
| `--lowest`, `--highest`         | rpm search range, default 0.4 times idle up to 1.08 times redline                                                |
| `--load <0..1>`                 | engine load for the synth; default 0 at idle (the game's idle load) and 0.5 above                                |
| `--throttle <0..1>`             | throttle, default equal to load                                                                                  |
| `--speed <km/h>`                | road speed, which drives gear whine                                                                              |
| `--track`                       | follow the recording's rpm contour (for blips and pulls) instead of a fixed rpm                                  |
| `--highpass <Hz>`               | high-pass both signals before measuring, default 40, because phone and camera microphones lose the lowest octave |
| `--camera chase or bonnet`      | mix of exhaust and engine channels as heard from that camera, default chase                                      |
| `--part all, exhaust or bay`    | listen to only the exhaust or only the engine (mechanical and intake) channel                                    |
| `--set path=json`               | try a voice change without editing files, repeatable, for example `--set mechanics.tappets=0.3`                  |
| `--seed <n>`, `--steady`        | synth seed, and disable cycle to cycle variation                                                                 |
| `--label <name>`, `--out <dir>` | output folder naming                                                                                             |

## Outputs

Everything lands in `.review/bike-lab/<bike>-<exhaust>-<label>/`:

- `compare.png`: recording spectrogram on top, synth spectrogram below it, then three engine cycles of waveform (recording orange, synth blue, both peak normalised and aligned on the biggest pulse), then the long term spectrum of both on a log axis with the firing harmonics marked.
- `real.wav`, `synth.wav` and `ab.wav` (recording, a short gap, then the synth), all at the same RMS so you compare tone and not level.
- `report.json` with every number below.

## Metrics

| metric                 | what it tells you                                                                                                                |
| ---------------------- | -------------------------------------------------------------------------------------------------------------------------------- |
| firing rate            | rpm / 60 times cylinders / 2, the combustion rate                                                                                |
| harmonics 1 to 12      | level of each multiple of the firing rate in dB relative to the strongest one; harmonics below the high-pass are left out        |
| third-octave bands     | spectral envelope from 25 Hz to 16 kHz, in dB relative to total power                                                            |
| centroid               | brightness in Hz                                                                                                                 |
| modulation depth       | median peak to trough of the 2 ms envelope within one engine cycle; big singles at idle have deep gaps, fours almost none        |
| pulse decay            | median time for the envelope to fall 20 dB after each pulse peak; longer means more pipe and silencer ring                       |
| ringing share          | share of pulses that never fall 20 dB before the next one                                                                        |
| noise to tone          | power between the engine's harmonics against power on them, from 30 Hz to 6 kHz                                                  |
| crest, rms, A loudness | peak to RMS, raw level and an A weighted level; recording levels are arbitrary, so compare crest and spectra, not absolute level |

The `difference` line sums them into a `score` (lower is better): harmonic and band RMS errors in dB plus weighted centroid, depth, decay, noise and crest gaps. Use it to compare two attempts on the same window, not across windows.

## Rpm estimate

The estimator autocorrelates the amplitude envelope over the engine's possible cycle periods, takes the shortest strong period, then refines it by maximising the contrast between harmonic lines and the gaps half way between them. For singles and uneven twins the cycle is two crank turns; for even engines it uses the shortest repeat of the firing pattern. If it locks onto a double or half, pass `--hint` or `--rpm`.

## Tuning workflow

1. Pick a steady window in the recordings table below and run the lab once to get a baseline.
2. Look at `compare.png` first: pulse shape and ring in the waveform panel, then the band shape in the spectrum panel.
3. Try changes with `--set` until the waveform and bands line up and the score drops, then write the values into `src/game/bike-voices/<id>.ts`.
4. Check idle, a rev window and, where there is one, a riding window, so a fix for one does not break the others.
5. Check each exhaust the bike offers with `--exhaust`, against a recording where one exists.
6. Run `bun test src/game/bike-exhausts.test.ts src/game/engine-sound.test.ts --timeout 120000`.

## Where to edit

Each bike owns one file: `src/game/bike-voices/<id>.ts`. It exports `voice` with:

- `sound`: the full stock `EngineSound` for that bike, with no shared base, so changing it cannot affect any other bike.
- `exhausts`: the exhausts the bike can wear. A key that is present means the exhaust is offered; its value is a partial `EngineSound` applied on top of the generic design for that exhaust in `src/game/bike-exhausts.ts`. Leave it `{}` to use the generic design.

Do not change `src/game/bike-exhausts.ts`, `src/game/engine-sound.ts` or `src/game/motorcycles.ts` while tuning one bike; those are shared.

## Voice parameters added for motorcycles

All of these are optional. Car voices leave them out and render exactly as before.

| field                                     | effect                                                                                                                                                                                                                                                              |
| ----------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `blowdown`                                | share of each exhaust event in the sharp blowdown spike; the rest becomes the displacement push that follows it while the valve stays open. 1 means blowdown only                                                                                                   |
| `exhaustOpen`                             | crank degrees the exhaust valve stays open, the length of that push                                                                                                                                                                                                 |
| `crank`                                   | crank speed swing within a cycle at idle (0.2 means about plus or minus 20 percent), falling with the square of rpm. Strongest on singles, cancels on even multis. It gives the loping, uneven gait of big singles and V-twins while keeping the average rate exact |
| `silencer.boom`, `ring`, `level`, `glide` | main low resonance of the silencer volume in Hz, its decay time in seconds, its level, and how far it starts sharp and settles down after each pulse (hot gas cooling)                                                                                              |
| `silencer.chamber`, `echo`                | length resonance of a big chamber such as a dholki bottle, and the reflection at its ends                                                                                                                                                                           |
| `silencer.packing`                        | glasswool absorption corner in Hz for packed silencers, 0 for none                                                                                                                                                                                                  |
| `silencer.leak`                           | share of the raw, unsilenced pulse that gets straight through, for removed baffles and open cans                                                                                                                                                                    |
| `mechanics.tappets`, `tappetPitch`        | valve lash clicks at the four valve events of each cylinder, loudest at idle                                                                                                                                                                                        |
| `mechanics.chain`, `chainTeeth`           | primary chain whirr at tooth rate, slapped by each power pulse                                                                                                                                                                                                      |
| `mechanics.clutch`                        | clutch basket rattle at idle (1 is a loud dry clutch)                                                                                                                                                                                                               |
| `twoStroke.pipe`, `band`, `surge`         | expansion chamber resonance in Hz, the rev band (0 to 1) where the engine comes on the pipe, and the boost in dB there                                                                                                                                              |
| `twoStroke.ring`, `ding`                  | metallic ring of the chamber shell, and the chance of skipping a firing at low load, the ring-ding-ding                                                                                                                                                             |
| `pan`                                     | where the outlet sits, -1 left to 1 right; most single cylinder bikes run the pipe on the right                                                                                                                                                                     |

Existing fields still apply: `pulse` (relaxed and loaded pulse widths), `header` and `tail` pipe resonances with `reflection`, `body` peaks, `muffler` corner from closed to open, `rasp`, `flow` (turbulent noise riding on each pulse), `roughness` and `lope` (cycle to cycle variation), `intake`, `valvetrain`, `clatter`, `whine`, `rumble`, `pops` and `volume`.

## Exhausts

| id             | design                                                                                                                         |
| -------------- | ------------------------------------------------------------------------------------------------------------------------------ |
| `stock`        | factory silencer                                                                                                               |
| `indori`       | short Bullet bottle with a few baffles: louder, more open, sharper pulses, a higher and longer ringing boom, a little raw leak |
| `punjab`       | long dholki bottle: big chamber resonance (390 Hz comb), a lower and longer boom, more low body, louder                        |
| `short-punjab` | cut down dholki: shorter chamber (650 Hz), sharper pulses, more rasp, loudest of the bottles                                   |
| `red-rooster`  | glasswool performance silencer: packing at 2.6 kHz, open muffler, more low body, more pops                                     |
| `free-flow`    | baffle or dB killer removed: open muffler, 30 percent raw leak, more rasp and flow noise, many more pops                       |
| `slip-on`      | performance can on stock headers: more open, light packing, more pops                                                          |
| `full-system`  | race headers to tip: higher pipe resonances with more reflection, open can, raw leak, most pops                                |

Bullet style bottles (`indori`, `punjab`, `short-punjab`) are offered on the Royal Enfield long-stroke singles, `red-rooster` on every Royal Enfield, `slip-on` and `full-system` on four-stroke twins and multis, and `free-flow` on every bike.

## Recordings

Recordings are analysis material only. They live in `.review/recordings/<bike-id>/`, which git ignores; download them again with `curl` (Freesound previews and Wikimedia Commons) or `yt-dlp` (YouTube) from the URLs below. Windows are in seconds.

| bike folder    | file                                                             | source                                                                             | license                | steady idle                                | revving                        | riding                                                        |
| -------------- | ---------------------------------------------------------------- | ---------------------------------------------------------------------------------- | ---------------------- | ------------------------------------------ | ------------------------------ | ------------------------------------------------------------- |
| bullet350      | calcuttan-bullet-1986-start-idle.mp3                             | https://freesound.org/people/Calcuttan/sounds/158738/                              | CC BY 4.0              | 8 to 27 (about 800 rpm)                    | 0 to 2 start                   |                                                               |
| bullet350      | absent1010-bullet-1991-silencer.mp3                              | https://freesound.org/people/absent1010/sounds/195655/                             | CC BY 4.0              | 0 to 13 (about 840 rpm)                    | 14 to 26 (up to 2500 rpm)      |                                                               |
| bullet350      | ashimda-bullet-1970.mp3                                          | https://freesound.org/people/ashimda/sounds/159326/                                | CC0                    | 10 to 34 (about 530 rpm, use `--hint 530`) |                                |                                                               |
| bullet350      | rsn267-re350-classic-firing.mp3                                  | https://freesound.org/people/rsn267/sounds/274962/                                 | CC0                    |                                            | 1 to 18 blips                  |                                                               |
| bullet350      | lukeirl-enfields-warila-passby.mp3                               | https://freesound.org/people/LukeIRL/sounds/176089/                                | CC BY 4.0              |                                            |                                | group pass-by                                                 |
| bullet350      | yt-indori-3baffle.wav (Indori)                                   | https://www.youtube.com/watch?v=0Pn00xq2vRg                                        | YouTube, analysis only | 6 to 10 (about 520 rpm)                    | 4 to 6                         |                                                               |
| bullet350      | yt-indori-1986-riding.wav (Indori)                               | https://www.youtube.com/watch?v=LgbPLipjuGQ                                        | YouTube, analysis only |                                            |                                | 0 to 39                                                       |
| bullet350      | yt-mini-punjab-classic350.wav (short Punjab)                     | https://www.youtube.com/watch?v=I8nidobrV1M                                        | YouTube, analysis only | 5 to 9 (about 720 rpm)                     | 9 to 22                        |                                                               |
| bullet350      | yt-punjab-dholki-classic350.wav (Punjab)                         | https://www.youtube.com/watch?v=Ql_Zdose4dM                                        | YouTube, analysis only |                                            | 2 to 10                        |                                                               |
| bullet350      | yt-red-rooster-classic350.wav (Red Rooster)                      | https://www.youtube.com/watch?v=eWtBJpwZ5Io                                        | YouTube, analysis only | 0 to 2                                     | 2 to 15                        |                                                               |
| bullet350      | yt-free-flow-vs-stock.wav (free flow and stock)                  | https://www.youtube.com/watch?v=ubpJ9jGfNYw                                        | YouTube, analysis only | listen first, the clip alternates          |                                |                                                               |
| interceptor650 | singular-interceptor650-idle.mp3                                 | https://freesound.org/people/Singular_Estudio/sounds/544617/                       | CC0                    | 8 to 60                                    | 76 to 116                      |                                                               |
| interceptor650 | commons-kawasaki-er5.oga (parallel twin reference)               | https://commons.wikimedia.org/wiki/File:Kawasaki_ER-5.oga                          | CC BY-SA 3.0           |                                            | 6 to 9                         |                                                               |
| continental650 | sementesonora-continental-gt650.mp3                              | https://freesound.org/people/sementesonora/sounds/825379/                          | CC0                    | 0 to 4, 10 to 14                           | 6 to 9                         |                                                               |
| fatboy114      | garysanford-flstc-idle.mp3 (Twin Cam Heritage Softail)           | https://freesound.org/people/garysanford/sounds/178111/                            | CC BY 3.0              | 4 to 60 (about 1000 rpm)                   |                                |                                                               |
| fatboy114      | demodave-sportster-idle-revs.mp3                                 | https://freesound.org/people/demodave/sounds/502690/                               | CC0                    | between blips, use `--hint 950`            | blips near 16, 30, 42, 80, 130 |                                                               |
| fatboy114      | valeriocn-roadking-aftermarket.mp3 (aftermarket pipes)           | https://freesound.org/people/valeriocn/sounds/869327/                              | CC0                    | 8 to 16 (about 1080 rpm)                   | 18 to 34                       |                                                               |
| ninjazx10r     | sclolex-zx6r-start-idle.mp3 (inline-four)                        | https://freesound.org/people/Sclolex/sounds/211668/                                | CC0                    | 2 to 8                                     | 10 to 13                       |                                                               |
| ninjazx10r     | hurryjoe-zx6r-burnout.mp3 (inline-four, loaded)                  | https://freesound.org/people/Hurry_Joe33/sounds/428191/                            | CC0                    |                                            | 2 to 26                        |                                                               |
| ninjazx10r     | martian-hornet600-onboard.mp3 (inline-four onboard)              | https://freesound.org/people/martian/sounds/181161/                                | CC0                    |                                            |                                | most of the clip                                              |
| panigalev4     | rsn267-panigale-v4.mp3                                           | https://freesound.org/people/rsn267/sounds/584115/                                 | CC0                    | 2 to 8                                     | 10 to 21                       |                                                               |
| panigalev4     | rsn267-panigale-v4-2.mp3                                         | https://freesound.org/people/rsn267/sounds/584116/                                 | CC0                    |                                            | 0 to 20                        |                                                               |
| rx100          | commons-rx100-accelerates.ogg                                    | https://commons.wikimedia.org/wiki/File:Yamaha_RX-100_accelerates_to_top_speed.ogg | CC BY-SA 4.0           | 0 to 2                                     |                                | 2 to 24 through the gears, 24 to 30 top speed (use `--track`) |
| rx100          | silbad-mz-etz250.mp3 (two-stroke single)                         | https://freesound.org/people/Silbad/sounds/414263/                                 | CC BY 4.0              |                                            | 0 to 14                        |                                                               |
| rx100          | martian-crm250-onboard.mp3 (two-stroke single)                   | https://freesound.org/people/martian/sounds/148868/                                | CC0                    |                                            |                                | most of the clip                                              |
| duke390        | richwise-crf250-single.mp3 (four-stroke single, aftermarket can) | https://freesound.org/people/richwise/sounds/361407/                               | CC0                    | 32 to 56                                   |                                | 16 to 30                                                      |

The YouTube clips are phone recordings with heavy processing and little below 100 Hz, so trust their pulse shape, decay and band shape above 100 Hz more than their low end.
