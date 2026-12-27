---
name: podcast-clipper
description: Converts a 3-4 hour podcast into the single best under-30-second 9:16 vertical clip with burned-in, mobile-safe captions. Supports two input modes: (1) YouTube/video URL only, or (2) user-provided transcript (.srt, .vtt, .txt, .json, or pasted text) with or without a video URL/file. Use when the user asks to clip a podcast, find the best moment from a transcript, or export a Short/Reel/TikTok under 30s. Do not use for full-episode editing or landscape 16:9 exports.
---

# Podcast Clipper (9:16, <30s, URL + Transcript Modes)

## Goal
Find the highest-retention moment (15-29 seconds) from a 3-4 hour podcast using either a **video URL** or a **provided transcript**, then cut only that segment, crop it to 9:16 (`1080x1920`), burn in mobile-safe captions, and export a fast-start MP4 for mobile.

## Choose Input Mode

### Mode A: Video URL only (no transcript provided)
1. **Check for existing YouTube captions first**
   - Run `yt-dlp --write-auto-sub --write-sub --sub-lang en --skip-download --sub-format vtt -o "source.%(ext)s" "<URL>"`.
   - If clean VTT/SRT captions are downloaded, parse them and skip audio transcription.
2. **Fallback to audio-only transcription**
   - If no usable captions exist, fetch audio only (`yt-dlp -f bestaudio -o "audio.%(ext)s" "<URL>"`).
   - Transcribe with `faster-whisper` (`small` or `medium`, `word_timestamps=True`).

### Mode B: Transcript provided (pasted text, `.srt`, `.vtt`, `.txt`, or `.json`)
1. **Skip downloading and transcribing the full episode completely.**
2. **Normalize timestamps:**
   - Parse `.srt`, `.vtt`, or `.json` timestamps directly.
   - If pasted text has timestamps (e.g., `[01:14:22]`), use them to locate the clip window.
   - If pasted text has **no timestamps** and a URL/file is also provided, locate the chosen quote by fetching only the episode captions or matching audio.
3. **If no video URL/file was provided yet:**
   - Still select the best under-30s excerpt, save `selected_clip.json`, and ask the user for the YouTube URL or MP4 so rendering can finish.

## Shared Steps (Both Modes)

3. **Score and select the single best clip (strictly <= 29.0s)**
   - Scan long transcripts in overlapping 15-minute chunks so 3-4 hour episodes never overflow context.
   - Score candidate windows (15-29s) on:
     - **Hook (0-3s):** Bold claim, contrarian take, emotional spike, or direct question.
     - **Self-contained arc:** Understandable without prior episode context.
     - **Clean boundaries:** Starts at the beginning of a sentence/clause and ends on a complete thought or punchline.
   - Save `selected_clip.json` with `start_sec`, `end_sec`, `hook_reason`, and `words` (`[{"word": "...", "start": 0.0, "end": 0.3}]`).
   - If only segment-level timestamps exist (from `.srt`/`.vtt`), download the ~35s video section first and run `faster-whisper` (`word_timestamps=True`) **only on that 35-second clip** for crisp word-by-word caption timing.

4. **Cut, crop to 9:16, and burn in mobile-safe captions**
   - Run `scripts/clip_podcast.py` with `--url <URL>` (or `--input <file>`), `--start`, `--end`, and `--words-json selected_clip.json`.
   - For URLs, `clip_podcast.py` uses `yt-dlp --download-sections` so only the winning clip is downloaded.
   - Output `clip_9x16.mp4` (`1080x1920`, H.264/AAC, `-movflags +faststart`).
   - Keep captions inside mobile safe zones (`MarginV=420`, `MarginL=120`, `MarginR=120`).

## Constraints
- Never exceed 30.0 seconds (target 18-29s).
- Never download or re-encode the full 3-4 hour video track.
- Always verify final duration, resolution (`1080x1920`), and audio sync with `ffprobe`.
