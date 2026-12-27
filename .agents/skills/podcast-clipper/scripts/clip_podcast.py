import argparse
import json
import subprocess
from pathlib import Path


def fmt_ass_time(seconds: float) -> str:
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    cs = int(round((seconds - int(seconds)) * 100))
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def build_ass(words: list[dict], clip_start: float, out_path: Path, group_size: int = 3) -> None:
    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: MobileCap,Arial,74,&H00FFFFFF,&H0000FFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,6,2,2,120,120,420,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = [header]
    for i in range(0, len(words), group_size):
        chunk = words[i : i + group_size]
        if not chunk:
            continue
        start = max(0.0, chunk[0]["start"] - clip_start)
        end = max(start + 0.2, chunk[-1]["end"] - clip_start)
        text = " ".join(w["word"].strip().upper() for w in chunk)
        lines.append(f"Dialogue: 0,{fmt_ass_time(start)},{fmt_ass_time(end)},MobileCap,,0,0,0,,{text}\n")
    out_path.write_text("".join(lines), encoding="utf-8")


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--url", help="Podcast video URL (downloads only the selected clip)")
    p.add_argument("--input", help="Local video file path")
    p.add_argument("--start", type=float, required=True)
    p.add_argument("--end", type=float, required=True)
    p.add_argument("--words-json", required=True, help="selected_clip.json or JSON list of {word, start, end}")
    p.add_argument("--output", default="clip_9x16.mp4")
    args = p.parse_args()

    duration = args.end - args.start
    if duration <= 0 or duration > 30.0:
        raise SystemExit(f"Clip duration must be >0 and <=30s, got {duration:.2f}s")

    raw_clip = Path("tmp_segment.mp4")
    ass_file = Path("tmp_captions.ass")

    if args.url:
        section = f"*{args.start:.2f}-{args.end:.2f}"
        subprocess.run([
            "yt-dlp", "-f", "bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/best[height<=1080]",
            "--download-sections", section,
            "--force-keyframes-at-cuts",
            "-o", str(raw_clip), args.url
        ], check=True)
    elif args.input:
        subprocess.run([
            "ffmpeg", "-y", "-ss", str(args.start), "-t", str(duration),
            "-i", args.input, "-c", "copy", str(raw_clip)
        ], check=True)
    else:
        raise SystemExit("Provide either --url or --input")

    raw_data = json.loads(Path(args.words_json).read_text(encoding="utf-8"))
    words = raw_data["words"] if isinstance(raw_data, dict) else raw_data
    build_ass(words, args.start, ass_file)

    vf = f"scale=-2:1920,crop=1080:1920,ass={ass_file.as_posix()}"
    subprocess.run([
        "ffmpeg", "-y", "-i", str(raw_clip),
        "-vf", vf,
        "-t", f"{duration:.2f}",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "veryfast", "-crf", "22",
        "-c:a", "aac", "-b:a", "128k",
        "-movflags", "+faststart",
        args.output
    ], check=True)

    raw_clip.unlink(missing_ok=True)
    ass_file.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
