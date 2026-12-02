#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Clean whisper transcripts: remove fillers, group into paragraphs, add timestamps.
Deterministic regex-based cleanup (no LLM needed) for speed and reliability.

Usage:
  python3 clean_transcripts.py --srt input.srt --output output.md [--lang zh|en]
  python3 clean_transcripts.py --srt input.srt --txt input.txt --output output.md [--lang zh|en]
"""
import os, re, sys, argparse
from pathlib import Path


# ── Filler patterns by language ──
FILLERS = {
    "zh": [
        # hesitation / thinking
        r"呃+", r"嗯+", r"啊+", r"哎+", r"额+", r"哦+", r"噢+", r"唉+",
        # discourse markers (filler usage)
        r"就是说", r"就是", r"对吧", r"对不对", r"对对对",
        r"好吧", r"是吧", r"是不是", r"对吧对吧",
        r"然后然后", r"那么那么", r"所以说",
        r"反正就是", r"其实的话", r"这个的话",
        r"一般来说的话", r"怎么说呢", r"怎么说吧",
        r"大家都知道", r"我们知道", r"大家知道",
        r"你想想", r"你想一想", r"你可以想",
        # sentence-boundary fillers
        r"[，,]\s*(?:对吧|是吧|是不是|对不对|好吧|对吧对吧)\s*[。？！,.]",
        r"[，,]\s*(?:然后|那么|所以)\s*(?:的话)?\s*[。？！,.]",
    ],
    "en": [
        # common English fillers
        r"\buh+\b", r"\bum+\b", r"\bah+\b", r"\ber+\b",
        r"\byou know\b", r"\blike\b", r"\bso\b", r"\bwell\b",
        r"\bI mean\b", r"\bbasically\b", r"\bactually\b",
        r"\bright\b", r"\bokay\b", r"\bok\b",
        # repeated connectors
        r"\band and\b", r"\bso so\b", r"\bthen then\b",
    ],
}


def get_filler_re(lang: str):
    patterns = FILLERS.get(lang, FILLERS["en"])
    return re.compile("|".join(patterns), re.IGNORECASE if lang == "en" else 0)


def clean_line(text: str, filler_re) -> str:
    """Clean a single line of spoken text."""
    t = text.strip()
    if not t:
        return ""

    # 1. Remove verbal fillers (iterate until stable)
    prev = ""
    while prev != t:
        prev = t
        t = filler_re.sub("", t)

    # 2. Collapse multiple punctuation
    t = re.sub(r"[，,]{2,}", "，", t)
    t = re.sub(r"[。.]{2,}", "。", t)
    t = re.sub(r"[、]{2,}", "、", t)
    if "en" in str(sys.argv):  # rough lang detection fallback
        t = re.sub(r"[,.]{2,}", ",", t)
        t = re.sub(r"[.]{2,}", ".", t)

    # 3. Remove leading/trailing punctuation artifacts
    t = re.sub(r"^[，,、。.，,. ]+", "", t)
    t = re.sub(r"[，,、。.，,. ]+$", "", t)

    # 4. Normalize whitespace
    t = re.sub(r"\s+", " ", t).strip()

    return t


def read_srt(path: str) -> list:
    """Read SRT file and return list of (start_sec, end_sec, text)."""
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        raw = f.read()
    blocks = re.split(r"\n\s*\n", raw.strip())
    out = []
    for b in blocks:
        lines = b.splitlines()
        if len(lines) < 3:
            continue
        ts_idx = None
        for i, ln in enumerate(lines):
            if "-->" in ln:
                ts_idx = i
                break
        if ts_idx is None:
            continue
        m = re.match(
            r"(\d{2}):(\d{2}):(\d{2}),(\d{3})\s*-->\s*(\d{2}):(\d{2}):(\d{2}),(\d{3})",
            lines[ts_idx],
        )
        if not m:
            continue
        def to_sec(a, b, c, d):
            return int(a) * 3600 + int(b) * 60 + int(c) + int(d) / 1000
        start = to_sec(*m.groups()[:4])
        end = to_sec(*m.groups()[4:])
        text = " ".join(lines[ts_idx + 1 :]).strip()
        if text:
            out.append((start, end, text))
    return out


def fmt_ts(sec: float) -> str:
    """Format seconds to HH:MM:SS."""
    sec = int(sec)
    return f"{sec // 3600:02d}:{(sec % 3600) // 60:02d}:{sec % 60:02d}"


def detect_lang(text: str) -> str:
    """Heuristic language detection from text sample."""
    if not text:
        return "en"
    # Count Chinese characters
    chinese_chars = len(re.findall(r"[一-鿿]", text))
    total_chars = len(re.sub(r"\s", "", text))
    if total_chars == 0:
        return "en"
    ratio = chinese_chars / total_chars
    return "zh" if ratio > 0.3 else "en"


def detect_topic_break(prev_text: str, curr_text: str, gap: float, lang: str) -> bool:
    """Heuristic: should we insert a paragraph break here?"""
    # Long silence gap suggests topic transition
    if gap > 3.0:
        return True

    if lang == "zh":
        topic_starts = [
            r"^第[一二三四五六七八九十百千万\d]+[节讲章课]",
            r"^(?:接下来|下面|然后我们|咱们再)",
            r"^(?:好[，,]?那|行[，,]?那)",
            r"^(?:首先|其次|最后|第一|第二|第三|第四|第五)",
            r"^(?:我们来看|我们说说|我们讲讲|我们聊聊)",
            r"^(?:大家注意|注意看|记住)",
        ]
    else:
        topic_starts = [
            r"^(?:Chapter|Section|Part)\s+\d+",
            r"^(?:Now\s+let's|Next\s+we|Let's\s+move\s+on)",
            r"^(?:First|Second|Third|Fourth|Finally)",
            r"^(?:So\s+now|Alright\s+so|Okay\s+so)",
            r"^(?:Let's\s+look\s+at|Let's\s+talk\s+about)",
        ]

    for pat in topic_starts:
        if re.match(pat, curr_text, re.IGNORECASE if lang == "en" else 0):
            return True
    return False


def segment_to_paragraphs(segments: list, lang: str) -> list:
    """Group SRT segments into logical paragraphs."""
    if not segments:
        return []
    paragraphs = []
    current_para = [segments[0]]
    for i in range(1, len(segments)):
        prev_end = segments[i - 1][1]
        curr_start = segments[i][0]
        gap = curr_start - prev_end
        prev_text = segments[i - 1][2]
        curr_text = segments[i][2]
        if detect_topic_break(prev_text, curr_text, gap, lang):
            paragraphs.append(current_para)
            current_para = [segments[i]]
        else:
            current_para.append(segments[i])
    if current_para:
        paragraphs.append(current_para)
    return paragraphs


def guess_topic(segs: list, lang: str) -> str:
    """Extract a short topic label from the first segment."""
    if not segs:
        return "Untitled"
    first = segs[0][2]

    if lang == "zh":
        patterns = [
            (r"第[一二三四五六七八九十百千万\d]+[节讲章课](?:\s*[:：]?\s*(.+))", 1),
            (r"(?:我们(?:今天|这节课|这一讲|这堂课)(?:来|讲|聊|看|学)(?:一下|一说)?\s*(.{2,20}))", 1),
            (r"(?:接下来|下面)\s*(?:我们)?\s*(?:来讲|来说|来看|聊一聊|说说)\s*(.{2,20})", 1),
        ]
    else:
        patterns = [
            (r"(?:Today\s+we['']?ll|In\s+this\s+lesson|This\s+lecture)\s*(.{2,40})", 1),
            (r"(?:Let['']?s\s+talk\s+about|Let['']?s\s+discuss)\s*(.{2,40})", 1),
        ]

    for pat, grp in patterns:
        m = re.search(pat, first, re.IGNORECASE if lang == "en" else 0)
        if m:
            topic = m.group(grp).strip().rstrip("。，,.；;")
            if (lang == "zh" and 2 <= len(topic) <= 30) or (lang == "en" and 2 <= len(topic) <= 60):
                return topic

    # Fallback: first 15 chars cleaned
    short = re.sub(r"[，,。.、！!？?,.;；]", "", first)[:20]
    return short + "…" if len(short) == 20 else short or "Untitled"


def process(srt_path: str, txt_path: str | None, output_path: str, lang: str | None = None):
    """Main processing function."""
    if not os.path.exists(srt_path):
        print(f"Error: SRT file not found: {srt_path}")
        sys.exit(1)

    # Detect language from first few segments if not specified
    segments = read_srt(srt_path)
    if not lang:
        sample_text = " ".join(s[2] for s in segments[:20])
        lang = detect_lang(sample_text)
        print(f"Detected language: {lang}")

    filler_re = get_filler_re(lang)

    # Group into paragraphs
    paragraphs = segment_to_paragraphs(segments, lang)

    # Build markdown output
    title = guess_topic(paragraphs[0] if paragraphs else [], lang)
    md_lines = [f"# {title}", ""]

    for para_segs in paragraphs:
        start_ts = fmt_ts(para_segs[0][0])
        end_ts = fmt_ts(para_segs[-1][1])

        cleaned_parts = []
        for _, _, text in para_segs:
            c = clean_line(text, filler_re)
            if c:
                cleaned_parts.append(c)

        if not cleaned_parts:
            continue

        para_text = " ".join(cleaned_parts) if lang == "en" else "".join(cleaned_parts)

        # Timestamp anchor for click-to-seek
        md_lines.append(f'<a id="t{int(para_segs[0][0])}"></a>')
        md_lines.append(f"**[{start_ts}]** {para_text}")
        md_lines.append("")

    output = "\n".join(md_lines)
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(output)

    print(f"Done: {len(paragraphs)} paragraphs → {os.path.getsize(output_path) // 1024}KB")
    return output_path


def main():
    ap = argparse.ArgumentParser(description="Clean whisper transcripts into structured Markdown")
    ap.add_argument("--srt", required=True, help="Input SRT file path")
    ap.add_argument("--txt", help="Optional raw text file (fallback if no SRT)")
    ap.add_argument("--output", "-o", required=True, help="Output Markdown path")
    ap.add_argument("--lang", choices=["zh", "en"], help="Language (auto-detect if omitted)")
    args = ap.parse_args()

    process(args.srt, args.txt, args.output, args.lang)


if __name__ == "__main__":
    main()
