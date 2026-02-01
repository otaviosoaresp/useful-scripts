#!/usr/bin/env python3

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Extract subtitles from YouTube videos and save as text files."
    )
    parser.add_argument("url", help="YouTube video URL")
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=Path.home() / "transcriptions",
        help="Output directory (default: ~/transcriptions/)",
    )
    parser.add_argument(
        "-l",
        "--lang",
        help="Subtitle language code (default: auto-detect)",
    )
    return parser.parse_args()


def extract_video_id(url: str) -> str:
    patterns = [
        r"(?:v=|/v/|youtu\.be/)([a-zA-Z0-9_-]{11})",
        r"(?:embed/)([a-zA-Z0-9_-]{11})",
        r"(?:shorts/)([a-zA-Z0-9_-]{11})",
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    print(f"Error: Could not extract video ID from URL: {url}")
    sys.exit(1)


def get_video_info(video_id: str) -> dict:
    url = f"https://www.youtube.com/watch?v={video_id}"
    cmd = [
        "yt-dlp",
        "--dump-json",
        "--skip-download",
        url,
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        return json.loads(result.stdout)
    except subprocess.CalledProcessError as e:
        print(f"Error: Failed to get video info: {e.stderr}")
        sys.exit(1)
    except json.JSONDecodeError:
        print("Error: Failed to parse video info")
        sys.exit(1)


def get_available_subtitles(video_info: dict) -> tuple[dict, dict]:
    manual_subs = video_info.get("subtitles", {})
    auto_subs = video_info.get("automatic_captions", {})
    return manual_subs, auto_subs


def select_best_subtitle(
    manual_subs: dict, auto_subs: dict, preferred_lang: str | None
) -> tuple[str, bool]:
    if preferred_lang:
        if preferred_lang in manual_subs:
            return preferred_lang, False
        if preferred_lang in auto_subs:
            return preferred_lang, True
        available = list(manual_subs.keys()) + list(auto_subs.keys())
        print(f"Error: Language '{preferred_lang}' not found.")
        print(f"Available languages: {', '.join(sorted(set(available)))}")
        sys.exit(1)

    if manual_subs:
        lang = next(iter(manual_subs.keys()))
        return lang, False

    if auto_subs:
        lang = next(iter(auto_subs.keys()))
        return lang, True

    print("Error: No subtitles available for this video.")
    sys.exit(1)


def download_subtitle(video_id: str, lang: str, is_auto: bool, output_dir: Path) -> Path:
    url = f"https://www.youtube.com/watch?v={video_id}"
    output_template = str(output_dir / "%(title)s.%(ext)s")

    cmd = [
        "yt-dlp",
        "--skip-download",
        "--write-sub" if not is_auto else "--write-auto-sub",
        "--sub-lang", lang,
        "--sub-format", "vtt",
        "--convert-subs", "vtt",
        "-o", output_template,
        url,
    ]

    try:
        subprocess.run(cmd, capture_output=True, text=True, check=True)
    except subprocess.CalledProcessError as e:
        print(f"Error: Failed to download subtitles: {e.stderr}")
        sys.exit(1)

    vtt_files = list(output_dir.glob(f"*.{lang}.vtt"))
    if not vtt_files:
        print("Error: Subtitle file not created")
        sys.exit(1)

    return vtt_files[0]


def parse_vtt(vtt_path: Path) -> list[tuple[str, str]]:
    content = vtt_path.read_text(encoding="utf-8")
    lines = content.split("\n")

    entries = []
    current_time = ""
    current_text = []

    timestamp_pattern = re.compile(r"(\d{2}:\d{2}:\d{2})\.\d{3}\s*-->")

    i = 0
    while i < len(lines):
        line = lines[i].strip()

        match = timestamp_pattern.match(line)
        if match:
            if current_text and current_time:
                text = " ".join(current_text)
                text = re.sub(r"<[^>]+>", "", text)
                text = text.strip()
                if text:
                    entries.append((current_time, text))

            current_time = match.group(1)
            current_text = []
            i += 1
            continue

        if line and not line.startswith("WEBVTT") and not line.startswith("Kind:") and not line.startswith("Language:") and not re.match(r"^\d+$", line):
            if current_time:
                current_text.append(line)

        i += 1

    if current_text and current_time:
        text = " ".join(current_text)
        text = re.sub(r"<[^>]+>", "", text)
        text = text.strip()
        if text:
            entries.append((current_time, text))

    return entries


def deduplicate_entries(entries: list[tuple[str, str]]) -> list[tuple[str, str]]:
    if not entries:
        return []

    deduped = []
    seen_texts = set()

    for time, text in entries:
        normalized = text.lower().strip()
        if normalized not in seen_texts:
            seen_texts.add(normalized)
            deduped.append((time, text))

    return deduped


def format_clean_text(entries: list[tuple[str, str]]) -> str:
    texts = [text for _, text in entries]
    return "\n".join(texts)


def format_timestamped(entries: list[tuple[str, str]]) -> str:
    lines = [f"[{time}] {text}" for time, text in entries]
    return "\n".join(lines)


def sanitize_filename(title: str) -> str:
    sanitized = re.sub(r'[<>:"/\\|?*]', "", title)
    sanitized = sanitized.strip(". ")
    sanitized = sanitized[:200]
    return sanitized


def save_transcripts(
    clean_text: str,
    timestamped_text: str,
    output_dir: Path,
    filename: str,
) -> tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)

    clean_path = output_dir / f"{filename}.txt"
    timestamped_path = output_dir / f"{filename}.timestamps.txt"

    clean_path.write_text(clean_text, encoding="utf-8")
    timestamped_path.write_text(timestamped_text, encoding="utf-8")

    return clean_path, timestamped_path


def main() -> None:
    args = parse_args()

    video_id = extract_video_id(args.url)
    print(f"Video ID: {video_id}")

    print("Fetching video info...")
    video_info = get_video_info(video_id)
    title = video_info.get("title", video_id)
    print(f"Title: {title}")

    manual_subs, auto_subs = get_available_subtitles(video_info)

    if not manual_subs and not auto_subs:
        print("Error: No subtitles available for this video.")
        sys.exit(1)

    lang, is_auto = select_best_subtitle(manual_subs, auto_subs, args.lang)
    sub_type = "auto-generated" if is_auto else "manual"
    print(f"Using {sub_type} subtitles in '{lang}'")

    args.output.mkdir(parents=True, exist_ok=True)

    print("Downloading subtitles...")
    vtt_path = download_subtitle(video_id, lang, is_auto, args.output)

    print("Processing subtitles...")
    entries = parse_vtt(vtt_path)
    entries = deduplicate_entries(entries)

    clean_text = format_clean_text(entries)
    timestamped_text = format_timestamped(entries)

    filename = sanitize_filename(title)
    clean_path, timestamped_path = save_transcripts(
        clean_text, timestamped_text, args.output, filename
    )

    vtt_path.unlink()

    print(f"Saved: {clean_path}")
    print(f"Saved: {timestamped_path}")


if __name__ == "__main__":
    main()
