#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Build a searchable static site from transcripts and optional audio files.
Generates index.html (TOC + global search) + per-lesson pages (audio + seek + search).

Usage:
  python3 build_site.py --input-dir ./transcripts --audio-dir ./audio --output-dir ./site \
    --title "Course Title" [--lessons lesson1.md:Title1 lesson2.md:Title2]
"""
import os, re, glob, html as html_lib, json, argparse
from pathlib import Path


def parse_args():
    ap = argparse.ArgumentParser(description="Build static site from transcripts")
    ap.add_argument("--input-dir", "-i", required=True, help="Directory containing .md transcript files")
    ap.add_argument("--audio-dir", "-a", help="Directory containing audio files (optional)")
    ap.add_argument("--output-dir", "-o", required=True, help="Output directory for HTML site")
    ap.add_argument("--title", "-t", default="Course", help="Site title")
    ap.add_argument("--lessons", nargs="*", help="Manual lesson mapping: file.md:Title (auto-detected if omitted)")
    ap.add_argument("--theme", default="light", choices=["light", "dark", "auto"], help="Color theme")
    return ap.parse_args()


def fmt_ts(sec):
    sec = int(sec)
    return f"{sec // 3600:02d}:{(sec % 3600) // 60:02d}:{sec % 60:02d}"


def extract_segments(md_path):
    """Extract timestamped segments from cleaned Markdown."""
    segments = []
    with open(md_path, encoding="utf-8") as f:
        content = f.read()

    # Pattern: <a id="t123"></a>\n**[HH:MM:SS]** text
    pattern = re.compile(
        r'<a id="t(\d+)"></a>\s*\*\*\[(\d{2}:\d{2}:\d{2})\]\*\*\s*(.+?)(?=\n(?:<a id="t\d+"></a>|\Z))',
        re.DOTALL,
    )
    for m in pattern.finditer(content):
        sec = int(m.group(1))
        ts = m.group(2)
        text = m.group(3).strip().replace("\n", " ")
        segments.append((sec, ts, text))

    # Fallback: simple **timestamp** text pattern
    if not segments:
        pattern2 = re.compile(r"\*\*\[(\d{2}:\d{2}:\d{2})\]\*\*\s*(.+?)(?=\n\*\*\[|$)", re.DOTALL)
        for m in pattern2.finditer(content):
            ts = m.group(1)
            sec = sum(int(x) * 60 ** i for i, x in enumerate(reversed(ts.split(":"))))
            text = m.group(2).strip().replace("\n", " ")
            segments.append((sec, ts, text))

    return segments


def detect_lessons(input_dir, audio_dir, manual_lessons):
    """Auto-detect or use manual lesson mapping."""
    if manual_lessons:
        lessons = []
        for mapping in manual_lessons:
            if ":" in mapping:
                file_part, title = mapping.split(":", 1)
            else:
                file_part = mapping
                title = Path(file_part).stem
            md_path = os.path.join(input_dir, file_part)
            base = Path(file_part).stem
            audio_rel = None
            if audio_dir:
                # Try to find matching audio
                for ext in [".mp3", ".m4a", ".mp4", ".wav", ".aac", ".ogg"]:
                    candidate = os.path.join(audio_dir, f"{base}{ext}")
                    if os.path.exists(candidate):
                        audio_rel = f"../audio/{base}{ext}"
                        break
            lessons.append({"id": base, "title": title, "md": md_path, "audio": audio_rel})
        return lessons

    # Auto-detect from .md files
    lessons = []
    md_files = sorted(glob.glob(os.path.join(input_dir, "*.md")))
    for md_path in md_files:
        base = Path(md_path).stem
        # Try to extract title from first H1
        title = base
        try:
            with open(md_path, encoding="utf-8") as f:
                first_line = f.readline().strip()
                if first_line.startswith("# "):
                    title = first_line[2:].strip()
        except:
            pass

        audio_rel = None
        if audio_dir:
            for ext in [".mp3", ".m4a", ".mp4", ".wav", ".aac", ".ogg"]:
                candidate = os.path.join(audio_dir, f"{base}{ext}")
                if os.path.exists(candidate):
                    audio_rel = f"../audio/{base}{ext}"
                    break

        lessons.append({"id": base, "title": title, "md": md_path, "audio": audio_rel})

    return lessons


def generate_lesson_page(lesson, theme, site_dir):
    """Generate a single lesson page."""
    segments = extract_segments(lesson["md"])

    # Build segments HTML
    segs_html = []
    for sec, ts, text in segments:
        esc = html_lib.escape(text)
        inner = f'<span class="ts">{ts}</span> {esc}'
        segs_html.append(
            f'<div class="seg" data-ts="{ts}" data-text="{esc}" '
            f'onclick="seek({sec})" data-html="{html_lib.escape(inner)}">'
            f'{inner}</div>'
        )

    # Audio player (if audio exists)
    audio_html = ""
    if lesson.get("audio"):
        audio_html = f'<audio id="a" controls preload="metadata" src="{lesson["audio"]}"></audio>'

    # Theme CSS
    themes = {
        "light": """:root{--bg:#f5f5f7;--card:#fff;--text:#1d1d1f;--muted:#86868b;--accent:#0071e3;--accent-soft:#eef5ff;--border:#d2d2d7}""",
        "dark": """:root{--bg:#1c1c1e;--card:#2c2c2e;--text:#f5f5f7;--muted:#8e8e93;--accent:#0a84ff;--accent-soft:#1c1c2e;--border:#38383a}""",
        "auto": """@media(prefers-color-scheme:dark){:root{--bg:#1c1c1e;--card:#2c2c2e;--text:#f5f5f7;--muted:#8e8e93;--accent:#0a84ff;--accent-soft:#1c1c2e;--border:#38383a}}@media(prefers-color-scheme:light){:root{--bg:#f5f5f7;--card:#fff;--text:#1d1d1f;--muted:#86868b;--accent:#0071e3;--accent-soft:#eef5ff;--border:#d2d2d7}}""",
    }

    page = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html_lib.escape(lesson["title"])}</title>
<style>
{themes.get(theme, themes["light"])}
*{{box-sizing:border-box}}
html{{scroll-behavior:smooth}}
body{{font-family:-apple-system,"PingFang SC","Microsoft YaHei",sans-serif;margin:0;background:var(--bg);color:var(--text);line-height:1.7}}
header{{position:sticky;top:0;background:var(--card);border-bottom:1px solid var(--border);padding:12px 16px;z-index:10;backdrop-filter:blur(12px)}}
h1{{font-size:18px;margin:0 0 8px}}
audio{{width:100%;margin-bottom:8px}}
#ctrl{{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-bottom:8px}}
#q{{flex:1;min-width:200px;padding:8px 12px;border:1px solid var(--border);border-radius:10px;font-size:14px;background:var(--card);color:var(--text)}}
button{{padding:6px 14px;border:1px solid var(--accent);background:var(--accent);color:#fff;border-radius:10px;cursor:pointer;font-size:14px}}
button.sec{{background:var(--card);color:var(--accent)}}
main{{max-width:820px;margin:0 auto;padding:16px}}
.seg{{padding:10px 12px;border-bottom:1px solid var(--border);line-height:1.7;cursor:pointer;border-radius:6px;transition:background .15s}}
.seg:hover{{background:var(--accent-soft)}}
.ts{{color:var(--accent);font-variant-numeric:tabular-nums;font-size:12px;margin-right:8px;font-weight:600;white-space:nowrap}}
.seg mark{{background:#ffe08a;color:#1d1d1f;border-radius:2px;padding:0 2px}}
.empty{{color:var(--muted);padding:20px;text-align:center}}
.back{{font-size:13px;color:var(--accent);text-decoration:none;display:inline-block;margin-bottom:8px}}
.back:hover{{text-decoration:underline}}
@media print{{header{{position:static}}audio{{display:none}}#ctrl{{display:none}}}}
</style></head>
<body>
<header>
  <a class="back" href="index.html">&larr; 返回目录</a>
  <h1>{html_lib.escape(lesson["title"])}</h1>
  {audio_html}
  <div id="ctrl">
    <input id="q" placeholder="搜索本节内容...">
    <button onclick="doSearch()">搜索</button>
    <button class="sec" onclick="clearSearch()">清除</button>
  </div>
</header>
<main id="list">
{chr(10).join(segs_html) if segs_html else '<div class="empty">暂无内容</div>'}
</main>
<script>
const audio=document.getElementById('a');
function seek(t){{if(audio){{audio.currentTime=t;audio.play();}}}}
function doSearch(){{
  const kw=document.getElementById('q').value.trim().toLowerCase();
  const segs=[...document.querySelectorAll('.seg')];
  let hit=0;
  const old=document.querySelector('.empty');if(old)old.remove();
  segs.forEach(s=>{{
    const raw=s.dataset.text||'';
    if(!kw){{s.style.display='';s.innerHTML=s.dataset.html;return;}}
    if(raw.toLowerCase().includes(kw)){{
      s.style.display='';hit++;
      const lower=raw.toLowerCase();
      let out='';let idx=0;
      while(true){{
        let p=lower.indexOf(kw,idx);if(p<0){{out+=raw.slice(idx);break;}}
        out+=raw.slice(idx,p)+'<mark>'+raw.slice(p,p+kw.length)+'</mark>';idx=p+kw.length;
      }}
      s.innerHTML='<span class=ts>'+s.dataset.ts+'</span>'+out;
    }}else{{s.style.display='none';}}
  }});
  if(kw){{
    document.getElementById('list').insertAdjacentHTML('afterbegin','<div class=empty>匹配 '+hit+' 段</div>');
  }}
}}
function clearSearch(){{document.getElementById('q').value='';doSearch();}}
</script>
</body></html>"""

    out_path = os.path.join(site_dir, f"lesson_{lesson['id']}.html")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(page)
    return out_path, len(segments)


def generate_index(lessons, site_dir, title, theme):
    """Generate index page with TOC and search."""
    themes = {
        "light": """:root{--bg:#f5f5f7;--card:#fff;--text:#1d1d1f;--muted:#86868b;--accent:#0071e3;--border:#d2d2d7}""",
        "dark": """:root{--bg:#1c1c1e;--card:#2c2c2e;--text:#f5f5f7;--muted:#8e8e93;--accent:#0a84ff;--border:#38383a}""",
        "auto": """@media(prefers-color-scheme:dark){:root{--bg:#1c1c1e;--card:#2c2c2e;--text:#f5f5f7;--muted:#8e8e93;--accent:#0a84ff;--border:#38383a}}@media(prefers-color-scheme:light){:root{--bg:#f5f5f7;--card:#fff;--text:#1d1d1f;--muted:#86868b;--accent:#0071e3;--border:#d2d2d7}}""",
    }

    # Extract preview text from each lesson
    cards = []
    for lesson in lessons:
        preview = ""
        try:
            with open(lesson["md"], encoding="utf-8") as f:
                content = f.read()
                # Remove markdown headings and anchors
                clean = re.sub(r"#+\s+", "", content)
                clean = re.sub(r'<a id="[^"]+"></a>', "", clean)
                clean = re.sub(r"\*\*\[\d{2}:\d{2}:\d{2}\]\*\*", "", clean)
                preview = clean[:2000].replace("\n", " ")
        except:
            pass

        audio_badge = "🎧" if lesson.get("audio") else ""
        cards.append(
            f'<a class="card" href="lesson_{lesson["id"]}.html" '
            f'data-title="{html_lib.escape(lesson["title"])}" data-text="{html_lib.escape(preview)}">'
            f'<h2>{html_lib.escape(lesson["title"])} {audio_badge}</h2>'
            f'<div class="meta">{lesson["id"]}</div></a>'
        )

    index = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html_lib.escape(title)}</title>
<style>
{themes.get(theme, themes["light"])}
*{{box-sizing:border-box}}
body{{font-family:-apple-system,"PingFang SC","Microsoft YaHei",sans-serif;margin:0;background:var(--bg);color:var(--text)}}
header{{position:sticky;top:0;background:var(--card);border-bottom:1px solid var(--border);padding:16px;z-index:10;backdrop-filter:blur(12px)}}
h1{{font-size:22px;margin:0 0 10px}}
#q{{width:100%;padding:10px 14px;border:1px solid var(--border);border-radius:10px;font-size:15px;background:var(--card);color:var(--text)}}
main{{max-width:820px;margin:0 auto;padding:16px}}
.card{{display:block;text-decoration:none;color:inherit;background:var(--card);border:1px solid var(--border);border-radius:12px;padding:16px;margin-bottom:12px;transition:.15s}}
.card:hover{{box-shadow:0 4px 16px rgba(0,0,0,.08);transform:translateY(-1px)}}
.card h2{{margin:0 0 4px;font-size:16px}}
.card .meta{{font-size:13px;color:var(--muted)}}
.empty{{color:var(--muted);text-align:center;padding:30px}}
@media print{{header{{position:static}}}}
</style></head>
<body>
<header>
  <h1>{html_lib.escape(title)}</h1>
  <input id="q" placeholder="搜索全部章节...">
</header>
<main id="list">
{chr(10).join(cards)}
</main>
<script>
const cards=[...document.querySelectorAll('.card')];
document.getElementById('q').addEventListener('input',e=>{{
  const kw=e.target.value.trim().toLowerCase();
  cards.forEach(c=>{{
    const t=(c.dataset.title+' '+c.dataset.text).toLowerCase();
    c.style.display=(!kw||t.includes(kw))?'':'none';
  }});
}});
</script>
</body></html>"""

    out_path = os.path.join(site_dir, "index.html")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(index)
    return out_path


def main():
    args = parse_args()

    os.makedirs(args.output_dir, exist_ok=True)

    # Detect lessons
    lessons = detect_lessons(args.input_dir, args.audio_dir, args.lessons)
    if not lessons:
        print("No lessons found. Check --input-dir path.")
        sys.exit(1)

    print(f"Found {len(lessons)} lessons:")
    for lesson in lessons:
        audio_flag = "[audio]" if lesson.get("audio") else ""
        print(f"  {lesson['id']}: {lesson['title']} {audio_flag}")

    # Generate lesson pages
    total_segments = 0
    for lesson in lessons:
        path, n = generate_lesson_page(lesson, args.theme, args.output_dir)
        total_segments += n
        print(f"  → {os.path.basename(path)} ({n} segments)")

    # Generate index
    index_path = generate_index(lessons, args.output_dir, args.title, args.theme)
    print(f"  → {os.path.basename(index_path)}")

    print(f"\nDone: {len(lessons)} lessons, {total_segments} total segments")
    print(f"Open: file://{os.path.abspath(args.output_dir)}/index.html")


if __name__ == "__main__":
    main()
