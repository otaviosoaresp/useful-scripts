# yt-transcribe

CLI tool to extract subtitles from YouTube videos and save as text files.

## Project Structure

```
yt-transcribe/
├── yt-transcribe.py    # Main script
├── requirements.txt    # Dependencies (yt-dlp)
└── CLAUDE.md
```

## Usage

```bash
python yt-transcribe.py "https://youtube.com/watch?v=xxx"
python yt-transcribe.py "https://youtube.com/watch?v=xxx" -o ./output/
python yt-transcribe.py "https://youtube.com/watch?v=xxx" -l en
```

## Development Guidelines

- Python 3.8+ required
- Single-file script, keep it simple
- Use type hints for all function signatures
- Prefer specific types over `Any` or `dict` without type params
- No inline comments; refactor to small explicit functions if clarification needed
- Handle errors with clear messages and appropriate exit codes

## Testing

```bash
pip install -r requirements.txt
python yt-transcribe.py "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
ls -la ~/transcriptions/
```

## Output Files

- `{video-title}.txt` - Clean text without timestamps
- `{video-title}.timestamps.txt` - Text with `[HH:MM:SS]` markers
