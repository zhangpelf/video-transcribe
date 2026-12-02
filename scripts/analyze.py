#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI-powered content analysis for transcripts.
Extracts key points, chapters, vocabulary, and Q&A from cleaned markdown.

Usage:
  python3 analyze.py --input transcript.md --output analysis.md [--model gpt-4o]

Note: This script requires an OpenAI-compatible API key.
Set OPENAI_API_KEY or configure LLM_BASE / LLM_KEY env vars.
"""
import os, sys, re, json, argparse
from pathlib import Path


def get_client():
    """Initialize OpenAI-compatible client from environment."""
    try:
        from openai import OpenAI
    except ImportError:
        print("Error: openai package not installed. Run: pip install openai")
        sys.exit(1)

    base = os.environ.get("LLM_BASE", "https://api.openai.com/v1")
    key = os.environ.get("OPENAI_API_KEY") or os.environ.get("LLM_KEY")
    if not key:
        print("Error: No API key found. Set OPENAI_API_KEY or LLM_KEY.")
        sys.exit(1)

    return OpenAI(base_url=base, api_key=key)


def split_chunks(text: str, max_chars: int = 12000) -> list:
    """Split transcript into roughly equal chunks at paragraph boundaries."""
    paragraphs = text.split("\n\n")
    chunks = []
    current = []
    current_len = 0
    for para in paragraphs:
        para_len = len(para)
        if current_len + para_len > max_chars and current:
            chunks.append("\n\n".join(current))
            current = [para]
            current_len = para_len
        else:
            current.append(para)
            current_len += para_len
    if current:
        chunks.append("\n\n".join(current))
    return chunks


def analyze_chunk(client, chunk: str, model: str, lang: str) -> dict:
    """Send a chunk to LLM for analysis."""
    if lang == "zh":
        system_prompt = """你是一个专业的视频内容分析助手。请分析提供的转录文本，提取结构化信息。

输出JSON格式：
{
  "chapters": [
    {"title": "章节标题", "start_time": "HH:MM:SS", "summary": "50字摘要"}
  ],
  "key_points": [
    {"point": "核心要点", "timestamp": "HH:MM:SS", "category": "概念/方法/案例/提醒"}
  ],
  "terms": [
    {"term": "术语/成语/关键词", "definition": "定义或解释"}
  ],
  "qa_pairs": [
    {"question": "问题", "answer": "答案"}
  ]
}"""
    else:
        system_prompt = """You are a professional video content analyst. Extract structured information from the transcript.

Output JSON format:
{
  "chapters": [
    {"title": "Chapter title", "start_time": "HH:MM:SS", "summary": "50-word summary"}
  ],
  "key_points": [
    {"point": "Key insight", "timestamp": "HH:MM:SS", "category": "concept/method/example/warning"}
  ],
  "terms": [
    {"term": "Key term", "definition": "Definition or explanation"}
  ],
  "qa_pairs": [
    {"question": "Question", "answer": "Answer"}
  ]
}"""

    try:
        resp = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Analyze this transcript:\n\n{chunk}"},
            ],
            temperature=0.3,
            max_tokens=4000,
        )
        content = resp.choices[0].message.content
        # Extract JSON from markdown code block if present
        json_match = re.search(r"```json\n(.+?)\n```", content, re.DOTALL)
        if json_match:
            content = json_match.group(1)
        return json.loads(content)
    except Exception as e:
        print(f"  Chunk analysis failed: {e}")
        return {}


def merge_analyses(analyses: list) -> dict:
    """Merge multiple chunk analyses into one coherent report."""
    merged = {"chapters": [], "key_points": [], "terms": [], "qa_pairs": []}
    seen_terms = set()
    seen_qa = set()

    for a in analyses:
        if not a:
            continue
        merged["chapters"].extend(a.get("chapters", []))
        merged["key_points"].extend(a.get("key_points", []))

        for t in a.get("terms", []):
            term_key = t.get("term", "").lower()
            if term_key and term_key not in seen_terms:
                seen_terms.add(term_key)
                merged["terms"].append(t)

        for q in a.get("qa_pairs", []):
            qa_key = (q.get("question", "").lower(), q.get("answer", "").lower())
            if qa_key not in seen_qa:
                seen_qa.add(qa_key)
                merged["qa_pairs"].append(q)

    # Deduplicate chapters by title
    seen_chapters = set()
    unique_chapters = []
    for c in merged["chapters"]:
        key = c.get("title", "").lower()
        if key and key not in seen_chapters:
            seen_chapters.add(key)
            unique_chapters.append(c)
    merged["chapters"] = unique_chapters

    return merged


def format_report(analysis: dict, title: str, lang: str) -> str:
    """Format analysis as Markdown report."""
    lines = [f"# {title} — 内容分析", ""]

    # Chapters
    if analysis.get("chapters"):
        lines.append("## 章节大纲")
        for c in analysis["chapters"]:
            ts = c.get("start_time", "")
            title_c = c.get("title", "")
            summary = c.get("summary", "")
            lines.append(f"- **{ts}** {title_c}")
            if summary:
                lines.append(f"  > {summary}")
        lines.append("")

    # Key Points
    if analysis.get("key_points"):
        lines.append("## 核心要点")
        # Group by category
        by_cat = {}
        for kp in analysis["key_points"]:
            cat = kp.get("category", "其他")
            by_cat.setdefault(cat, []).append(kp)
        for cat, items in by_cat.items():
            lines.append(f"### {cat}")
            for kp in items:
                ts = kp.get("timestamp", "")
                point = kp.get("point", "")
                lines.append(f"- {'**[' + ts + ']** ' if ts else ''}{point}")
            lines.append("")

    # Terms
    if analysis.get("terms"):
        lines.append("## 术语表")
        lines.append("")
        lines.append("| 术语 | 定义 |")
        lines.append("|------|------|")
        for t in analysis["terms"]:
            term = t.get("term", "").replace("|", "\\|")
            definition = t.get("definition", "").replace("|", "\\|")
            lines.append(f"| {term} | {definition} |")
        lines.append("")

    # Q&A
    if analysis.get("qa_pairs"):
        lines.append("## 问答精选")
        for i, q in enumerate(analysis["qa_pairs"], 1):
            question = q.get("question", "")
            answer = q.get("answer", "")
            lines.append(f"### Q{i}: {question}")
            lines.append(f"**A:** {answer}")
            lines.append("")

    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description="AI analysis of transcript content")
    ap.add_argument("--input", "-i", required=True, help="Input Markdown transcript")
    ap.add_argument("--output", "-o", required=True, help="Output analysis Markdown")
    ap.add_argument("--model", default="gpt-4o", help="LLM model name")
    ap.add_argument("--lang", choices=["zh", "en"], help="Language (auto-detect if omitted)")
    args = ap.parse_args()

    if not os.path.exists(args.input):
        print(f"Error: Input file not found: {args.input}")
        sys.exit(1)

    # Read transcript
    with open(args.input, encoding="utf-8") as f:
        text = f.read()

    # Detect language
    lang = args.lang
    if not lang:
        chinese_chars = len(re.findall(r"[一-鿿]", text))
        total = len(re.sub(r"\s", "", text))
        lang = "zh" if total > 0 and chinese_chars / total > 0.3 else "en"
        print(f"Detected language: {lang}")

    # Split into chunks
    chunks = split_chunks(text)
    print(f"Split into {len(chunks)} chunks for analysis")

    # Analyze each chunk
    client = get_client()
    analyses = []
    for i, chunk in enumerate(chunks, 1):
        print(f"  Analyzing chunk {i}/{len(chunks)}...", end="")
        a = analyze_chunk(client, chunk, args.model, lang)
        analyses.append(a)
        print(" done" if a else " failed")

    # Merge and format
    merged = merge_analyses(analyses)
    title = Path(args.input).stem.replace("_", " ")
    report = format_report(merged, title, lang)

    os.makedirs(os.path.dirname(args.output) or ".", exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(report)

    print(f"\nDone: {args.output}")
    print(f"  Chapters: {len(merged.get('chapters', []))}")
    print(f"  Key points: {len(merged.get('key_points', []))}")
    print(f"  Terms: {len(merged.get('terms', []))}")
    print(f"  Q&A: {len(merged.get('qa_pairs', []))}")


if __name__ == "__main__":
    main()
