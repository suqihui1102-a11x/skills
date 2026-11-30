#!/usr/bin/env python3
"""
跨平台视频预处理脚本（YouTube / B站 / 抖音 / 本地视频）：
1. 分流下载 <=720p mp4（及原生字幕）
2. 提取或 ASR 转写带 [MM:SS] 时间戳的口播稿
3. 用 ffmpeg 抽取均匀关键帧并拼装网格图，供 Codex / Antigravity 查看画面
"""

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Optional


def run(cmd: list[str], check: bool = True, capture: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(
        cmd,
        check=check,
        text=True,
        capture_output=capture,
    )


def extract_url(raw: str) -> str:
    """支持直接传入带文案的分享文本（如抖音分享口令），提取首个 http(s) URL。"""
    raw = raw.strip()
    if os.path.exists(raw):
        return raw
    match = re.search(r"https?://[^\s<>\"'\]）)]+", raw)
    if match:
        return match.group(0).rstrip(".,;!?，。；！？")
    return raw


def detect_platform(url_or_path: str) -> str:
    if os.path.exists(url_or_path):
        return "local"
    host = urllib.parse.urlparse(url_or_path).netloc.lower()
    if any(d in host for d in ("youtube.com", "youtu.be")):
        return "youtube"
    if any(d in host for d in ("bilibili.com", "b23.tv")):
        return "bilibili"
    if any(d in host for d in ("douyin.com", "iesdouyin.com")):
        return "douyin"
    return "generic"


def format_ts(seconds: float) -> str:
    total = max(0, int(seconds))
    m, s = divmod(total, 60)
    h, m = divmod(m, 60)
    if h > 0:
        return f"{h:02d}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"


def find_node_binary() -> Optional[str]:
    node = shutil.which("node")
    if node:
        return node
    nvm_nodes = sorted(Path.home().glob(".nvm/versions/node/*/bin/node"), reverse=True)
    return str(nvm_nodes[0]) if nvm_nodes else None


def download_via_ytdlp(url: str, out_dir: Path, cookies_browser: Optional[str] = None) -> tuple[Optional[Path], Optional[Path], str]:
    """使用 yt-dlp 下载 <=720p 视频，并独立尝试拉取原生字幕（避免字幕 429 阻断视频下载）。返回 (video_path, sub_path, title)。"""
    out_tpl = str(out_dir / "video.%(ext)s")
    base_cmd = ["yt-dlp", "--no-playlist"]
    node_bin = find_node_binary()
    if node_bin:
        base_cmd.extend(["--js-runtimes", f"node:{node_bin}", "--remote-components", "ejs:github"])
    if cookies_browser:
        base_cmd.extend(["--cookies-from-browser", cookies_browser])

    # 1. 下载视频本体
    vid_cmd = base_cmd + [
        "-f", "bv*[height<=720][ext=mp4]+ba[ext=m4a]/b[height<=720][ext=mp4]/b[ext=mp4]/b",
        "--merge-output-format", "mp4",
        "-o", out_tpl,
        "--print", "after_move:title=%(title)s",
        url,
    ]
    proc = run(vid_cmd, check=False)
    title = ""
    for line in (proc.stdout or "").splitlines():
        if line.startswith("title="):
            title = line[len("title="):].strip()

    video_path = out_dir / "video.mp4"
    if not video_path.exists():
        candidates = [p for p in out_dir.glob("video.*") if p.suffix.lower() in (".mp4", ".mkv", ".webm", ".mov")]
        video_path = candidates[0] if candidates else None

    if video_path is None and proc.returncode != 0:
        raise RuntimeError(f"yt-dlp failed ({proc.returncode}): {proc.stderr.strip()}")

    # 2. 独立尝试拉取原生字幕（失败或 429 不阻塞，后续自动回退到 ASR）
    sub_cmd = base_cmd + [
        "--skip-download",
        "--ignore-errors",
        "--write-subs",
        "--write-auto-subs",
        "--sub-langs", "zh-Hans,zh-CN,zh,en",
        "--convert-subs", "srt",
        "-o", out_tpl,
        url,
    ]
    run(sub_cmd, check=False)

    subs = sorted(out_dir.glob("*.srt"), key=lambda p: (0 if "zh" in p.name.lower() else 1, p.stat().st_size))
    zh_subs = [p for p in subs if "zh" in p.name.lower()]
    sub_path = zh_subs[0] if zh_subs else (subs[0] if subs else None)

    return video_path, sub_path, title


def download_douyin_via_local_api(url: str, out_dir: Path) -> Optional[tuple[Path, str]]:
    """如果本机运行了 Evil0ctal/Douyin_TikTok_Download_API，优先走本地 API 拿无水印直链。"""
    api_base = os.environ.get("DOUYIN_API_BASE", "http://127.0.0.1:8000").rstrip("/")
    endpoint = f"{api_base}/api/hybrid/video_data?url={urllib.parse.quote(url)}&minimal=false"
    req = urllib.request.Request(endpoint, headers={"User-Agent": "video-reader/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None

    # 兼容 Douyin_TikTok_Download_API 返回结构
    payload = data.get("data") if isinstance(data, dict) else None
    if not isinstance(payload, dict):
        return None
    title = payload.get("desc") or ""
    video_urls = []
    nwm = payload.get("video_data", {}).get("nwm_video_url_HQ") or payload.get("video_data", {}).get("nwm_video_url")
    if nwm:
        video_urls.append(nwm)
    if not video_urls:
        return None

    video_path = out_dir / "video.mp4"
    dl_req = urllib.request.Request(
        video_urls[0],
        headers={"User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15"},
    )
    with urllib.request.urlopen(dl_req, timeout=60) as r, open(video_path, "wb") as f:
        shutil.copyfileobj(r, f)
    return video_path, title


def download_douyin_fallback(url: str, out_dir: Path) -> tuple[Path, str]:
    """零服务兜底：尝试移动端 UA 解析分享页 _ROUTER_DATA 提取无水印直链。"""
    mobile_ua = (
        "Mozilla/5.0 (iPhone; CPU iPhone OS 17_2 like Mac OS X) "
        "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Mobile/15E148 Safari/604.1"
    )
    req = urllib.request.Request(url, headers={"User-Agent": mobile_ua})
    with urllib.request.urlopen(req, timeout=20) as resp:
        final_url = resp.geturl()
        html = resp.read().decode("utf-8", errors="ignore")

    # 若跳转到了 www.douyin.com/video/<id>，改用 iesdouyin 分享页
    vid_match = re.search(r"/video/(\d+)", final_url)
    if vid_match and "iesdouyin.com" not in final_url:
        share_url = f"https://www.iesdouyin.com/share/video/{vid_match.group(1)}/"
        req2 = urllib.request.Request(share_url, headers={"User-Agent": mobile_ua})
        with urllib.request.urlopen(req2, timeout=20) as resp2:
            html = resp2.read().decode("utf-8", errors="ignore")

    # 从 _ROUTER_DATA 中提取 play_addr 与 desc
    router_match = re.search(r"window\._ROUTER_DATA\s*=\s*(\{.*?\})\s*</script>", html, re.S)
    if not router_match:
        raise RuntimeError(
            "抖音分享页未返回 _ROUTER_DATA（可能触发风控或需要 Cookie）。"
            "建议启动本地 Douyin_TikTok_Download_API（设置 DOUYIN_API_BASE）或传入 Chrome cookies重试。"
        )

    router_data = json.loads(router_match.group(1))
    loader = router_data.get("loaderData", {})
    item = None
    for val in loader.values():
        if isinstance(val, dict):
            res = val.get("videoInfoRes") or {}
            items = res.get("item_list") or []
            if items:
                item = items[0]
                break

    if not item:
        raise RuntimeError("未能从抖音 _ROUTER_DATA 解析到 item_list（可能是图文笔记或触发风控）。")

    title = item.get("desc") or ""
    url_list = item.get("video", {}).get("play_addr", {}).get("url_list") or []
    if not url_list:
        raise RuntimeError("未找到抖音视频 play_addr.url_list。")

    play_url = url_list[0].replace("playwm", "play")
    video_path = out_dir / "video.mp4"
    dl_req = urllib.request.Request(play_url, headers={"User-Agent": mobile_ua, "Referer": "https://www.iesdouyin.com/"})
    with urllib.request.urlopen(dl_req, timeout=60) as r, open(video_path, "wb") as f:
        shutil.copyfileobj(r, f)
    return video_path, title


def download_douyin_via_playwright(url: str, out_dir: Path) -> tuple[Path, str]:
    """使用本机 Chrome (Playwright headless) 捕获抖音网页端真实视频流并下载。"""
    py_code = """
import json, sys
from playwright.sync_api import sync_playwright

target_url = sys.argv[1]
with sync_playwright() as p:
    browser = p.chromium.launch(headless=True, channel="chrome")
    page = browser.new_page()
    captured = []
    def on_resp(resp):
        u = resp.url
        if ("douyinvod.com" in u or "aweme/v1/play" in u) and "uuu_" not in u:
            captured.append(u)
    page.on("response", on_resp)
    page.goto(target_url, wait_until="domcontentloaded", timeout=30000)
    page.wait_for_timeout(6000)
    title = page.title().replace(" - 抖音", "").strip()
    vsrcs = page.eval_on_selector_all("video", "els => els.map(e => e.src || e.currentSrc).filter(Boolean)")
    browser.close()
    candidates = [u for u in (vsrcs + captured) if u.startswith("http") and "uuu_" not in u]
    print(json.dumps({"title": title, "urls": candidates}, ensure_ascii=False))
"""
    proc = run(["uv", "run", "--with", "playwright", "python", "-c", py_code, url], check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"Playwright 捕获抖音失败: {proc.stderr.strip()}")
    info = json.loads(proc.stdout.strip().splitlines()[-1])
    urls = info.get("urls") or []
    if not urls:
        raise RuntimeError("Playwright 未捕获到抖音视频流（可能触发验证码或非视频页）。")

    video_path = out_dir / "video.mp4"
    dl_req = urllib.request.Request(
        urls[0],
        headers={
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
            "Referer": "https://www.douyin.com/",
        },
    )
    with urllib.request.urlopen(dl_req, timeout=60) as r, open(video_path, "wb") as f:
        shutil.copyfileobj(r, f)
    return video_path, info.get("title") or ""


def parse_srt_to_transcript(srt_path: Path) -> str:
    """将 SRT 字幕清洗为 [MM:SS] 文本格式，合并去重相邻重复行。"""
    content = srt_path.read_text(encoding="utf-8", errors="ignore")
    blocks = re.split(r"\r?\n\r?\n", content.strip())
    lines = []
    last_text = ""
    for blk in blocks:
        blk_lines = [l.strip() for l in blk.splitlines() if l.strip()]
        if len(blk_lines) < 2:
            continue
        ts_line = next((l for l in blk_lines if "-->" in l), None)
        if not ts_line:
            continue
        m = re.match(r"(\d{2}):(\d{2}):(\d{2})", ts_line)
        if not m:
            continue
        secs = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + int(m.group(3))
        idx = blk_lines.index(ts_line)
        text = " ".join(blk_lines[idx + 1 :])
        text = re.sub(r"<[^>]+>", "", text).strip()
        if not text or text == last_text:
            continue
        last_text = text
        lines.append(f"[{format_ts(secs)}] {text}")
    return "\n".join(lines)


def extract_audio_wav(video_path: Path, wav_path: Path) -> bool:
    proc = run(
        ["ffmpeg", "-y", "-i", str(video_path), "-vn", "-ac", "1", "-ar", "16000", "-f", "wav", str(wav_path)],
        check=False,
    )
    return proc.returncode == 0 and wav_path.exists() and wav_path.stat().st_size > 1000


def transcribe_siliconflow(wav_path: Path, api_key: str) -> str:
    """使用硅基流动 SenseVoiceSmall 转写音频（无第三方依赖）。"""
    boundary = "----VideoReaderBoundary7MA4YWxkTrZu0gW"
    audio_bytes = wav_path.read_bytes()
    parts = [
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"model\"\r\n\r\nFunAudioLLM/SenseVoiceSmall\r\n".encode(),
        (
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{wav_path.name}\"\r\n"
            f"Content-Type: audio/wav\r\n\r\n"
        ).encode() + audio_bytes + b"\r\n",
        f"--{boundary}--\r\n".encode(),
    ]
    body = b"".join(parts)
    req = urllib.request.Request(
        "https://api.siliconflow.cn/v1/audio/transcriptions",
        data=body,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": f"multipart/form-data; boundary={boundary}",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        res = json.loads(resp.read().decode("utf-8"))
    return res.get("text", "").strip()


def transcribe_faster_whisper(wav_path: Path, model_size: str = "small") -> str:
    """通过 uv run --with faster-whisper 在隔离环境中执行本地离线 ASR。"""
    py_code = (
        "import sys; from faster_whisper import WhisperModel; "
        f"m = WhisperModel('{model_size}', device='cpu', compute_type='int8'); "
        "segs, _ = m.transcribe(sys.argv[1], vad_filter=True); "
        "print('\\n'.join(f'[{int(s.start//60):02d}:{int(s.start%60):02d}] {s.text.strip()}' for s in segs if s.text.strip()))"
    )
    proc = run(["uv", "run", "--with", "faster-whisper", "python", "-c", py_code, str(wav_path)], check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"faster-whisper failed: {proc.stderr.strip()}")
    return proc.stdout.strip()


def get_duration(video_path: Path) -> float:
    proc = run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(video_path)],
        check=False,
    )
    try:
        return float((proc.stdout or "0").strip())
    except ValueError:
        return 0.0


def extract_frames_and_grids(video_path: Path, frames_dir: Path, max_frames: int = 16) -> tuple[list[str], list[str], float]:
    """均匀抽取关键帧，并生成 2x3 网格图以节省多模态上下文。"""
    frames_dir.mkdir(parents=True, exist_ok=True)
    duration = get_duration(video_path)
    if duration <= 0:
        duration = 30.0

    # 决定抽帧数：短视频每 3 秒一帧（至少 4 帧），长视频封顶 max_frames
    target_count = min(max_frames, max(4, int(duration // 3)))
    fps = target_count / max(duration, 1.0)

    pattern = str(frames_dir / "frame_%03d.jpg")
    run(
        [
            "ffmpeg", "-y", "-i", str(video_path),
            "-vf", f"fps={fps:.4f},scale=960:-2",
            "-q:v", "3",
            pattern,
        ],
        check=True,
    )

    frames = sorted(str(p) for p in frames_dir.glob("frame_*.jpg"))[:max_frames]
    grids = []
    # 每 6 帧拼一张 3x2 网格图
    for i in range(0, len(frames), 6):
        chunk = frames[i : i + 6]
        grid_path = frames_dir / f"grid_{i // 6 + 1:02d}.jpg"
        # 用 ffmpeg xstack/tile 拼接
        start_num = i + 1
        run(
            [
                "ffmpeg", "-y",
                "-start_number", str(start_num),
                "-i", str(frames_dir / "frame_%03d.jpg"),
                "-frames:v", "1",
                "-vf", "tile=3x2:padding=4:color=black,scale=1440:-2",
                str(grid_path),
            ],
            check=False,
        )
        if grid_path.exists():
            grids.append(str(grid_path))

    return frames, grids, duration


def main() -> None:
    parser = argparse.ArgumentParser(description="Download & preprocess YouTube/Bilibili/Douyin videos for LLMs")
    parser.add_argument("input", help="Video URL (or share text) or local file path")
    parser.add_argument("--out", help="Output directory (defaults to /tmp/video_reader_<hash>)")
    parser.add_argument("--max-frames", type=int, default=12, help="Max keyframes to extract (default: 12)")
    parser.add_argument("--whisper-model", default="small", help="faster-whisper model size (default: small)")
    parser.add_argument("--cookies-from-browser", help="Browser name for yt-dlp cookies (e.g. chrome)")
    parser.add_argument("--skip-asr", action="store_true", help="Skip ASR if no native subtitles found")
    args = parser.parse_args()

    target = extract_url(args.input)
    platform = detect_platform(target)
    key_hash = hashlib.sha1(target.encode("utf-8")).hexdigest()[:10]
    out_dir = Path(args.out) if args.out else Path(f"/tmp/video_reader_{key_hash}")
    out_dir.mkdir(parents=True, exist_ok=True)

    title = ""
    sub_path: Optional[Path] = None
    video_path: Optional[Path] = None

    if platform == "local":
        video_path = Path(target).resolve()
        title = video_path.stem
    elif platform == "douyin":
        res = download_douyin_via_local_api(target, out_dir)
        if res:
            video_path, title = res
        else:
            try:
                video_path, title = download_douyin_fallback(target, out_dir)
            except Exception as err:
                try:
                    video_path, title = download_douyin_via_playwright(target, out_dir)
                except Exception:
                    try:
                        video_path, sub_path, title = download_via_ytdlp(target, out_dir, args.cookies_from_browser)
                    except Exception:
                        raise err
    else:
        video_path, sub_path, title = download_via_ytdlp(target, out_dir, args.cookies_from_browser)

    if not video_path or not video_path.exists():
        raise SystemExit("ERROR: Failed to obtain video file.")

    # 1. 口播转写
    transcript_source = "none"
    transcript_text = ""
    if sub_path and sub_path.exists():
        transcript_text = parse_srt_to_transcript(sub_path)
        if transcript_text:
            transcript_source = f"native_subtitle ({sub_path.name})"

    if not transcript_text and not args.skip_asr:
        wav_path = out_dir / "audio.wav"
        if extract_audio_wav(video_path, wav_path):
            sf_key = os.environ.get("SILICONFLOW_API_KEY", "").strip()
            if sf_key:
                try:
                    transcript_text = transcribe_siliconflow(wav_path, sf_key)
                    transcript_source = "siliconflow_sensevoice"
                except Exception as e:
                    print(f"[warn] SiliconFlow ASR failed, fallback to local faster-whisper: {e}", file=sys.stderr)
            if not transcript_text:
                transcript_text = transcribe_faster_whisper(wav_path, args.whisper_model)
                transcript_source = f"faster_whisper ({args.whisper_model})"

    transcript_path = out_dir / "transcript.txt"
    transcript_path.write_text(transcript_text, encoding="utf-8")

    # 2. 抽帧与网格图
    frames_dir = out_dir / "frames"
    frames, grids, duration = extract_frames_and_grids(video_path, frames_dir, max_frames=args.max_frames)

    summary = {
        "platform": platform,
        "source": target,
        "title": title,
        "duration_sec": round(duration, 1),
        "out_dir": str(out_dir),
        "video_path": str(video_path),
        "transcript_path": str(transcript_path),
        "transcript_source": transcript_source,
        "transcript_chars": len(transcript_text),
        "grids": grids,
        "frames": frames,
    }
    (out_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
