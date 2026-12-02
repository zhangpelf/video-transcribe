# Video Transcription Pipeline — Detailed Guide

Complete workflow for converting video/audio content into structured study materials.

## 5-Phase Pipeline

| Phase | Input | Output | Tool | Time Estimate |
|-------|-------|--------|------|---------------|
| 0. Source Prep | Raw video/audio | Normalized audio | ffmpeg | 5-10 min |
| 1. Transcribe | Audio file | SRT + TXT | Whisper | 15-60 min |
| 2. Clean | SRT + TXT | Structured MD | clean_transcripts.py | 1-2 min |
| 3. Analyze (opt) | Clean MD | Analysis MD | analyze.py | 2-5 min |
| 4. Build | MD files | HTML site | build_site.py | 1 min |

## Phase 0: Source Preparation

### Audio Extraction from Video

```bash
# Extract audio from video, normalize levels
ffmpeg -i input.mp4 -vn -ar 16000 -ac 1 -c:a pcm_s16le temp.wav

# Compress to MP3 for storage (keep 16000 Hz for Whisper)
ffmpeg -i temp.wav -ar 16000 -ac 1 -b:a 32k output.mp3

# Extract audio from YouTube/Bilibili without downloading full video
yt-dlp -f bestaudio -x --audio-format mp3 --audio-quality 0 "URL"
```

### Batch Download with yt-dlp

```bash
# YouTube playlist
yt-dlp -f bestaudio -x --audio-format mp3 --audio-quality 0 \
  -o "%(playlist_index)s_%(title)s.%(ext)s" \
  "PLAYLIST_URL"

# Bilibili (may need cookies)
yt-dlp --cookies-from-browser firefox -f bestaudio -x \
  --audio-format mp3 --audio-quality 0 \
  -o "%(title)s.%(ext)s" \
  "https://www.bilibili.com/video/BVxxxxx"
```

### Naming Convention

Use short, sortable names:
- `p01.mp3`, `p02.mp3` for sequential courses
- `YYYY-MM-DD_topic.mp3` for dated content
- Keep original filename in a metadata file if needed

## Phase 1: Transcription

### Local Whisper Setup

```bash
# Install
pip install openai-whisper

# Or faster alternative with GPU
pip install faster-whisper

# Download model (one-time, ~1.5GB)
whisper --model large-v3-turbo --language zh /dev/null 2>/dev/null || true
```

### Transcription Commands

```bash
# Standard (Chinese lecture)
whisper p01.mp3 \
  --model large-v3-turbo \
  --language zh \
  --output_format srt \
  --output_format txt \
  --output_dir ./audio

# English podcast
whisper ep01.mp3 \
  --model large-v3 \
  --language en \
  --output_format srt \
  --output_format txt \
  --output_dir ./audio

# Faster-whisper (GPU recommended)
python3 -c "
from faster_whisper import WhisperModel
model = WhisperModel('large-v3', device='cuda', compute_type='float16')
segments, info = model.transcribe('p01.mp3', language='zh', beam_size=5)
for s in segments:
    print(f'[{s.start:.2f} -> {s.end:.2f}] {s.text}')
"
```

### Whisper API Fallback

```bash
# Requires OPENAI_API_KEY
curl https://api.openai.com/v1/audio/transcriptions \
  -H "Authorization: Bearer $OPENAI_API_KEY" \
  -H "Content-Type: multipart/form-data" \
  -F file="@p01.mp3" \
  -F model="whisper-1" \
  -F response_format="srt" \
  -F language="zh"
```

### Quality Check

After transcription, verify:
1. **Coverage**: First and last 30 seconds have text
2. **Language**: No sections misidentified as other language
3. **Gaps**: No unexplained >60s gaps in timestamps
4. **Common errors**: Check for repeated misheard terms (create a correction map)

### Long Audio Handling

For files >2 hours or if OOM occurs:

```bash
# Split into 15-min chunks
ffmpeg -i long_audio.mp3 -f segment -segment_time 900 \
  -c copy chunk_%03d.mp3

# Transcribe chunks
for f in chunk_*.mp3; do
  whisper "$f" --model large-v3-turbo --language zh \
    --output_format srt --output_dir ./chunks
done

# Merge SRTs (time offset correction needed)
python3 -c "
import glob, re
files = sorted(glob.glob('chunks/*.srt'))
offset = 0
out = []
for f in files:
    with open(f) as fh:
        content = fh.read()
    # Add offset to timestamps, then increment offset by chunk duration
    # (simplified — real implementation needs proper SRT parsing)
    out.append(content)
    offset += 900
with open('merged.srt', 'w') as fh:
    fh.write('\n\n'.join(out))
"
```

## Phase 2: Clean Transcript

The `clean_transcripts.py` script performs deterministic cleaning:

1. **Filler removal**: Regex-based stripping of hesitations and discourse markers
2. **Paragraph grouping**: Topic detection via silence gaps + intro patterns
3. **Timestamp anchors**: Click-to-seek markers for HTML playback
4. **Topic heading**: Auto-extracted from first paragraph

### Language-Specific Filler Lists

**Chinese fillers** (in `clean_transcripts.py`):
- Hesitation: 呃, 嗯, 啊, 哎, 额, 哦
- Discourse: 就是说, 对吧, 好吧, 是不是
- Redundant: 然后然后, 那么那么, 所以说
- Boundary: 对吧/是吧/是不是 at sentence end

**English fillers**:
- Verbal: uh, um, ah, er
- Discourse: you know, like, so, well, I mean
- Redundant: and and, so so, then then

### Custom Fillers

To add domain-specific fillers, modify the `FILLERS` dict in `clean_transcripts.py` or pass a custom regex file (future feature).

## Phase 3: AI Analysis

The `analyze.py` script sends transcript chunks to an LLM for structured analysis.

### Analysis Dimensions

| Dimension | Description | Use Case |
|-----------|-------------|----------|
| **Chapters** | Topic boundaries with timestamps | Navigation, TOC |
| **Key Points** | Numbered insights with categories | Review, flashcards |
| **Terms** | Domain vocabulary with definitions | Glossary, study notes |
| **Q&A Pairs** | Questions and answers from content | Self-test, review |

### Chunking Strategy

Transcripts are split at paragraph boundaries into ~12,000 character chunks (safe for most models). Overlapping chunks are not used — each chunk is analyzed independently and results are merged.

### Merging Logic

- **Chapters**: Deduplicate by title (case-insensitive)
- **Key Points**: Keep all (no dedup, may have duplicates across chunks)
- **Terms**: Deduplicate by term text
- **Q&A**: Deduplicate by (question, answer) pair

### Cost Estimation

| Content Length | Chunks | Tokens | Cost (GPT-4o) |
|---------------|--------|--------|---------------|
| 30 min lecture | 1 | ~15K | ~$0.05 |
| 2 hour course | 3 | ~45K | ~$0.15 |
| 8 hour course | 8 | ~120K | ~$0.40 |

## Phase 4: Build Site

The `build_site.py` script generates a self-contained static site:

### Output Structure

```
site/
├── index.html          # TOC + global search
├── lesson_p01.html     # Lesson 1: audio + segments + search
├── lesson_p02.html     # Lesson 2: ...
└── ...
```

### Features

- **Index page**: Card-based TOC with real-time search across all lesson text
- **Lesson page**: Audio player (if audio provided), timestamped segments, per-lesson search with highlighting
- **Click-to-seek**: Click any timestamped segment to jump audio playback
- **Search**: Client-side, no backend needed
- **Responsive**: Mobile-friendly, works offline
- **Print-friendly**: `@media print` hides audio player and search bar

### Theme Options

| Theme | CSS | Use Case |
|-------|-----|----------|
| `light` | Clean white, blue accent | Default, most readable |
| `dark` | Dark mode, blue accent | Night reading |
| `auto` | Respects `prefers-color-scheme` | User preference |

### Customization

To customize colors or layout:
1. Edit the `themes` dict in `build_site.py`
2. Or override CSS by adding a `<style>` block after the generated one
3. Or modify the `LESSON_TPL` / `INDEX_TPL` strings in the script

## Quality Standards

### Before Delivery

- [ ] All audio files have matching transcript files
- [ ] First and last 30 seconds of each transcript are non-empty
- [ ] No unexplained >60s timestamp gaps
- [ ] HTML site loads without errors in browser
- [ ] Global search returns results from all lessons
- [ ] Click-to-seek works (if audio provided)
- [ ] Print preview shows clean text layout

### Known Issues & Workarounds

| Issue | Cause | Workaround |
|-------|-------|------------|
| Whisper misidentifies language | Short intro music | Add `--language zh` explicitly |
| OOM on long files | Memory limit | Split audio into 15-min chunks |
| Slow transcription | CPU-only, no GPU | Use `faster-whisper` with `--compute_type int8` |
| Missing Bilibili subtitles | Region/cookie issue | Use `--cookies-from-browser` or manual download |
| HTML too large | Many lessons | Split into multiple site directories |
| Search slow | 100K+ segments | Paginate or add virtual scrolling (future) |

## Batch Processing

For a full course with 10+ lessons:

```bash
#!/bin/bash
# batch_process.sh
INPUT_DIR="./audio"
OUTPUT_DIR="./site"
TITLE="Course Title"

# Step 1: Transcribe all (if not already done)
for f in "$INPUT_DIR"/*.mp3; do
    base=$(basename "$f" .mp3)
    if [ ! -f "$INPUT_DIR/$base.srt" ]; then
        echo "Transcribing $base..."
        whisper "$f" --model large-v3-turbo --language zh \
            --output_format srt --output_format txt \
            --output_dir "$INPUT_DIR"
    fi
done

# Step 2: Clean all
mkdir -p transcripts
for srt in "$INPUT_DIR"/*.srt; do
    base=$(basename "$srt" .srt)
    echo "Cleaning $base..."
    python3 scripts/clean_transcripts.py \
        --srt "$srt" \
        --output "transcripts/$base.md" \
        --lang zh
done

# Step 3: Analyze all (optional)
for md in transcripts/*.md; do
    base=$(basename "$md" .md)
    echo "Analyzing $base..."
    python3 scripts/analyze.py \
        --input "$md" \
        --output "transcripts/${base}_analysis.md" \
        --model gpt-4o
done

# Step 4: Build site
python3 scripts/build_site.py \
    --input-dir transcripts \
    --audio-dir "$INPUT_DIR" \
    --output-dir "$OUTPUT_DIR" \
    --title "$TITLE" \
    --theme auto

echo "Done: open $OUTPUT_DIR/index.html"
```
