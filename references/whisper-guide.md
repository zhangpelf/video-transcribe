# Whisper Guide — Local vs API

Comparison and setup for Whisper transcription backends.

## Quick Comparison

| Aspect | Local Whisper | Whisper API | faster-whisper |
|--------|---------------|-------------|----------------|
| **Privacy** | ✅ Data stays local | ❌ Sent to OpenAI | ✅ Data stays local |
| **Cost** | Free (GPU electricity) | ~$0.006/min | Free |
| **Speed** | 0.3-0.5x real-time (CPU) | Instant | 5-10x real-time (GPU) |
| **Setup** | pip install | API key only | pip install + optional GPU |
| **Quality** | Best (large-v3) | Best (whisper-1) | Best (large-v3) |
| **Offline** | ✅ Yes | ❌ No | ✅ Yes |
| **Chinese** | Good | Good | Good |

## Local Whisper Setup

### Standard openai-whisper

```bash
pip install openai-whisper

# CPU transcription (any machine)
whisper input.mp3 --model large-v3-turbo --language zh

# First run downloads model (~1.5GB) to ~/.cache/whisper/
```

### faster-whisper (Recommended for GPU)

```bash
pip install faster-whisper

# With NVIDIA GPU
python3 -c "
from faster_whisper import WhisperModel
model = WhisperModel('large-v3', device='cuda', compute_type='float16')
segments, info = model.transcribe('input.mp3', language='zh', beam_size=5)
for s in segments:
    print(f'[{s.start:.2f}->{s.end:.2f}] {s.text}')
"

# With CPU (slower but still usable)
python3 -c "
from faster_whisper import WhisperModel
model = WhisperModel('large-v3', device='cpu', compute_type='int8')
segments, info = model.transcribe('input.mp3', language='zh', beam_size=5)
"
```

### MPS (Apple Silicon)

```bash
# Standard whisper works on MPS via PyTorch
whisper input.mp3 --model large-v3-turbo --language zh

# Or explicitly:
PYTORCH_ENABLE_MPS_FALLBACK=1 whisper input.mp3 --model large-v3 --language zh
```

## Model Selection

| Model | Size | Speed | Quality | Use Case |
|-------|------|-------|---------|----------|
| `tiny` | 39M | ~32x RT | Poor | Testing only |
| `base` | 74M | ~16x RT | Fair | Quick draft |
| `small` | 244M | ~6x RT | Good | Balanced |
| `medium` | 769M | ~2x RT | Very Good | Quality priority |
| `large-v3` | 1.5G | ~1x RT | Best | Production |
| `large-v3-turbo` | 1.5G | ~2x RT | Best | Recommended default |

*RT = real-time factor. 1x RT means 1 hour of audio takes 1 hour to process.*

**Recommendation**: Start with `large-v3-turbo`. If quality is insufficient on a specific domain, try `large-v3`.

## Whisper API Setup

### OpenAI

```bash
export OPENAI_API_KEY="sk-..."

# Transcribe
curl https://api.openai.com/v1/audio/transcriptions \
  -H "Authorization: Bearer $OPENAI_API_KEY" \
  -F file="@input.mp3" \
  -F model="whisper-1" \
  -F response_format="srt"
```

### Self-Hosted (via llm-chat MCP or local server)

If you have a local Whisper server:

```bash
export LLM_BASE="http://127.0.0.1:8000/v1"
export LLM_KEY="your-key"

# The analyze.py script will use these automatically
```

## Language Codes

| Language | Code | Notes |
|----------|------|-------|
| Chinese | `zh` | Simplified and Traditional |
| English | `en` | |
| Japanese | `ja` | |
| Korean | `ko` | |
| Spanish | `es` | |
| French | `fr` | |
| German | `de` | |
| Russian | `ru` | |

Always specify `--language` explicitly to avoid misidentification, especially for short intros with music.

## Common Parameters

```bash
whisper input.mp3 \
  --model large-v3-turbo \
  --language zh \
  --output_format srt \        # Options: txt, vtt, srt, tsv, json, all
  --output_format txt \
  --output_dir ./output \
  --initial_prompt "以下是普通话的句子。"  # Context hint for Chinese
  --condition_on_previous_text True  # Better for continuous speech
  --temperature 0.0  # Greedy decoding (deterministic)
  --best_of 5  # Beam search candidates
  --patience 2.0  # Early stopping patience
  --suppress_tokens ""  # Don't suppress any tokens
```

## Troubleshooting

### "No module named 'whisper'"

```bash
pip install openai-whisper
# NOT 'pip install whisper' (different package!)
```

### CUDA out of memory

```bash
# Use smaller model
whisper input.mp3 --model medium --language zh

# Or use CPU
whisper input.mp3 --model large-v3 --language zh --device cpu

# Or split audio
ffmpeg -i input.mp3 -f segment -segment_time 600 -c copy chunk_%03d.mp3
```

### Wrong language detected

```bash
# Force language
whisper input.mp3 --model large-v3-turbo --language zh

# Or add initial prompt in target language
whisper input.mp3 --model large-v3-turbo --language zh \
  --initial_prompt "以下是中文课程讲解。"
```

### Slow on CPU

```bash
# Use faster-whisper with int8 quantization
pip install faster-whisper
python3 -c "
from faster_whisper import WhisperModel
model = WhisperModel('large-v3', device='cpu', compute_type='int8')
"

# Or use base model for draft
whisper input.mp3 --model base --language zh
```

### Bilibili audio extraction fails

```bash
# Use cookies
yt-dlp --cookies-from-browser firefox \
  -f bestaudio -x --audio-format mp3 \
  "https://www.bilibili.com/video/BVxxxxx"

# Or manually download audio via browser extension, then transcribe
```

## Environment Variables

| Variable | Purpose | Example |
|----------|---------|---------|
| `OPENAI_API_KEY` | Whisper API key | `sk-xxxxx` |
| `LLM_BASE` | Custom API endpoint | `http://127.0.0.1:8000/v1` |
| `LLM_KEY` | Custom API key | `sk-xxxxx` |
| `WHISPER_MODEL_DIR` | Model cache location | `~/.cache/whisper` |
| `PYTORCH_ENABLE_MPS_FALLBACK` | Enable MPS on Apple Silicon | `1` |

## Performance Benchmarks

On Apple M2 Pro:
- `large-v3-turbo`: ~0.3x RT (3 hours audio → ~1 hour processing)
- `large-v3`: ~0.5x RT (3 hours audio → ~1.5 hours processing)
- `medium`: ~1.5x RT (3 hours audio → ~2 hours processing)

On NVIDIA RTX 4090 (faster-whisper):
- `large-v3`: ~5x RT (3 hours audio → ~36 min processing)
- `large-v3-turbo`: ~8x RT (3 hours audio → ~22 min processing)

On Intel i7 (CPU only):
- `large-v3-turbo`: ~2x RT (3 hours audio → ~6 hours processing)
- `medium`: ~4x RT (3 hours audio → ~12 hours processing)

Recommendation: For regular use, consider `faster-whisper` with any available GPU, or run transcription overnight on CPU.
