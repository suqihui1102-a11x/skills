---
name: video-reader
description: 下载并多模态解析抖音、B 站、YouTube 视频（或本地视频），同时提取带时间戳的口播文稿与画面关键帧/网格图，供 Codex 和 Antigravity 统一“听口播 + 看画面”理解视频内容。当用户发送抖音/B 站/YouTube 视频链接或分享文案并要求看视频、总结、拆解分镜、提取口播或分析画面细节时使用。
---

# 跨平台视频阅读与理解（抖音 / B 站 / YouTube）

本 Skill 通过本地脚本将视频统一预处理为**口播文稿（`transcript.txt`）+ 画面网格图/关键帧（`frames/`）+ 本地 `.mp4`**，兼顾原生视频多模态模型（Antigravity / Gemini）与图文模型（Codex）。

## 使用步骤

以下 `skill_dir` 指包含本 `SKILL.md` 的实际目录。

### 1. 运行预处理脚本

直接把用户提供的 URL（或包含 `v.douyin.com` 链接的完整分享口令文本）传给 `process_video.py`：

```bash
python3 "$skill_dir/scripts/process_video.py" "<url_or_share_text>"
```

常用可选参数：
- `--out <dir>`：指定输出目录（默认 `/tmp/video_reader_<hash>`）
- `--max-frames 12`：最大抽取关键帧数（默认 12，每 6 帧拼成一张 3x2 网格图 `grid_01.jpg`）
- `--cookies-from-browser chrome`：遇到 B 站高清或抖音风控时传入浏览器 Cookie
- `--whisper-model small`：无原生字幕时本地 `faster-whisper` 模型大小（默认 `small`）

脚本会输出 JSON 摘要（并写入 `<out_dir>/summary.json`），包含：
- `title`、`duration_sec`、`platform`
- `video_path`：本地 `.mp4` 路径
- `transcript_path`：带 `[MM:SS]` 时间戳的口播文稿路径
- `grids`：拼好的 3x2 画面网格图路径列表
- `frames`：单帧图片路径列表

### 2. 读取“口播 + 画面”并分析

1. **先读口播**：读取 `transcript_path`（以及 `summary.json` 元信息），掌握视频完整语音内容与时间线。
2. **再看画面**：
   - **在 Antigravity（支持视频/图片多模态）中**：优先读取 `grids`（网格图）快速浏览全片画面；若需要细看动态动作、音频语气或视频内小字，直接用 `read_file` 查看 `video_path` 或对应的单帧 `frames/frame_XXX.jpg`。
   - **在 Codex 中**：读取 `grids`（`grid_01.jpg` 等）查看画面演进；若某段画面有代码、PPT、商品细节需要放大看清，按时间顺序定位对应的单帧 `frames/frame_XXX.jpg` 读取。
3. **综合交付**：结合口播与画面信息，向用户输出结构化总结（核心主题、时间线要点、画面关键细节/文字、可复用结论），而非只复述字幕。

## 平台与兜底说明

- **YouTube / B 站**：使用本机 `yt-dlp` 下载 `<=720p` `.mp4` 及原生字幕；无字幕时自动走本地 `faster-whisper`（若配置了 `SILICONFLOW_API_KEY` 则优先走 SenseVoice 云端秒转）。
- **抖音**：优先探测本机 `Evil0ctal/Douyin_TikTok_Download_API`（`DOUYIN_API_BASE`，默认 `http://127.0.0.1:8000`）；未启动时自动回退到移动端分享页解析（`_ROUTER_DATA`）或 `yt-dlp`。若单条链接因抖音风控解析失败，提示用户启动 `Douyin_TikTok_Download_API` Docker 或传入 `--cookies-from-browser chrome`。
