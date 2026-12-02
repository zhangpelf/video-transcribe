---
name: video-transcribe
description: This skill should be used when the user asks to "转录视频", "转录音频", "视频内容分析", "提取视频重点", "音频转文字", "视频字幕", "视频总结", "video transcription", "transcribe audio", "video summary", or mentions video/audio content that needs transcription, analysis, or conversion to structured output.
---

# Video/Audio Transcription → Structured Output

Convert video or audio content into searchable, structured study materials.

## Pipeline Overview

```
Input (video/audio URL or file)
    ↓ Step 1: Transcribe
Whisper SRT + raw text
    ↓ Step 2: Clean
Structured markdown with timestamps
    ↓ Step 3: Analyze (optional)
Key points, summaries, chapter markers
    ↓ Step 4: Build
Searchable HTML site or Markdown report
```

## Step 1: Transcribe

Determine the best transcription method based on input type and available tools.

**Method A: Local Whisper (preferred for privacy, no API key needed)**
- Model: `large-v3-turbo` for Chinese, `large-v3` for English
- Language: `--language zh` or `--language en`
- Output: `--output_format srt --output_format txt`
- Command: `whisper <input> --model large-v3-turbo --language zh --output_format srt --output_format txt --output_dir <dir>`

**Method B: Whisper API (faster, requires OpenAI key)**
- Use `openai-whisper-api` skill if available
- Upload audio file, get SRT + text

**Method C: Existing Subtitles (skip transcription)**
- If input is a video with embedded subtitles (YouTube, Bilibili)
- Extract with `yt-dlp --write-subs` or download SRT directly

**Output files**:
- `<base>.srt` — timestamped segments
- `<base>.txt` — raw text stream

## Step 2: Clean Transcript

Transform raw Whisper output into structured, readable Markdown.

Use `scripts/clean_transcripts.py` for deterministic, regex-based cleaning:

```bash
python3 scripts/clean_transcripts.py \
  --srt <input.srt> \
  --fillers "zh" \  # language: zh or en
  --output <output.md>
```

**Cleaning operations**:
1. Remove verbal fillers (hesitations, redundant connectors)
2. Group fragmented segments into logical paragraphs
3. Detect topic breaks via silence gaps + topic-intro patterns
4. Add timestamp anchors (`<a id="t{seconds}">`) for click-to-seek
5. Generate a topic heading from the first paragraph

**Output**: `<base>.md` — clean, timestamped, paragraph-grouped Markdown

## Step 3: Analyze (Optional)

For long content (>30 min) or educational material, run AI analysis to extract:

- **Chapter markers**: Topic transitions, section boundaries
- **Key points**: Numbered takeaways with timestamps
- **Vocabulary/terms**: Domain-specific terms with definitions
- **Q&A pairs**: Questions posed and answers given
- **Action items**: Homework, recommendations, next steps

**Approach**: Feed the cleaned Markdown to Codex (the current session) for analysis. Generate a companion file `<base>_analysis.md`.

**When to skip**: Short videos (<10 min), entertainment, or when user only needs raw transcript.

## Step 4: Build Output

Generate the final deliverable based on user preference.

**Option A: Searchable HTML Site (default for multi-part courses)**
Use `scripts/build_site.py`:

```bash
python3 scripts/build_site.py \
  --input-dir <transcripts_dir> \
  --audio-dir <audio_dir> \
  --output-dir <site_dir> \
  --title "Course Title"
```

Features:
- `index.html` — table of contents with global search
- `lesson_XXX.html` — per-lesson page with audio player, searchable segments, click-to-seek timestamps
- Responsive design, no external dependencies

**Option B: Single Markdown Report**
Concatenate all cleaned transcripts into one file with TOC:
```bash
cat $(ls -v transcripts/*.md) > full_report.md
```

**Option C: Rendered HTML Report**
Pass the Markdown to `render-html` skill with `--template academic` or `--template industry-report`.

## Input Handling

| Input Type | Method | Notes |
|-----------|--------|-------|
| Local MP3/MP4/M4A | Local Whisper | Direct file path |
| YouTube URL | yt-dlp + Local Whisper | `yt-dlp -f bestaudio <URL>` |
| Bilibili URL | yt-dlp (with cookies) | See `references/whisper-guide.md` |
| WeChat Channels (weixin.qq.com/sph) | Channels→Bilibili→yt-dlp (with cookies) | See `references/channels-download.md` |
| Existing SRT | Skip Step 1 | Go directly to Step 2 |
| YouTube with CC | yt-dlp --write-subs | Skip Whisper entirely |

## Quality Checklist

Before delivering output:
- [ ] Transcription covers full duration (check first and last 30 seconds)
- [ ] No large sections of `[Music]` or `[Silence]` unless appropriate
- [ ] Timestamps are monotonic (no gaps >60s without explanation)
- [ ] Paragraph breaks align with natural topic transitions
- [ ] HTML site loads and search works (test `index.html` in browser)

## Additional Resources

### Reference Files
- **`references/pipeline.md`** — Detailed 5-phase workflow (adapted from production pipeline)
- **`references/whisper-guide.md`** — Whisper local vs API comparison, setup, troubleshooting
- **`references/channels-download.md`** — WeChat Channels (视频号) share-link extraction: metadata API, Bilibili mirror locating, cookie export, yt-dlp download, fallbacks
- **`references/templates.md`** — HTML template customization, CSS design tokens

### Scripts
- **`scripts/clean_transcripts.py`** — Deterministic transcript cleaner (no LLM needed)
- **`scripts/build_site.py`** — Static site generator from transcripts + audio
- **`scripts/analyze.py`** — LLM-based content analysis (optional, requires API key)

## Dependencies

Required:
- Python 3.9+
- `ffmpeg` (for audio extraction and preprocessing)

For local Whisper:
- `openai-whisper` Python package: `pip install openai-whisper`
- Or `faster-whisper` for GPU acceleration: `pip install faster-whisper`

For yt-dlp:
- `yt-dlp`: `pip install yt-dlp` or `brew install yt-dlp`

For API fallback:
- OpenAI API key (stored in env: `OPENAI_API_KEY`)
