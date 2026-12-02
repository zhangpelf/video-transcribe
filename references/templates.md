# HTML Template Customization Guide

The `build_site.py` script generates self-contained HTML files with embedded CSS and JavaScript. This guide covers customization options.

## Default Templates

Two templates are embedded in `build_site.py`:

1. **Lesson page** (`LESSON_TPL`): Audio player + timestamped segments + per-lesson search
2. **Index page** (`INDEX_TPL`): TOC cards + global search across all lessons

## Theme System

Three built-in themes are available via `--theme`:

### Light Theme (default)

```css
:root {
  --bg: #f5f5f7;
  --card: #fff;
  --text: #1d1d1f;
  --muted: #86868b;
  --accent: #0071e3;
  --accent-soft: #eef5ff;
  --border: #d2d2d7;
}
```

Clean Apple-style light mode. Best for daytime reading.

### Dark Theme

```css
:root {
  --bg: #1c1c1e;
  --card: #2c2c2e;
  --text: #f5f5f7;
  --muted: #8e8e93;
  --accent: #0a84ff;
  --accent-soft: #1c1c2e;
  --border: #38383a;
}
```

Apple dark mode. Best for night reading.

### Auto Theme

Uses `@media (prefers-color-scheme: dark)` to match system preference.

## Customizing Colors

### Method 1: Edit `build_site.py`

Modify the `themes` dict in the script:

```python
themes = {
    "light": """:root{
      --bg: #fdf8f0;        /* warm cream background */
      --card: #ffffff;
      --text: #2c1810;      /* warm dark brown */
      --muted: #8b7a6b;
      --accent: #c9a961;    /* gold accent */
      --accent-soft: #f5ede0;
      --border: #d4c5b0;
    }""",
    # ...
}
```

### Method 2: Post-process with sed/regex

```bash
# Change accent color in all generated files
find site/ -name "*.html" -exec sed -i '' 's/#0071e3/#c9a961/g' {} +
```

### Method 3: Inject custom CSS

Add a `<style>` block after the generated one in the HTML file:

```html
<style>
  /* Override specific elements */
  .ts { color: #c9a961; }
  button { background: #c9a961; border-color: #c9a961; }
</style>
```

## Layout Customization

### Sticky Header Height

```css
header {
  padding: 12px 16px;  /* Increase for taller header */
}
```

### Content Width

```css
main {
  max-width: 820px;  /* Wider for desktop, narrower for focused reading */
}
```

### Segment Spacing

```css
.seg {
  padding: 10px 12px;  /* Increase for more breathing room */
  line-height: 1.7;    /* Increase for easier reading */
}
```

## Adding Features

### Table of Contents Sidebar

For a sidebar TOC (desktop only):

```html
<!-- Add inside <body>, before <header> -->
<nav id="toc-sidebar">
  <h3>目录</h3>
  <ul>
    <li><a href="#chapter-1">第一章</a></li>
    <!-- ... -->
  </ul>
</nav>

<style>
@media (min-width: 1200px) {
  #toc-sidebar {
    position: fixed;
    left: 20px;
    top: 80px;
    width: 200px;
    /* ... */
  }
  main { margin-left: 240px; }
}
</style>
```

### Dark Mode Toggle

Add a toggle button that switches CSS variables:

```html
<button onclick="toggleTheme()">🌙</button>

<script>
function toggleTheme() {
  const root = document.documentElement;
  const isDark = getComputedStyle(root).getPropertyValue('--bg').trim() === '#1c1c1e';
  if (isDark) {
    root.style.setProperty('--bg', '#f5f5f7');
    root.style.setProperty('--card', '#fff');
    // ... set all light variables
  } else {
    root.style.setProperty('--bg', '#1c1c1e');
    root.style.setProperty('--card', '#2c2c2e');
    // ... set all dark variables
  }
}
</script>
```

### Progress Bar

Show listening progress:

```html
<div id="progress-bar" style="height:3px;background:var(--border);position:fixed;top:0;left:0;right:0;z-index:20">
  <div id="progress-fill" style="height:100%;background:var(--accent);width:0%;transition:width .3s"></div>
</div>

<script>
audio.addEventListener('timeupdate', () => {
  const pct = (audio.currentTime / audio.duration) * 100;
  document.getElementById('progress-fill').style.width = pct + '%';
});
</script>
```

## Typography Customization

### Font Stack

Default: `-apple-system, "PingFang SC", "Microsoft YaHei", sans-serif`

For a more academic look:
```css
body {
  font-family: "Source Serif Pro", "Noto Serif SC", Georgia, serif;
}
```

For a more technical look:
```css
body {
  font-family: "SF Mono", "Fira Code", "PingFang SC", monospace;
  font-size: 15px;
}
```

### Responsive Font Sizes

Use `clamp()` for fluid typography:
```css
h1 { font-size: clamp(1.2rem, 3vw, 1.8rem); }
.seg { font-size: clamp(14px, 1.5vw, 16px); }
```

## Print Styles

The default template includes print optimization:

```css
@media print {
  header { position: static; }  /* Un-stick header */
  audio { display: none; }      /* Hide audio player */
  #ctrl { display: none; }     /* Hide search bar */
  .seg { page-break-inside: avoid; }  /* Prevent splitting segments */
}
```

To add page numbers:
```css
@media print {
  @page { margin: 20mm; }
  body { counter-reset: page; }
  .seg::after {
    content: counter(page);
    counter-increment: page;
    position: absolute;
    bottom: 10mm;
    right: 10mm;
  }
}
```

## Multi-Column Layout for Index

For courses with many lessons, use a grid instead of cards:

```css
#list {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 16px;
}
.card {
  margin-bottom: 0;
}
```

## Accessibility

Current accessibility features:
- Semantic HTML (`<header>`, `<main>`, `<nav>`)
- Color contrast ratios > 4.5:1
- Keyboard-accessible search
- Focus indicators on interactive elements

To improve further:
- Add `aria-label` to audio player
- Add `aria-live="polite"` to search results count
- Ensure all interactive elements have visible focus states

## External Dependencies

The generated HTML is **completely self-contained**:
- No external CSS files
- No external JS files
- No CDN dependencies
- No build step required

This means:
- Works offline after generation
- Fast loading (single file)
- Easy to archive or share
- No dependency update worries

## Export to PDF

For a rendered PDF version:

```bash
# Using wkhtmltopdf
wkhtmltopdf --enable-local-file-access site/lesson_p01.html lesson_p01.pdf

# Using Chrome headless
chrome --headless --print-to-pdf=lesson_p01.pdf site/lesson_p01.html

# Using Playwright (Python)
python3 -c "
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page()
    page.goto('file:///path/to/site/lesson_p01.html')
    page.pdf(path='lesson_p01.pdf')
    browser.close()
"
```

## Integration with render-html Skill

For a more polished, publication-quality output, pass the generated Markdown through the `render-html` skill:

```bash
# Generate academic-style HTML
python3 ~/.claude/skills/render-html/scripts/render_html.py \
  transcript.md \
  --template academic \
  --out transcript.html \
  --title "Course Title"

# Or industry-report style for business content
python3 ~/.claude/skills/render-html/scripts/render_html.py \
  transcript.md \
  --template industry-report \
  --out report.html \
  --title "Investment Report" \
  --eyebrow "Research"
```

The `build_site.py` template is optimized for **interactive study** (audio + search + timestamps), while `render-html` templates are optimized for **reading and printing** (better typography, TOC, print styling).
