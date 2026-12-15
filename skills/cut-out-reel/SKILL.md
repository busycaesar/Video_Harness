---
name: cut-out-reel
description: Cut a captioned vertical 9:16 reel out of a longer talking-head recording, lesson, or narrated screen demo. Shows the person the full script with timings, lets them pick what stays, reports the length before rendering, stacks the face cam over the screen, and re-transcribes the finished reel to check that it makes sense. Aims for under one minute at up to 1.25x. Use when asked for a reel, short, or TikTok/Instagram/YouTube Shorts cut from a video, or to revise a previous reel.
metadata:
  version: 3.1.0
license: MIT
---

# Cut out reel

Turn a longer video into a vertical reel that makes sense to someone who never saw the original. Use the same editing rules as `edit-raw-video`. Aim for **under 60 seconds**, unless the person accepts a longer one.

**The person decides what the reel says. You handle the cutting, framing, captions, and checks.** Work in this order:

1. Transcribe the video and map its layout and sections.
2. Show the full script with timings, plus your suggestion.
3. Apply their picks, report the length, and repeat until they approve.
4. Read the planned script in isolation and flag gaps.
5. Render.
6. Transcribe the finished reel, fix what is wrong, and check again.

Don't render before they approve the picks and the length. If they tell you to decide yourself, choose with the rules in "Make a suggestion", say what you left out, and go on. For a revision, start from the previous `reel.json` and `picks.json` and change only what was asked.

When they ask a question, such as "how long would that be?", answer it before doing anything else.

## Start with the recording

Use the attachment or named path. Keep the original and write to a fresh output directory. Defaults: 1080x1920, `smooth` style, burned captions, leveled audio, 1.25x speed. Honor an explicit speed (1.0 to 1.25), length, or topic.

Run `python3 scripts/check_setup.py` from the skill directory (use `py` on Windows). Reuse a word-timed transcript of this exact recording if there is one. Otherwise run:

```bash
python3 scripts/transcribe.py VIDEO --engine local --out WORK
```

If no local engine is installed and `uv` is, run it without installing anything system-wide:

```bash
uv run --no-project --python 3.12 --with faster-whisper python -I scripts/transcribe.py VIDEO --engine local --model small.en --out WORK
```

Use `--terms` for names, or `--from FILE` for an existing subtitle file. Use a hosted engine only when authorized.

## Map the layout: camera or screen

Make a labelled contact sheet and read it alongside the transcript:

```bash
python3 scripts/contact_sheet.py VIDEO --every 5 --out WORK/layout.jpg
```

Write down, in source time, every stretch where the screen is shared and every stretch where only the camera is shown. Narrow each switch to the frame with a second sheet (`--start`, `--end`, `--every 0.5`). These stretches become `"screen"` in the spec. If the screen share has a webcam overlay (picture-in-picture), measure its box on a full-resolution frame and record it as `"screen_cam"`.

- **Match the source.** If the full video shows the screen at a moment, the reel shows the screen at that moment. If the full video shows only the camera, the reel shows only the camera. Never invent a screen share. Never hide one.
- **Screen with a webcam overlay: stack them.** Set `screen_cam` to the overlay's box as `[x, y, w, h]` fractions of the frame. Measure it on a gridded full-resolution frame, to the pixel. Screen parts then show the face cam enlarged on top and the screen's point of focus below it.
- **Cut the screen's edges.** Set `screen_focus` to the region where the content and the cursor actually are in the screen spans you use. This is usually the centre column of a page. Measure it on gridded frames from each used span and leave out the browser edges and the webcam overlay. The pane enlarges that region, so text becomes readable. A taller focus leaves less room for the face cam, so keep the focus wide and short (about 0.45 x 0.55 of a 16:9 frame). Then check that the whole head stays in frame, and adjust `screen_cam_face_y` if it doesn't.
- **Screen without an overlay:** the whole frame is fitted to the width on a solid background.
- **Camera parts** are a steady crop that fills the top of the frame. Set `focus_x` to the speaker's horizontal centre, measured from frames across the camera stretches you use. Leave room for the face, headphones, and gestures.
- **Captions never cover the face.** In every layout they sit in their own band at the bottom, below the face and the screen. Check frames from each layout to confirm no caption touches the face, the face cam, or the screen.

## Show the full script

Find the sections and the goals or points inside them. In a tour or review these are the topics or items, one section each (monitors, keyboard, chair...). Speakers usually announce them, as in "moving forward with the content and speaking". Write `sections.json` with the source time where each one starts, then build the numbered table:

```bash
python3 scripts/script_table.py WORK/transcript.json --sections WORK/sections.json --speed 1.25 --out WORK/full-script.md
```

The automatic rows end at the transcript's sentence punctuation, which is often wrong. Read them, then write `rows.json` (format at the top of `scripts/script_table.py`) and build the table again with `--rows WORK/rows.json`:

- **Every row is one complete sentence or thought.** A row never ends mid-sentence. If a pause split a sentence ("which comes handy with my Fedora that I run on my personal" / "laptop."), move the words so the sentence ends in one row. Either split a long row into two complete rows, or merge the stray words into the row they finish.
- **Every row has a role,** shown in the fifth column: `Intro` when the line introduces its topic (names the item or the point, such as "And then coming towards my iPad, this is really an old iPad mini."), `Detail` when it adds more about it (where it came from, why, how it's used). Mark the video's opening `Intro (video)`, its sign-off `Outro`, and a restart that will be cut anyway `Restart (always cut)`. A row that starts with an intro and runs into detail becomes two rows when the sentence allows.
- **Show the text with fixes:** spell names right and mark likely mis-hearings with `[?guess]`.

The file starts with a numbered **topic list** with each topic's intro length and full length. Give it when they ask what the video covers. Then put the table in your reply, not only in a file: every row, every word, with its time, its length in the reel, and its role. Point out any row that an on-screen correction contradicts.

## Make a suggestion

Give a suggested set of rows with its length, so they have something to react to.

- **Cover the points that matter.** Don't silently drop most of them. Name everything you left out.
- **Say what and why.** A bare list of headlines doesn't make sense to a new viewer, and one fully explained point isn't a summary. For each point, keep the statement and its main reason. Examples, numbers, and side stories go first when time is short.
- **Introduce each section** with the speaker's own intro line.
- **Keep the source order.**
- **Finish each thought.** Don't start or stop in the middle of one.
- **Say it plainly when a minute is not enough.** At 1.25x, a minute holds about 70 seconds of speech. Give the real length and offer a longer short (YouTube Shorts allows up to 3 minutes), a series, or fewer points. Recommend one.

## Apply their picks

They answer with row numbers, and with the words to keep where they want only part of a row. Or they pick topics by number, such as "only the intros of topics 1, 3 and 7, plus the video's intro and outro". Follow the picks exactly. Their picks override every suggestion rule above. Rows they don't list are out. If a reply could mean "keep" or "cut", say how you read it.

Write `picks.json`. By row: `null` keeps the whole row, a phrase keeps only those words. By topic: `{"topics": [1, 3, 7], "intro_only": true}`, with `"rows"` to add or shorten rows and `"drop"` to remove some. Then measure:

```bash
python3 scripts/script_table.py WORK/transcript.json --sections WORK/sections.json --picks WORK/picks.json --ranges-out WORK/ranges.json
python3 scripts/cut_reel.py SPEC --transcript WORK/transcript.json --out REEL --plan
```

**Make every kept line sound finished.** Taking only the intro rows often leaves a dangling clause or connector: "this one is LG 29-inch ultrawide monitor, which I used as" or "because I have really cool headphones". With their approval, or when they ask you to make it sound proper, drop the clause with a phrase pick. Keep the line's main statement and cut the "which...", "because...", "but...", "from, uh," that would only make sense with the rows that were left out. Also drop fillers and doubled words at the joins. Say which words you dropped.

Reply with an updated table: the words kept per row, the length per section, and the planned total. The planned total includes the short beats between clips, so it is a few seconds more than the rows add up to. If it is too long, name the biggest parts and suggest specific words to cut. Repeat until they approve. If they accept more than a minute, set `max_seconds` just above the planned length.

## Read it in isolation

Before rendering, write out the planned reel as one passage and read it as someone who only hears this reel:

- Do they get the whole context, from the opening to the end?
- Does each part lead into the next?
- Is any sentence left hanging, such as "one of the benefits" with no benefit?
- Does every "this", "both of these", or "then" refer to something they heard or can see?
- Does it repeat a claim the video corrects?

Show them the passage and the gaps you found, each with the row or words that would fix it. Don't change their picks yourself.

If a word makes no sense in context, such as "contributions to sub", check it with `scripts/probe_words.py` and the likely names in `--terms`. Fix its caption with `replace`, and report any name you're still unsure of.

## Choose what the viewer hears

Apply the same rules as `edit-raw-video`:

- **Let them finish every word.** Never end a clip, or start an `exact_cut`, before the speaker's last word has finished sounding. Never start a clip after the first sound of its first word. Transcribers end words 50 to 200 ms early, most of all on long vowels and soft endings ("Toronto", "windows", "monitors", "warmer"), so a range end or cut start copied from the transcript can clip the word. The renderer extends clip ends to the quiet, but `ranges`, `exact_cut` and `keep` are taken as given. Before choosing such a time, look at the audio (`check_edges.py`'s loudness strip, `probe_words.py`) and put it where the sound has stopped. When you move a time, set that word's `end` (or `start`) in `transcript.json` to match, and keep the words sorted by start time, so the captions follow.
- **Spoken edit cues.** Remove "cut", "cut the clip for…" and other remarks to the editor, plus the material they target.
- **Whole takes.** Use the complete, fluent delivery, not a script-reading rehearsal. When the speaker repeats a point, use the clearest complete version, even if it comes from a different part of the recording.
- **Restarts and pronunciation.** Keep the corrected second delivery and splice at the shared grammatical boundary. Verify the spoken take by listening or with acoustic inspection.
- **Fillers.** Outside protected visual action, remove audible "uh", "um", "ah" and hesitation sounds. Check suspect gaps with short audio excerpts, because transcripts often drop them. Keep "mm-hmm" and habit words that carry meaning.
- **Pacing.** One sentence flows into the next. At 1.25x, check that names, numbers, and on-screen text are still followable. Lower the speed if the pace report goes over about 230 words per minute or a demo becomes hard to read.

## Plan and render

Write `reel.json` with an absolute `video` path and the ranges from `ranges.json`. The full schema is at the top of `scripts/cut_reel.py`. The reel-specific keys are:

- `ranges`: source-time `[start, end]` spans to build from, in story order. Words outside them are dropped.
- `screen`: source-time spans where the source shows the screen.
- `screen_cam`: the webcam overlay's box in screen parts. It turns on the stacked layout.
- `screen_focus`: the region of the screen to show in the stack.
- `screen_cam_face_y`: where the face sits inside the overlay.
- `speed`: 1.0 to 1.25 (default 1.25).
- `focus_x`: the camera crop centre.
- `focus_spans`: `[[start, end, focus_x], ...]`. Pieces that start inside a span use its crop centre instead. In a tour or demo, check a frame of every piece: when the item being talked about sits off-centre (a laptop on the side, a mic held out), add a span so it is in the crop.
- `layout`: `picture_h` (1640: camera crop or stack from the top), `caption_bottom` (0.955), `caption_size` (0.032 of the height), `caption_chars` (30 per line). The defaults keep the caption band to about the bottom 15% of the frame. If they say the captions take too much room, lower and shrink them further. Never let them cover the face or the item being shown.
- `max_seconds`: default 59.
- `caption_breaks`: source times where a new caption must start, such as right after a section intro.
- `caption_joins`: source times of a jump inside one sentence, where the caption shouldn't break or capitalize.

`cut`, `exact_cut`, `keep`, `replace`, `fillers`, `retakes`, and `stutters` work exactly as in `edit-raw-video`. Keep `keep` ranges inside `ranges`.

```bash
python3 scripts/cut_reel.py SPEC --transcript WORK/transcript.json --out REEL
```

Before rendering, read `edit-plan.md`. Check the length, that each camera/screen switch matches the layout map, and each mid-sentence warning. Transcripts run sentences together, so a warning can be a false alarm; decide by reading the words.

## Check the finished reel

The plan shows what you meant to keep, not what the viewer hears. After **every** render, transcribe the reel itself:

```bash
python3 scripts/transcribe.py REEL/reel.mp4 --engine local --terms "NAMES" --out REEL/final
```

Read it from start to end against the picks. Look for:

- **Sounds that don't belong:** a piece of a neighbouring word at a join, an "uh", or a false start such as "both both".
- **Clipped words:** a missing first or last sound, such as "project" for "projects" or "Toron-" for "Toronto". The transcriber often fills in a clipped word, so don't rely on it alone. Run the edge check after every render:

```bash
python3 scripts/check_edges.py VIDEO REEL/manifest.json --transcript WORK/transcript.json
```

It lists each clip edge where the source audio is still sounding just outside the clip, and where that sound stops. If it's a picked word, move the edge to where the sound stops. If it's a filler, breath, or word cut on purpose, leave it.
- **Anything that stopped making sense.**

Find the exact position in the source, fix it with `exact_cut`, then render and transcribe again until it matches the picks:

```bash
python3 scripts/probe_words.py VIDEO 74.5-78.5 238.5-242 --terms "NAMES"
```

The transcriber also mis-hears clear audio. Compare with the same stretch of the source before cutting anything.

Then look at frames from every layout and every join:

- The whole head is in frame, and no caption touches the face, the screen, or the item being talked about. That item is in the crop.
- The screen text in use is readable, with no browser edges and no webcam box or black box.
- Names are spelled right in the burned captions and in `captions.srt`, which break lines differently. Captions read in the spoken order, with no capital letter or doubled word where two clips join mid-sentence (use `caption_joins`, `replace`, and a lower-case word in the transcript).
- `cuts.jpg` shows no flashes, and `manifest.json` has no unexplained warnings.
- The MP4 decodes, is under `max_seconds`, and its audio and video lengths match within a frame.

## Deliver

Save the reel, `captions.srt`, `reel.json`, `picks.json`, and the final transcript together. Report the length, the final transcript, any gap that remains, and anything you couldn't verify. You can't listen to the reel, so ask them to play it once.

The reel can't be sharper than its source. If they ask about quality, check the resolution of the original recordings and say when that is the limit.

Only when asked:

- **Title:** put the hashtags in the title and keep the whole thing within YouTube's 100 characters. Count them with a tool. Name only topics that are in the reel.
- **Vertical cover:** use the `create-thumbnail` skill's 1080x1920 layout, and reuse the portrait from the approved landscape thumbnail.
- **Publishing:** confirm the account, post, and visibility first.

See [editing rules](references/editing-rules.md) for pause, filler, audio, framing, and caption behaviour.
