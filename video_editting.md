# Trip Journal product demo handoff

Ivan’s agent should rebuild the Kyoto demo using the refreshed interface from commit `01f71c4` or later and the real voices of Edwin, Zarif and Ivan. Work on Ivan’s machine. This commit supplies original recordings, reference cuts and instructions. Nobody has extracted, transcribed, synchronized or verified the Zoom audio for this handoff yet.

**Deliver a clean, narrated MP4 for the 5–7 minute assignment.** Aim for 6:40 if speech stays natural. Also keep an 8:00 version matching the long reference and a separate silent read-along version for rehearsal. Keep the same sequence, three first-person voices and visible evidence of the agent’s work. Leave presenter directions, recording advice, countdowns and synthetic narration out of the audience cut.

## Source files

All paths below are relative to this repository. Work from copies in a scratch folder outside the checkout. Preserve the originals.

- [Zoom audio](docs/media/demo/audio1396305496.m4a) and [Zoom video](docs/media/demo/video1396305496.mp4) are the two supplied source files. They may contain the same mixed call. Inspect them before choosing takes. The video may also show the reference screen and word highlights.
- [Eight minute reference](docs/media/demo/Trip%20Journal%20-%208%20minutes.mp4) and [6 minute 40 second reference](docs/media/demo/Trip%20Journal%20-%206m40s.mp4) are silent old-UI guides. Both use the same 720 words. Determine which one the team actually read against from the recording.
- [Edwin](docs/media/demo/Edwin%20-%20Presentation.md), [Zarif](docs/media/demo/Zarif%20-%20Presentation.md) and [Ivan](docs/media/demo/Ivan%20-%20Presentation.md) have 240 words each. The bold timestamps are rounded eight-minute cues. Italic previews repeat the next speaker’s line. Exclude those previews, headings and timestamps from speech alignment.
- [Combined Word script](docs/media/demo/Trip%20Journal%20-%20Presentation.docx) and [short cut transcript](docs/media/demo/Transcript%20-%206m40s.md) cover the same material. Compare them with the actual speech. Keep natural paraphrases and use what was said for the final captions.
- [Kyoto sample](sample_data/trip_kyoto.json) contains the original records. No private database or live location data is needed.

## Recover and align the voices first

Run the following on Ivan’s copy from the repo root in a POSIX shell with FFmpeg and ffprobe installed. Replace the scratch path if needed. Keep the same shell for subsequent examples.

```bash
media="$PWD/docs/media/demo"
work="$(mktemp -d)"
for input in "$media/audio1396305496.m4a" "$media/video1396305496.mp4"; do
  ffprobe -v error -show_format -show_streams -of json "$input" > "$work/$(basename "$input").json"
done
ffmpeg -i "$media/audio1396305496.m4a" -map 0:a:0 -vn -ar 48000 -c:a pcm_s24le "$work/call.wav"
# Only if ffprobe found an audio stream in the MP4
ffmpeg -i "$media/video1396305496.mp4" -map 0:a:0 -vn -ar 48000 -c:a pcm_s24le "$work/camera.wav"
```

1. Check stream start times, duration, sample rate, channels and any extra tracks. Listen to both sources at the beginning, both handoffs and the end. Use the clearest complete track as the master. If they duplicate each other, never sum them. Use the second only to fill a verified gap or replace a bad take after matching the same words. A mixed track does not imply separate speaker stems.
2. Transcribe locally with word timestamps, for example with Whisper or faster-whisper using English and word timestamps enabled. Review against the waveform and the shared screen. Locate the clean intro, “I’m Zarif”, “I’m Ivan” and “Thanks for joining us in Kyoto.” Mark false starts, breaks, overlap and retakes. Verify identities by listening. Keep all three real voices. Never synthesize a missing line.
3. Match each paragraph below to the spoken words in sequence, ignoring case, punctuation and equivalent number spellings. Check names and Japanese terms by ear. Record a CSV with speaker, cue, source file, source in/out, exact spoken text, reference time, final in/out and take notes. Use the visible reference frame or highlight in the Zoom MP4 to resolve repeated takes. The table times are **reference targets**, never assumed Zoom offsets.
4. Trim setup chatter, duplicate takes, sign-off chatter and excessive silence. Preserve breaths. Cut at quiet boundaries and apply short 10–30 ms fades. If replacing audio from another file, match gain and check sync at both ends. For a selected take, use `ffmpeg -i "$work/call.wav" -ss START -t LENGTH -c:a pcm_s24le "$work/take-01.wav"` with actual seconds. Assemble ordered clips on one 48 kHz timeline, preserving natural pauses. A concat list with one `file 'take-01.wav'` line per clip works with `ffmpeg -f concat -safe 0 -i "$work/takes.txt" -c:a pcm_s24le "$work/voices.wav"` when formats match.
5. Anchor screen changes to the actual words after editing. Check drift at every cue, especially at speaker changes. Prefer trimming AI waits or extending a genuine screen hold to speeding up voices. For the short version, remove dead air first. If necessary, use gentle pitch-preserving tempo changes or omit complete optional sentences with their visuals. Keep all three speakers. A uniform 1.2× video conversion does not imply the voices need 1.2× speed. If the takes cannot support the timing or a claim, document the specific pickup needed.

## Recreate the app session

The original workflow used a real local server, Ollama, Playwright’s Python API, headless Chrome at 1280 × 800, a WebM capture, and FFmpeg. It captured the browser viewport only. The old session used a second Kyoto import with a unique trip ID and title, after an existing Kyoto trip. This is why the first note in the second import was number 28. Use an isolated database so that retakes never delete anyone’s trips.

```bash
uv sync --frozen
# If Ollama is stopped, run ollama serve in another terminal first.
ollama show qwen3:8b || ollama pull qwen3:8b
uv venv "$work/capture-env"
uv pip install --python "$work/capture-env/bin/python" playwright
"$work/capture-env/bin/python" -m playwright install chromium ffmpeg
TRIP_JOURNAL_DB="$work/demo.db" TRIP_JOURNAL_PORT=8017 TRIP_JOURNAL_PLACE_LOOKUP=false uv run --frozen trip-journal
```

Keep the server terminal open. In another terminal use the same scratch path. Confirm `http://127.0.0.1:8017/api/settings/model-status` reports reachable and installed. Use the real model. Before recording, import the original Kyoto file once. In a scratch JSON copy set only `trip.trip_id` to a new unique value and `trip.title` to “Kyoto in April”. Keep all stops, notes, timestamps and relationships. Start a new capture on Trips and import the copy on camera. Verify the illustrated cover, selected trip and actual record IDs. Start another disposable database for a fresh take.

Use Playwright `browser.new_context(viewport={"width":1280,"height":800}, record_video_dir=..., record_video_size={"width":1280,"height":800})`. Start a monotonic clock when the page opens. Log every action and completed state with its actual offset. Use role names and `get_by_test_id`, scroll the target into view, hover briefly, click once, and wait for a visible result. The original held focus for about 650 ms before and after clicks. Allow up to 600 seconds for AI jobs, detect failures and retry separately. Record real progress. Save the WebM by closing the context before the browser. Capture readable stills of the open citation and expanded tool table from this same run if needed.

## Shot list and timing map

The raw column refers to seconds in the original 374.04-second intermediate capture, which is not a Zoom file or a required input. The two presentation columns give the start of each script paragraph. Keep the event order and measure new capture boundaries. The next row ends the preceding shot.

| Speaker | Raw seconds | Long | Short | Screen action and evidence |
| --- | ---: | ---: | ---: | --- |
| Edwin | 0 | 0:00 | 0:00 | Open Trips with the first Kyoto card visible. Introduce the three creators. |
| Edwin | 18 | 0:20 | 0:17 | Show Import a trip and select the scratch JSON with `import-file`. |
| Edwin | 32 | 0:41 | 0:34 | Show the filename and click `import-submit`. Wait for `overview-title`. |
| Edwin | 41 | 0:53 | 0:44 | Show the cover, three days, 14 stops and 27 notes. Open the link in `overview-day-2026-04-07`. |
| Edwin | 59 | 1:12 | 1:00 | Show Kyoto Station and scroll to Nishiki Market. Hold on the original tamagoyaki note. |
| Edwin | 77 | 1:33 | 1:17 | Click `organizer-day` once. Show the local model processing Day 1. |
| Edwin | 94 | 1:54 | 1:35 | Keep the progress visible briefly. Wait for `organizer-show-results` and click Show results. |
| Edwin | 109 | 2:15 | 1:52 | Find the tamagoyaki note by text. Check food, Nishiki Market and 4/5. Accept only if correct and show Undo. |
| Zarif | 141 | 2:40 | 2:13 | Focus the baby octopus note, 2/5. Open its Edit link. |
| Zarif | 148 | 2:57 | 2:28 | Show category, stop, dish, rating and tip. Cancel to leave the suggestion pending. |
| Zarif | 163 | 3:16 | 2:43 | Return to the top. Click `journal-link`, select `concise` in `tone-picker`, then click `write-journal`. |
| Zarif | 173 | 3:33 | 2:58 | Show progress. Wait until the button says Regenerate and the draft appears. |
| Zarif | 194 | 3:50 | 3:12 | Show the summary, `unsupported-count` and highlights. The reference had four flagged sentences. |
| Zarif | 213 | 4:07 | 3:26 | Click the Kyoto Station note citation, originally note 28. Show the Haruka ride and ICOCA cards in `cite-panel`. Close it. |
| Zarif | 232 | 4:28 | 3:43 | Expand `#journal-trace summary`. Scroll to the table. Show five stops and their notes loaded by the app. |
| Zarif | 253 | 4:58 | 4:08 | Edit the day summary. Prefix “My day in Kyoto” and a colon plus space, preserving citation tokens. Wait for autosave to finish and Saved, click Done, show edited by you. The original did not click Regenerate. |
| Ivan | 274 | 5:20 | 4:27 | Back to day timeline, then `ask-link`. Show the question field. |
| Ivan | 285 | 5:38 | 4:42 | Fill `ask-question` with “How much was the bill at the izakaya?” Click `ask-submit`. Wait for the new answer. |
| Ivan | 303 | 5:58 | 4:58 | Show the full answer and citation. The old response gave 6,800 yen for two and also claimed the information was missing. |
| Ivan | 312 | 6:17 | 5:14 | Open the dinner citation to show the cash-only note if time allows. Close it. The old guide used an editorial correction here. |
| Ivan | 320 | 6:45 | 5:38 | Expand How this was made under that answer. The reference searched izakaya, returned three notes and cited note 37. |
| Ivan | 328 | 7:00 | 5:50 | Click `ask-clear`. Enter “What was the name of our hotel?” Click Ask and wait for a fresh answer. |
| Ivan | 346 | 7:17 | 6:04 | Show the response. The notes mention early bag drop and 3 pm check-in but omit the hotel name. |
| Ivan | 356 | 7:35 | 6:19 | Hold the final answer for the closing words. End cleanly after “Thanks for joining us in Kyoto.” |

**Check the facts before locking the cut.** Model responses, citations and row counts vary. The yellow count checks citation references, not factual accuracy. The numbers and contradiction in the script came from one real run. If the new UI shows a different result, use a clearly labeled excerpt from the original run for the specific claim, trim the mismatched words or flag a pickup. Never edit the app’s response to fabricate a match. Use note text to find records. A different note ID is normal. Distinguish the app’s initial retrieval from searches requested by the agent.

## How the original videos were assembled

1. The first walkthrough used macOS Samantha at rate 155, one clip per passage, converted to 24 kHz mono PCM. The capture logged narration start times, waited during actual model calls and placed audio at those offsets. Captions were approximate 12-word groups. The first master ran 374.04 seconds at 25 fps. It included citation and trace detail stills around 213–230.5 and 232–252 seconds and a correction overlay around 303–327 seconds. This describes the earlier process only. Use the recorded voices for this production.
2. We removed the sound and replaced the original chapter strip with a script panel. The final group rewrite used 24 paragraphs, eight per speaker. To reproduce the exact reference map, count whitespace-separated words before each row as N. Long start = N × 2/3 seconds. Short start = N × 5/9 seconds. Use full precision internally and append the endpoint at 720 words. Long handoffs are 2:40 and 5:20. Short handoffs are 2:13.333 and 4:26.667.
3. The old renderer mapped each raw interval linearly to the corresponding word interval using FFmpeg setpts, with 374.04 as the last source boundary. For a new capture use the new event log. Within each shot, match the click to its spoken verb, shorten idle waits and extend legible result views. Label shortened waits where necessary. Avoid stretching the whole capture by one factor.
4. The long silent guide used a 1280 × 712 app region above a 1280 × 204 strip, H.264, yuv420p, 15 fps, 7,200 frames. It used Pillow to draw one panel per word. Use a navy background #102336, white Arial Bold 35 px, previous words #B4C6D4 and the active word in dark ink over #FFE260. Set Edwin, Zarif and Ivan in #77E4D0, #FFD080 and #B5BDFF respectively. Fit complete sentences into up to three lines, 1190 px wide with 45 px spacing. Each word lasts exactly ten frames. The short guide plays those frames at 18 fps. Scale or pad the new UI to keep controls visible instead of blindly cropping the bottom. Use the reference MP4s for precise framing.
5. Keep that fixed-speed guide separate from the **audience cut**. For the audience cut use the full refreshed UI and real speech, without the rehearsal strip. If captions are needed, align them to actual edited speech. Preserve the updated UI’s legibility and avoid overlaying a source citation or tool trace.

## Export and verify

Render a picture track and matching edited voice track for each runtime. The following example assumes the short picture and voice tracks have already been aligned. Run a measured two-pass loudness normalization if available, targeting about −16 LUFS and a true peak below −1.5 dB. The example provides a single-pass fallback.

```bash
ffmpeg -i "$work/picture-short.mp4" -i "$work/voices-short.wav" \
  -map 0:v:0 -map 1:a:0 -c:v libx264 -crf 18 -pix_fmt yuv420p \
  -af loudnorm=I=-16:TP=-1.5:LRA=11 -ar 48000 -c:a aac -b:a 192k \
  -movflags +faststart "$work/trip-journal-demo.mp4"
ffprobe -v error -show_entries stream=codec_type,codec_name,duration:format=duration \
  -of json "$work/trip-journal-demo.mp4"
```

Repeat for the long master with the matching tracks. Check the first and last words, the two handoffs, both questions, every change of screen and the final sync. Watch both exports from beginning to end with headphones. Check for duplicate voices, meeting chatter, private windows, clipped words and stale subtitles. Confirm that the submission is between five and seven minutes. Never hide a mismatch by truncating the end of a voice track.

Return the narrated short and long MP4s, silent refreshed guide, aligned captions, source-to-final cue CSV and a short list of any unresolvable differences. Keep working files out of Git. Give the team the export paths for review before any video hosting or submission.
