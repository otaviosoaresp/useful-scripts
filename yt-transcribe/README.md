# yt-transcribe

CLI tool to extract subtitles from YouTube videos and save as text files.

## Installation

```bash
cd yt-transcribe
pip install -r requirements.txt
```

## Usage

```bash
# Basic usage (saves to ~/transcriptions/)
python yt-transcribe.py "https://youtube.com/watch?v=xxx"

# Custom output directory
python yt-transcribe.py "https://youtube.com/watch?v=xxx" -o ./notes/

# Specific language
python yt-transcribe.py "https://youtube.com/watch?v=xxx" -l en
```

## Arguments

| Argument | Description |
|----------|-------------|
| `url` | YouTube video URL (required) |
| `-o, --output` | Output directory (default: `~/transcriptions/`) |
| `-l, --lang` | Subtitle language code (default: auto-detect) |

## Output

Two files are created for each video:

- `{video-title}.txt` - Clean text without timestamps
- `{video-title}.timestamps.txt` - Text with `[HH:MM:SS]` markers

## Subtitle Selection

When `-l` is not specified:
1. Manual subtitles (uploaded by creator)
2. Auto-generated subtitles
3. Any available subtitle

When `-l` is specified, uses exact language match or shows available languages if not found.

## Dependencies

- Python 3.8+
- yt-dlp
