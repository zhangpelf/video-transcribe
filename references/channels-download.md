# 视频号（WeChat Channels）视频提取方法

> 来源：2026-08-01 实战（链接 `weixin.qq.com/sph/A6BGu9UidV` → B站 `BV1p7GN6JEsU`）
> 用途：视频号分享链接 → 拿到本地视频文件 → 接入 video-transcribe 流水线转写
> 前置依赖：`yt-dlp`（~/.local/bin）、`browser_cookie3`（用 `~/.local/bin/python3.11`）、`ffmpeg`、`whisper`

---

## 核心结论（先看这个）

**视频号视频基本都会在 B站同步发布**（标题/时长/作者一致）。最优路径不是硬啃视频号，而是：

```
视频号链接 → 拿元数据（标题/作者）→ B站搜索定位 BV 号 → yt-dlp + B站cookie 下载 → 流水线转写
```

视频号侧两条路已验证走不通（**别再浪费时间**）：
1. **匿名 web API 拿不到视频地址**：`POST https://channels.weixin.qq.com/finder-preview/api/feed/get_feed_info` 能返回作者/标题/封面/场景信息，但 **sph 网页预览页设计上就不播放视频**（前端代码在 sph 页跳过 initVideoSource，只显示封面+二维码），因此响应里永远没有 `h264VideoInfo/h265VideoInfo.videoUrl`。
2. **微信桌面缓存**：视频必须在桌面端**播放过**才会进缓存（`~/Library/Containers/com.tencent.xinWeChat/Data/Documents/xwechat_files/<wxid>/cache/YYYY-MM/Sns/Video/`，mp4+tmp 对）。没看过就没有。微信 4.x 数据在 `xwechat_files/<wxid>/` 下。

---

## 完整步骤

### 1. 从视频号分享链接拿元数据

```bash
curl -s -X POST "https://channels.weixin.qq.com/finder-preview/api/feed/get_feed_info" \
  -A "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36" \
  -H "Referer: https://channels.weixin.qq.com/finder-preview/pages/sph?id=<SHORT_ID>" \
  -H "Origin: https://channels.weixin.qq.com" \
  -H "Content-Type: application/json" \
  --data '{"baseReq":{"generalToken":""},"shortUri":"<SHORT_ID>"}'
```

- `<SHORT_ID>` = 分享链接 `weixin.qq.com/sph/<SHORT_ID>` 里的短码（如 `A6BGu9UidV`）。分享链接会自动 302 重定向到 `channels.weixin.qq.com/finder-preview/pages/sph?id=<SHORT_ID>`。
- 响应里取：`data.feedInfo.description`（标题+话题）、`data.authorInfo.nickname`（作者）、`data.feedInfo.coverUrl`、`data.sceneInfo.dynamicExportId`。
- 不需要登录态，直接可调。此接口已逆向自页面 JS（`finder-preview/res/assets/` 下的 `merlin.*.js` → `getFeedInfo`，baseURL `/finder-preview/api`）。

### 2. B站搜索定位 BV 号

用标题关键词搜 B站（带 cookie 更稳）：

```bash
curl -s "https://api.bilibili.com/x/web-interface/search/type?search_type=video&keyword=<URL编码关键词>" \
  -A "Mozilla/5.0 ..." -H "Referer: https://search.bilibili.com/" \
  -b /tmp/opencode/bili_cookies.txt
```

比对标题 + 时长（视频号时长 vs B站 duration）确认是同一视频。也可以直接搜作者账号名（B站「傅盛」账号空间列出视频）。

### 3. 提取 B站 cookie（alimu 方法，与下载阿里木江课程同源）

```python
# bili_cookies.py —— 输出 yt-dlp 兼容 Netscape 格式
import browser_cookie3
cj = browser_cookie3.chrome(domain_name=".bilibili.com")
with open("/tmp/opencode/bili_cookies.txt", "w") as f:
    f.write("# Netscape HTTP Cookie File\n\n")
    for c in cj:
        f.write(f"{c.domain}\t{'TRUE' if c.domain.startswith('.') else 'FALSE'}\t{c.path or '/'}\t{'TRUE' if c.secure else 'FALSE'}\t{c.expires or 0}\t{c.name}\t{c.value}\n")
```

**必须用** `~/.local/bin/python3.11` 跑（只有这个解释器装了 browser_cookie3）：
`~/.local/bin/python3.11 bili_cookies.py`
成功标志：输出含 `SESSDATA`、`bili_jct`、`DedeUserID`。

### 4. yt-dlp 下载

```bash
~/.local/bin/yt-dlp \
  --cookies /tmp/opencode/bili_cookies.txt \
  -f "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best" \
  -o "<输出路径>/%(id)s.%(ext)s" \
  "https://www.bilibili.com/video/<BV号>"
```

非大会员账号拿不到 1080P 高码率，会自动降级，够用。

### 5. 接入 video-transcribe 流水线

```bash
# 抽音频（16k mono，whisper 最优输入）
ffmpeg -y -i <视频>.mp4 -ar 16000 -ac 1 audio/pXX.wav

# 转写（⚠️ --output_format 是单值参数，只能传一个；要 srt 和 txt 就分两次跑或传 all）
whisper audio/pXX.wav --model large-v3-turbo --language zh --output_format srt --output_dir audio/
whisper audio/pXX.wav --model large-v3-turbo --language zh --output_format txt  --output_dir audio/

# 清理成带时间戳的整理稿
python3 clean_transcripts.py pXX   # → transcripts/pXX.md
```

`large-v3-turbo` 中文质量最好且本机已缓存；`medium` 未缓存（会触发下载，没必要）。

---

## 备选路径（B站找不到同款时）

| 方案 | 说明 | 成本 |
|------|------|------|
| PC 微信代理工具 | 如 `ltaoo/wx_channels_download`、`nobiyou/wx_channel`（Go+WebSocket，本地 2025/2026 端口）。注入/挂钩 PC 微信客户端拿完整 feed（含 `media.url` + `urlToken` + **`decodeKey`**）。视频文件**加密**，需用解密工具（`Evil0ctal/WeChat-Channels-Video-File-Decryption`）。Windows 支持最好，macOS 需确认 | 免费但要装工具、要登录 PC 微信 |
| 微信桌面播放后抓缓存 | 让视频在桌面端播放一次 → `cache/YYYY-MM/Sns/Video/` 出现 mp4（非加密，可直接用）。可尝试 `weixin://biz/finder/openFinderFeed/<encodeURIComponent(exportId=...&actionType=0&commentScene=39&entryScene=64&entryCardType=48&requestScene=0)>` 深链唤起，但 macOS `open` 对 weixin:// 返回 -1712（LaunchServices 不响应），成功率低 | 免费、需用户配合播放 |
| 付费解析 API | Apify「WeChat Channels Video Downloader」、JustOneAPI 等，传分享链接返回 CDN 直链 | 要 token/付费 |

---

## 关键坑备忘

1. `get_feed_info` 每次调用返回**新的** `dynamicExportId`（~24h 过期），深链/后续请求要用同一次响应的值。
2. 匿名 `web/pages/feed?eid=...` 页面返回 `{"errCode":10012,"errMsg":"Illegal request"}` —— 需要登录会话，别试。
3. `--output_format srt --output_format txt` 连传会被 argparse 覆盖成最后一个，只出 txt。
4. B站视频元数据 `Packed by Bilibili XCoder`（ffprobe 可查）是识别"B站来源"的指纹，可用于追溯历史文件来源。
