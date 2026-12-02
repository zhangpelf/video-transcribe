<div align="center">
  <h1>🎬 Video Transcribe — 视频/音频转录成可搜索学习站</h1>
  <p><strong>把长视频、播客与网课一键变成带时间戳、可全文检索的 HTML 学习站与结构化知识卡片</strong></p>

  <p>
    <a href="https://skillhub.cn/skills/user_7e6ec712/video-transcribe"><img src="https://img.shields.io/badge/SkillHub-178%2B%20Downloads-orange?style=flat-square" alt="SkillHub Downloads"></a>
    <a href="https://skillhub.cn/skills/user_7e6ec712/video-transcribe"><img src="https://img.shields.io/badge/TRACE%20Score-4.5%20%2F%205.0-brightgreen?style=flat-square" alt="TRACE Score"></a>
    <img src="https://img.shields.io/badge/License-MIT-blue?style=flat-square" alt="License">
    <img src="https://img.shields.io/badge/Agent-Claude%20Code%20%7C%20Codex%20%7C%20OpenCode-purple?style=flat-square" alt="Agent Compatible">
  </p>

  <p>
    <a href="https://skillhub.cn/skills/user_7e6ec712/video-transcribe"><strong>👉 SkillHub 一键安装页</strong></a> ·
    <a href="#-快速开始">快速开始</a> ·
    <a href="#-四步流水线">工作流原理</a> ·
    <a href="#-多平台取源支持">取源指南</a>
  </p>
</div>

---

## ✨ 为什么做这个 Skill？

收藏夹里躺了几十小时网课、播客和会议录屏，却因为"进度条太难翻、重点找不到"而永远吃灰。

**`video-transcribe`** 是一个面向 Claude Code / Codex / OpenCode 的 Agent Skill：它不只做语音转文字，而是打通 **取源 → Whisper 转录 → 确定性正则清洗 → AI 深度提炼 → 可点击跳转的 HTML 学习站** 全链路，真正把视频变成可检索、可复盘的个人知识资产。

> 💡 **社区表现**：已在 [SkillHub](https://skillhub.cn/skills/user_7e6ec712/video-transcribe) 获得 **178+ 次安装下载**，TRACE 综合评分 **4.5 / 5.0（优秀）**。

---

## 🔄 四步流水线

```text
输入 (本地音视频 / YouTube / B站 / 微信视频号)
  │
  ▼ Step 1: 字幕提取 / Whisper 转录
  │  优先复用已有 CC 字幕；无字幕则调用本地 Whisper (large-v3-turbo) 或 API
  ▼ Step 2: 确定性文本清洗 (scripts/clean_transcripts.py)
  │  去除口水词/语气词 → 语义分段 → 静默切分话题 → 注入时间戳锚点 <a id="t{sec}">
  ▼ Step 3: AI 结构化提炼
  │  章节目录、核心要点、专业术语表、Q&A 问答对、行动清单
  ▼ Step 4: 交付物构建 (scripts/build_site.py)
     ├─ Option A: 无依赖响应式 HTML 学习站（全局搜索 + 音频同步 + 点击时间戳跳转）
     ├─ Option B: 单文件 Markdown 完整讲义（带目录）
     └─ Option C: 学术/研报排版单文件 HTML
```

---

## 🚀 快速开始

### 方式一：通过 SkillHub 安装（推荐）
访问 [SkillHub 详情页](https://skillhub.cn/skills/user_7e6ec712/video-transcribe) 一键安装到你的 AI 编程工具。

### 方式二：手动安装到本地 Skills 目录
```bash
git clone https://github.com/zhangpelf/video-transcribe.git ~/.agents/skills/video-transcribe
```

### 对话触发示例
安装后，直接对你的 AI Agent 说：
- `帮我把这个 B站视频转录并生成学习站：<URL>`
- `把这个本地录屏 mp4 转成带时间戳的重点总结`
- `Transcribe this YouTube lecture and build a searchable HTML study site`

### 独立运行核心脚本
```bash
# 1. 清洗 Whisper SRT 字幕为带时间戳锚点的 Markdown
python3 scripts/clean_transcripts.py \
  --srt input.srt \
  --fillers zh \
  --output cleaned.md

# 2. 将多节课程转录稿与音频构建为可搜索 HTML 学习站
python3 scripts/build_site.py \
  --input-dir transcripts/ \
  --audio-dir audio/ \
  --output-dir study_site/ \
  --title "课程学习站"
```

---

## 🌐 多平台取源支持

| 来源 | 推荐路径 | 说明 |
|---|---|---|
| **本地音视频** (`mp3/mp4/m4a`) | 本地 Whisper (`large-v3-turbo`) | 零 API Key、完全离线隐私保护 |
| **YouTube** | `yt-dlp --write-subs` / `bestaudio` | 有 CC 字幕直接提取，跳过转录 |
| **Bilibili (B站)** | `yt-dlp` + Cookies | 详见 `references/whisper-guide.md` |
| **微信视频号** | 视频号 → B站/音频提取链路 | 详见 `references/channels-download.md` |

---

## 📂 目录结构

```text
video-transcribe/
├── SKILL.md                  # Agent Skill 核心工作流指令
├── scripts/
│   ├── clean_transcripts.py  # 确定性正则清洗 + 段落合并 + 时间戳锚点注入
│   └── build_site.py         # 零外部依赖 HTML 学习站生成器
├── references/
│   ├── pipeline.md           # 端到端链路参考
│   ├── whisper-guide.md      # 本地 Whisper / API / B站取源详解
│   └── channels-download.md  # 微信视频号下载参考
└── LICENSE                   # MIT License
```

---

## 🤝 交流与支持

如果这个 Skill 帮你的网课或播客笔记效率翻倍，欢迎：
1. 在右上角点一个 **⭐ Star** 支持开源持续维护；
2. 在 [SkillHub](https://skillhub.cn/skills/user_7e6ec712/video-transcribe) 收藏并分享给需要整理学习资料的朋友；
3. 查看作者更多开源项目 👉 [github.com/zhangpelf](https://github.com/zhangpelf) · [SkillHub 主页](https://skillhub.cn/user/user_7e6ec712)
