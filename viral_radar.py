#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
爆款视频自动雷达与拉片工具（双引擎版：官方 YouTube Data API v3 + 本地 yt-dlp）
核心能力：
1. 官方合规引擎（--engine api，云端沙盒默认推荐）：
   - 仅使用 Google 官方 YouTube Data API v3 + 官方封面 CDN，不调用 yt-dlp，不下载视频流
   - 精准拉取对标频道近期视频元数据、播放量、点赞数、评论数、时长、发布时间
   - 计算“爆款倍率”（单条播放量 / 频道近期中位数）
   - 自动下载高清封面（thumbnail.jpg）与 Top 20 高赞评论（comments.txt）
   - 逐字稿可直接由 Gemini 云端官方通道读取，零拦截、零报错
2. 本地全功能引擎（--engine ytdlp，适合本地电脑补拉片）：
   - 除数据/封面/评论外，还支持清洗字幕（transcript.txt）和 FFmpeg 4x4 分镜缩略图墙（storyboard.jpg）
   - 支持 --manual-only 拆解 manual_links.txt 中的 B站 / YouTube 单条链接
"""

import argparse
import datetime
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional

YT_API_BASE = "https://www.googleapis.com/youtube/v3"


def run_cmd(cmd: List[str], timeout: int = 180) -> subprocess.CompletedProcess:
    """执行外部命令并返回结果"""
    return subprocess.run(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )


def sanitize_filename(text: str, max_len: int = 40) -> str:
    """清理文件名中的非法字符"""
    cleaned = re.sub(r'[\\/:*?"<>|\r\n]+', "_", text).strip(" ._")
    return cleaned[:max_len] or "video"


def format_duration(seconds: Optional[float]) -> str:
    """将秒数格式化为 mm:ss 或 hh:mm:ss"""
    if not seconds:
        return "未知"
    sec = int(seconds)
    h, rem = divmod(sec, 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d}" if h > 0 else f"{m:02d}:{s:02d}"


def parse_iso8601_duration(iso_str: str) -> int:
    """解析 YouTube API 返回的 ISO 8601 时长（如 PT15M33S -> 933 秒）"""
    if not iso_str:
        return 0
    m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso_str)
    if not m:
        return 0
    h = int(m.group(1) or 0)
    mi = int(m.group(2) or 0)
    s = int(m.group(3) or 0)
    return h * 3600 + mi * 60 + s


def format_views(views: Optional[int]) -> str:
    """将播放量格式化为易读字符串"""
    if views is None:
        return "未知"
    if views >= 1_000_000:
        return f"{views / 1_000_000:.2f}M"
    if views >= 1_000:
        return f"{views / 1_000:.1f}K"
    return str(views)


def http_get_json(url: str, timeout: int = 30, retries: int = 2) -> Dict[str, Any]:
    """发起标准 HTTPS GET 请求并解析 JSON（带偶发超时自动重试）"""
    last_err: Optional[Exception] = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(
                url,
                headers={"User-Agent": "ViralRadarKit/3.0 (YouTube Data API v3)"},
            )
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8", errors="replace"))
        except urllib.error.HTTPError:
            # HTTP 4xx/5xx 业务错误不盲目重试，直接抛出交由上层处理
            raise
        except Exception as e:
            last_err = e
            if attempt < retries:
                time.sleep(1.5)
    raise last_err if last_err else RuntimeError("请求失败")


def download_file(url: str, dest: Path, timeout: int = 30) -> bool:
    """下载静态图片文件（如 YouTube 官方封面 CDN）"""
    try:
        req = urllib.request.Request(
            url, headers={"User-Agent": "Mozilla/5.0 (compatible; ViralRadarKit/2.0)"}
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if resp.status == 200:
                dest.write_bytes(resp.read())
                return True
    except Exception:
        return False
    return False


# =====================================================================
# 引擎一：官方 YouTube Data API v3（零拦截，专供 Gemini 云主机使用）
# =====================================================================


def yt_api_request(endpoint: str, params: Dict[str, Any], api_key: str) -> Dict[str, Any]:
    """调用 YouTube Data API v3"""
    query = dict(params)
    query["key"] = api_key
    url = f"{YT_API_BASE}/{endpoint}?{urllib.parse.urlencode(query)}"
    return http_get_json(url)


def api_resolve_uploads_playlist(handle: str, api_key: str) -> Optional[str]:
    """通过频道 @handle 获取该频道的上传播放列表 ID（仅消耗 1 配额）"""
    clean_handle = handle.lstrip("@")
    try:
        data = yt_api_request(
            "channels",
            {"part": "contentDetails,snippet", "forHandle": clean_handle},
            api_key,
        )
        items = data.get("items") or []
        if items:
            return items[0]["contentDetails"]["relatedPlaylists"]["uploads"]
    except Exception as e:
        print(f"  [警告] 解析频道 {handle} 失败：{e}")
    return None


def api_fetch_channel_videos(
    handle: str, api_key: str, recent_count: int = 15
) -> List[Dict[str, Any]]:
    """使用官方 API 拉取频道近期视频的精准统计数据（总消耗约 3 配额）"""
    uploads_id = api_resolve_uploads_playlist(handle, api_key)
    if not uploads_id:
        return []

    try:
        pl_data = yt_api_request(
            "playlistItems",
            {
                "part": "contentDetails",
                "playlistId": uploads_id,
                "maxResults": min(recent_count, 50),
            },
            api_key,
        )
    except Exception as e:
        print(f"  [警告] 获取播放列表失败：{e}")
        return []

    video_ids = [
        it["contentDetails"]["videoId"]
        for it in (pl_data.get("items") or [])
        if it.get("contentDetails", {}).get("videoId")
    ]
    if not video_ids:
        return []

    try:
        v_data = yt_api_request(
            "videos",
            {
                "part": "snippet,statistics,contentDetails",
                "id": ",".join(video_ids),
            },
            api_key,
        )
    except Exception as e:
        print(f"  [警告] 获取视频详情失败：{e}")
        return []

    videos: List[Dict[str, Any]] = []
    for item in v_data.get("items") or []:
        vid = item["id"]
        snippet = item.get("snippet") or {}
        stats = item.get("statistics") or {}
        cdetails = item.get("contentDetails") or {}
        thumbs = snippet.get("thumbnails") or {}
        thumb_url = (
            (thumbs.get("maxres") or {}).get("url")
            or (thumbs.get("high") or {}).get("url")
            or (thumbs.get("medium") or {}).get("url")
            or f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg"
        )
        published_at = (snippet.get("publishedAt") or "")[:10]
        videos.append(
            {
                "id": vid,
                "title": snippet.get("title", "无标题"),
                "url": f"https://www.youtube.com/watch?v={vid}",
                "view_count": int(stats.get("viewCount") or 0),
                "like_count": int(stats.get("likeCount") or 0),
                "comment_count": int(stats.get("commentCount") or 0),
                "duration": parse_iso8601_duration(cdetails.get("duration", "")),
                "upload_date": published_at.replace("-", ""),
                "description": (snippet.get("description") or "")[:1500],
                "thumbnail_url": thumb_url,
            }
        )
    return videos


def api_deep_analyze_video(
    video: Dict[str, Any], target_dir: Path, api_key: str
) -> Dict[str, Any]:
    """使用官方 API 拉取高清封面与 Top 20 高赞评论（纯合规，零视频流下载）"""
    target_dir.mkdir(parents=True, exist_ok=True)
    vid = video["id"]
    enriched = dict(video)
    print(f"\n[官方API拉片] {enriched.get('title', vid)}")

    # 1. 下载官方高清封面图
    thumb_candidates = [
        f"https://i.ytimg.com/vi/{vid}/maxresdefault.jpg",
        enriched.get("thumbnail_url", ""),
        f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg",
    ]
    thumb_ok = False
    for t_url in thumb_candidates:
        if t_url and download_file(t_url, target_dir / "thumbnail.jpg"):
            thumb_ok = True
            break
    enriched["has_thumbnail"] = thumb_ok

    # 2. 拉取 Top 20 高赞评论（order=relevance，按官方热门排序）
    try:
        c_data = yt_api_request(
            "commentThreads",
            {
                "part": "snippet",
                "videoId": vid,
                "order": "relevance",
                "maxResults": 20,
                "textFormat": "plainText",
            },
            api_key,
        )
        comments = []
        for it in c_data.get("items") or []:
            top = it.get("snippet", {}).get("topLevelComment", {}).get("snippet", {})
            comments.append(
                {
                    "author": top.get("authorDisplayName", "匿名"),
                    "likes": int(top.get("likeCount") or 0),
                    "text": (top.get("textDisplay") or "").replace("\n", " ").strip(),
                }
            )
        if comments:
            comments.sort(key=lambda x: x["likes"], reverse=True)
            lines = [
                f"{i}. [{c['likes']} 赞] {c['author']}：{c['text']}"
                for i, c in enumerate(comments, 1)
            ]
            (target_dir / "comments.txt").write_text("\n".join(lines), encoding="utf-8")
            enriched["has_comments"] = True
        else:
            enriched["has_comments"] = False
    except urllib.error.HTTPError as e:
        print(f"  [提示] 评论区无法读取（可能已关闭评论）：HTTP {e.code}")
        enriched["has_comments"] = False
    except Exception as e:
        print(f"  [提示] 拉取评论异常：{e}")
        enriched["has_comments"] = False

    # 保存完整 meta.json
    (target_dir / "meta.json").write_text(
        json.dumps(enriched, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return enriched


def extract_youtube_id(url: str) -> Optional[str]:
    """从 YouTube URL 中提取 video_id"""
    patterns = [
        r"(?:v=|\/)([0-9A-Za-z_-]{11})(?:[?&/]|$)",
        r"youtu\.be\/([0-9A-Za-z_-]{11})",
    ]
    for pat in patterns:
        m = re.search(pat, url)
        if m:
            return m.group(1)
    return None


# =====================================================================
# 引擎二：本地 yt-dlp + FFmpeg（适合本地电脑拉取字幕与 4x4 分镜图墙）
# =====================================================================


def clean_vtt_to_text(vtt_path: Path) -> str:
    """将 VTT 字幕清洗去重，生成带稀疏时间戳的可读逐字稿"""
    raw = vtt_path.read_text(encoding="utf-8", errors="replace")
    lines = raw.splitlines()

    result_lines: List[str] = []
    last_text = ""
    last_ts_mark = -999
    current_sec = 0

    ts_pattern = re.compile(r"(\d{2}):(\d{2}):(\d{2})\.\d+\s*-->")
    tag_pattern = re.compile(r"<[^>]+>")

    for line in lines:
        s = line.strip()
        if not s or s.startswith(("WEBVTT", "Kind:", "Language:", "NOTE")):
            continue
        m = ts_pattern.match(s)
        if m:
            h, mi, se = int(m.group(1)), int(m.group(2)), int(m.group(3))
            current_sec = h * 3600 + mi * 60 + se
            continue
        if "-->" in s or s.isdigit():
            continue

        text = tag_pattern.sub("", s)
        text = (
            text.replace("&nbsp;", " ")
            .replace("&amp;", "&")
            .replace("&gt;", ">")
            .replace("&lt;", "<")
            .strip()
        )
        if not text:
            continue

        if text == last_text or (last_text and text in last_text):
            continue
        if last_text and last_text in text:
            if result_lines:
                result_lines[-1] = text
            last_text = text
            continue

        if current_sec - last_ts_mark >= 30:
            result_lines.append(f"\n[{format_duration(current_sec)}]")
            last_ts_mark = current_sec

        result_lines.append(text)
        last_text = text

    return "\n".join(result_lines).strip()


def ytdlp_fetch_channel_videos(
    channel_url: str, recent_count: int = 15
) -> List[Dict[str, Any]]:
    """使用 yt-dlp 快速拉取频道近期视频基础信息"""
    cmd = [
        "yt-dlp",
        "--flat-playlist",
        "--dump-json",
        "--playlist-end",
        str(recent_count),
        "--no-warnings",
        channel_url,
    ]
    proc = run_cmd(cmd, timeout=90)
    if proc.returncode != 0:
        print(f"  [警告] 拉取失败：{channel_url}\n  原因：{proc.stderr.strip()[:200]}")
        return []

    videos: List[Dict[str, Any]] = []
    for line in proc.stdout.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            item = json.loads(line)
            vid = item.get("id")
            if not vid:
                continue
            videos.append(
                {
                    "id": vid,
                    "title": item.get("title", "无标题"),
                    "url": item.get("url")
                    if str(item.get("url", "")).startswith("http")
                    else f"https://www.youtube.com/watch?v={vid}",
                    "view_count": item.get("view_count") or 0,
                    "duration": item.get("duration") or 0,
                }
            )
        except json.JSONDecodeError:
            continue
    return videos


def create_storyboard(video_path: Path, out_image: Path, cols: int = 4, rows: int = 4) -> bool:
    """使用 FFmpeg 等间隔抽取 16 帧并拼成 4x4 分镜缩略图墙"""
    from PIL import Image

    probe_cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(video_path),
    ]
    probe = run_cmd(probe_cmd, timeout=30)
    try:
        duration = float(probe.stdout.strip())
    except ValueError:
        duration = 0.0

    if duration <= 5:
        return False

    total_frames = cols * rows
    tmp_dir = video_path.parent / "_frames_tmp"
    tmp_dir.mkdir(exist_ok=True)

    start_t = duration * 0.02
    end_t = duration * 0.98
    step = (end_t - start_t) / max(total_frames - 1, 1)

    frame_paths: List[Path] = []
    for i in range(total_frames):
        ts = start_t + i * step
        out_frame = tmp_dir / f"frame_{i:02d}.jpg"
        cmd = [
            "ffmpeg",
            "-y",
            "-ss",
            f"{ts:.2f}",
            "-i",
            str(video_path),
            "-frames:v",
            "1",
            "-q:v",
            "3",
            str(out_frame),
        ]
        run_cmd(cmd, timeout=30)
        if out_frame.exists():
            frame_paths.append(out_frame)

    if not frame_paths:
        shutil.rmtree(tmp_dir, ignore_errors=True)
        return False

    cell_w, cell_h = 480, 270
    canvas = Image.new("RGB", (cols * cell_w, rows * cell_h), (18, 18, 18))

    for idx, fp in enumerate(frame_paths[:total_frames]):
        try:
            with Image.open(fp) as im:
                im_rgb = im.convert("RGB")
                im_rgb.thumbnail((cell_w, cell_h))
                x = (idx % cols) * cell_w + (cell_w - im_rgb.width) // 2
                y = (idx // cols) * cell_h + (cell_h - im_rgb.height) // 2
                canvas.paste(im_rgb, (x, y))
        except Exception:
            continue

    canvas.save(out_image, "JPEG", quality=88)
    shutil.rmtree(tmp_dir, ignore_errors=True)
    return True


def ytdlp_deep_analyze_video(
    video: Dict[str, Any], target_dir: Path, skip_frames: bool = False
) -> Dict[str, Any]:
    """使用 yt-dlp + FFmpeg 执行本地深度拉片"""
    target_dir.mkdir(parents=True, exist_ok=True)
    url = video["url"]
    print(f"\n[本地深度拉片] {video.get('title', url)}")

    info_template = str(target_dir / "source.%(ext)s")
    cmd = [
        "yt-dlp",
        "--skip-download",
        "--write-info-json",
        "--write-thumbnail",
        "--convert-thumbnails",
        "jpg",
        "--write-subs",
        "--write-auto-subs",
        "--sub-langs",
        "en,en-US,zh-Hans,zh-CN,zh",
        "--sub-format",
        "vtt",
        "--write-comments",
        "--extractor-args",
        "youtube:comment_sort=top;max_comments=20,all,0,0",
        "--no-warnings",
        "-o",
        info_template,
        url,
    ]
    proc = run_cmd(cmd, timeout=180)
    if proc.returncode != 0:
        print(f"  [警告] 元数据/字幕抓取存在异常：{proc.stderr.strip()[:200]}")

    info_files = list(target_dir.glob("*.info.json"))
    enriched = dict(video)
    if info_files:
        try:
            info_data = json.loads(info_files[0].read_text(encoding="utf-8", errors="replace"))
            enriched["title"] = info_data.get("title", enriched.get("title", "无标题"))
            enriched["channel_name"] = info_data.get(
                "uploader", enriched.get("channel_name", "未知频道")
            )
            enriched["upload_date"] = info_data.get("upload_date", "未知")
            enriched["view_count"] = info_data.get("view_count") or enriched.get("view_count", 0)
            enriched["like_count"] = info_data.get("like_count") or 0
            enriched["comment_count"] = info_data.get("comment_count") or 0
            enriched["duration"] = info_data.get("duration") or enriched.get("duration", 0)
            enriched["description"] = (info_data.get("description") or "")[:1500]

            comments = info_data.get("comments") or []
            if comments:
                comments.sort(key=lambda c: c.get("like_count") or 0, reverse=True)
                lines = []
                for i, c in enumerate(comments[:20], 1):
                    author = c.get("author", "匿名")
                    likes = c.get("like_count") or 0
                    text = (c.get("text") or "").replace("\n", " ").strip()
                    lines.append(f"{i}. [{likes} 赞] {author}：{text}")
                (target_dir / "comments.txt").write_text("\n".join(lines), encoding="utf-8")
                enriched["has_comments"] = True
        except Exception as e:
            print(f"  [警告] 解析 info.json 失败：{e}")
        info_files[0].unlink(missing_ok=True)

    jpg_thumbs = [p for p in target_dir.glob("source*.jpg")]
    if jpg_thumbs:
        jpg_thumbs[0].rename(target_dir / "thumbnail.jpg")
        enriched["has_thumbnail"] = True

    vtt_files = sorted(target_dir.glob("*.vtt"))
    if vtt_files:
        chosen_vtt = vtt_files[0]
        for pref in (".zh-Hans.", ".zh-CN.", ".en.", ".en-US."):
            matched = [f for f in vtt_files if pref in f.name]
            if matched:
                chosen_vtt = matched[0]
                break
        transcript_text = clean_vtt_to_text(chosen_vtt)
        (target_dir / "transcript.txt").write_text(transcript_text, encoding="utf-8")
        enriched["has_transcript"] = True
        enriched["transcript_chars"] = len(transcript_text)
        for vf in vtt_files:
            vf.unlink(missing_ok=True)
    else:
        enriched["has_transcript"] = False

    if not skip_frames:
        print("  -> 正在下载轻量视频并抽取 4x4 分镜图...")
        tmp_video = target_dir / "_tmp_video.mp4"
        dl_cmd = [
            "yt-dlp",
            "-f",
            "bestvideo[height<=360][ext=mp4]/worst[ext=mp4]/best[height<=480]",
            "--no-audio",
            "--no-warnings",
            "-o",
            str(tmp_video),
            url,
        ]
        dl_proc = run_cmd(dl_cmd, timeout=180)
        if dl_proc.returncode == 0 and tmp_video.exists():
            ok = create_storyboard(tmp_video, target_dir / "storyboard.jpg")
            enriched["has_storyboard"] = ok
            tmp_video.unlink(missing_ok=True)
        else:
            enriched["has_storyboard"] = False
            print("  [提示] 轻量视频下载失败，跳过分镜抽帧")

    (target_dir / "meta.json").write_text(
        json.dumps(enriched, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return enriched


# =====================================================================
# 公共流程：扫描筛选、生成报告与打包
# =====================================================================


def scan_channels(
    config: Dict[str, Any],
    category: str,
    recent_count: int,
    check_latest: int,
    min_views: int,
    include_shorts: bool,
    engine: str,
    api_key: str,
) -> List[Dict[str, Any]]:
    """扫描目标赛道的所有频道并计算爆款倍率"""
    categories = list(config.keys()) if category == "all" else [category]
    candidates: List[Dict[str, Any]] = []

    for cat_key in categories:
        if cat_key not in config:
            print(f"[警告] 未找到赛道：{cat_key}，已跳过")
            continue
        cat_info = config[cat_key]
        print(f"\n=== 正在扫描赛道：{cat_info['name']} ({cat_key}) [引擎: {engine}] ===")

        for ch in cat_info["channels"]:
            ch_name = ch["name"]
            ch_handle = ch["handle"]
            ch_url = ch["url"]
            print(f"-> 扫描频道：{ch_name} ({ch_handle}) ...")

            if engine == "api":
                videos = api_fetch_channel_videos(ch_handle, api_key, recent_count=recent_count)
            else:
                videos = ytdlp_fetch_channel_videos(ch_url, recent_count=recent_count)

            if not videos:
                continue

            valid_videos = [
                v
                for v in videos
                if v["view_count"] > 0 and (include_shorts or v["duration"] >= 90)
            ]
            if len(valid_videos) < 3:
                print("   有效视频不足 3 条，跳过基准计算")
                continue

            median_views = int(statistics.median([v["view_count"] for v in valid_videos]))
            if median_views <= 0:
                continue

            for idx, v in enumerate(valid_videos[:check_latest]):
                if v["view_count"] < min_views:
                    continue
                ratio = round(v["view_count"] / median_views, 2)
                row = dict(v)
                row.update(
                    {
                        "category": cat_key,
                        "category_name": cat_info["name"],
                        "channel_name": ch_name,
                        "channel_handle": ch_handle,
                        "channel_style": ch.get("style", ""),
                        "median_views": median_views,
                        "viral_ratio": ratio,
                        "recent_rank": idx + 1,
                    }
                )
                candidates.append(row)

            print(
                f"   完成：有效样本 {len(valid_videos)} 条，中位数播放 {format_views(median_views)}"
            )

    candidates.sort(key=lambda x: (x["viral_ratio"], x["view_count"]), reverse=True)
    return candidates


def write_summary_report(
    out_root: Path,
    results: List[Dict[str, Any]],
    all_candidates: List[Dict[str, Any]],
    engine: str,
) -> None:
    """生成 Markdown 汇总报告"""
    today = datetime.date.today().isoformat()
    lines = [
        f"# 爆款雷达扫描报告（{today}）",
        "",
        f"- 采集引擎：**{'YouTube Data API v3（官方合规模式）' if engine == 'api' else 'yt-dlp + FFmpeg（本地全功能模式）'}**",
        f"- 本次深度拉片数量：**{len(results)} 条**",
        f"- 候选池扫描总数：**{len(all_candidates)} 条**",
        "",
        "## 一、本次深度拉片清单（Top 爆款）",
        "",
        "| 序号 | 赛道 | 频道 | 标题 | 播放量 | 频道中位数 | 爆款倍率 | 时长 | 目录 |",
        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
    ]

    for idx, item in enumerate(results, 1):
        folder_name = item.get("folder_name", "")
        ratio_str = f"**{item['viral_ratio']}x**" if item.get("viral_ratio") else "手动指定"
        median_str = format_views(item.get("median_views")) if item.get("median_views") else "-"
        lines.append(
            f"| {idx} | {item.get('category_name', '手动池')} | {item.get('channel_name', '-')} | "
            f"[{item.get('title', '无标题').replace('|', ' ')}]({item['url']}) | "
            f"{format_views(item.get('view_count'))} | {median_str} | {ratio_str} | "
            f"{format_duration(item.get('duration'))} | `{folder_name}` |"
        )

    lines.extend(["", "## 二、各爆款拉片素材索引", ""])
    for idx, item in enumerate(results, 1):
        folder = item.get("folder_name", "")
        lines.append(f"### {idx}. {item.get('title', '无标题')}")
        lines.append(f"- **链接**：{item['url']}")
        lines.append(
            f"- **数据**：播放 {format_views(item.get('view_count'))} / "
            f"点赞 {format_views(item.get('like_count'))} / "
            f"评论 {format_views(item.get('comment_count'))} / "
            f"发布日期 {item.get('upload_date', '未知')} / 时长 {format_duration(item.get('duration'))}"
        )
        if item.get("channel_style"):
            lines.append(f"- **频道风格**：{item['channel_style']}")
        files_ready = []
        if item.get("has_transcript"):
            files_ready.append(f"`{folder}/transcript.txt` ({item.get('transcript_chars', 0)} 字符)")
        if item.get("has_comments"):
            files_ready.append(f"`{folder}/comments.txt`")
        if item.get("has_thumbnail"):
            files_ready.append(f"`{folder}/thumbnail.jpg`")
        if item.get("has_storyboard"):
            files_ready.append(f"`{folder}/storyboard.jpg`")
        lines.append(f"- **已提取文件**：{', '.join(files_ready) if files_ready else '无'}")
        lines.append("")

    if len(all_candidates) > len(results):
        lines.extend(["## 三、其余高倍率备选选题（前 15 条）", ""])
        for c in all_candidates[len(results) : len(results) + 15]:
            lines.append(
                f"- **{c['viral_ratio']}x** | [{c['channel_name']}] "
                f"[{c['title']}]({c['url']})（播放 {format_views(c['view_count'])} / 中位 {format_views(c['median_views'])}）"
            )

    (out_root / "summary.md").write_text("\n".join(lines), encoding="utf-8")


def pack_zip(out_root: Path) -> Path:
    """将本次输出目录打包为 viral_pack.zip"""
    zip_path = out_root / "viral_pack.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for file_path in out_root.rglob("*"):
            if file_path.is_file() and file_path != zip_path:
                zf.write(file_path, arcname=file_path.relative_to(out_root))
    return zip_path


def load_manual_links(path: Path) -> List[Dict[str, Any]]:
    """读取手动爆款链接池"""
    if not path.exists():
        return []
    items: List[Dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        yt_id = extract_youtube_id(s)
        items.append(
            {
                "category": "manual",
                "category_name": "手动链接池",
                "channel_name": "待识别",
                "title": s,
                "url": s,
                "id": yt_id or sanitize_filename(s[-15:], 15),
                "viral_ratio": 0,
            }
        )
    return items


def main() -> None:
    parser = argparse.ArgumentParser(description="爆款视频自动雷达与拉片工具（双引擎版）")
    parser.add_argument(
        "--engine",
        choices=["auto", "api", "ytdlp"],
        default="auto",
        help="采集引擎：auto（有 API Key 时优先官方 API）/ api（纯官方 YouTube API v3）/ ytdlp（本地全功能）",
    )
    parser.add_argument(
        "--api-key",
        default="",
        help="YouTube Data API v3 Key（也可通过环境变量 YOUTUBE_API_KEY 传入）",
    )
    parser.add_argument(
        "--config", default="channels.json", help="对标频道配置文件路径（默认 channels.json）"
    )
    parser.add_argument(
        "--category",
        default="all",
        help="要扫描的赛道：all / finance_margin / history / humanities / social_science / geopolitics",
    )
    parser.add_argument(
        "--per-category",
        type=int,
        default=0,
        help="按赛道均衡选取 Top N（如 --category all --per-category 2 表示 5 个赛道各取前 2 条；0 表示全局按倍率取 --top 条）",
    )
    parser.add_argument(
        "--recent", type=int, default=15, help="每个频道拉取最近几期用于算中位数（默认 15）"
    )
    parser.add_argument(
        "--check-latest", type=int, default=5, help="只从每个频道最新的几期里挑爆款（默认 5）"
    )
    parser.add_argument(
        "--min-views", type=int, default=30000, help="入选爆款的最低播放量门槛（默认 30000）"
    )
    parser.add_argument("--top", type=int, default=5, help="深度拉片的 Top N 数量（默认 5）")
    parser.add_argument(
        "--include-shorts", action="store_true", help="是否包含 90 秒以内的 Shorts 短视频"
    )
    parser.add_argument(
        "--skip-frames", action="store_true", help="跳过 FFmpeg 抽帧（仅 ytdlp 模式生效）"
    )
    parser.add_argument(
        "--manual-only",
        action="store_true",
        help="仅拆解 manual_links.txt 里的手动链接，不扫描频道",
    )
    parser.add_argument(
        "--manual-file", default="manual_links.txt", help="手动链接池文件路径"
    )
    args = parser.parse_args()

    api_key = (args.api_key or os.environ.get("YOUTUBE_API_KEY", "")).strip()
    if args.engine == "auto":
        engine = "api" if api_key else "ytdlp"
    else:
        engine = args.engine

    if engine == "api" and not api_key:
        print("[错误] 当前选择了官方 API 模式，但未提供 --api-key 或 YOUTUBE_API_KEY 环境变量。")
        sys.exit(1)

    today = datetime.date.today().isoformat()
    out_root = Path("output") / f"{today}_{args.category}"
    out_root.mkdir(parents=True, exist_ok=True)

    all_candidates: List[Dict[str, Any]] = []
    targets: List[Dict[str, Any]] = []

    if args.manual_only:
        targets = load_manual_links(Path(args.manual_file))
        if not targets:
            print("[提示] manual_links.txt 里没有有效链接，请先填入视频 URL。")
            sys.exit(0)
    else:
        config_path = Path(args.config)
        if not config_path.exists():
            print(f"[错误] 找不到配置文件：{config_path}")
            sys.exit(1)
        config = json.loads(config_path.read_text(encoding="utf-8"))
        all_candidates = scan_channels(
            config=config,
            category=args.category,
            recent_count=args.recent,
            check_latest=args.check_latest,
            min_views=args.min_views,
            include_shorts=args.include_shorts,
            engine=engine,
            api_key=api_key,
        )
        if args.per_category > 0:
            # 按赛道均衡选取，保证每个领域都有代表性爆款入选
            targets = []
            cat_order = list(config.keys()) if args.category == "all" else [args.category]
            for cat_key in cat_order:
                cat_items = [c for c in all_candidates if c.get("category") == cat_key]
                targets.extend(cat_items[: args.per_category])
        else:
            targets = all_candidates[: args.top]

        manual_extra = load_manual_links(Path(args.manual_file))
        if manual_extra:
            print(f"\n[提示] 检测到 manual_links.txt 中有 {len(manual_extra)} 条手动链接，已一并加入拉片。")
            targets.extend(manual_extra)

    if not targets:
        print("\n[结果] 未筛选出符合条件的爆款视频，可尝试调低 --min-views 或更换赛道。")
        sys.exit(0)

    results: List[Dict[str, Any]] = []
    for idx, item in enumerate(targets, 1):
        folder_name = f"top_{idx:02d}_{sanitize_filename(item.get('id', str(idx)), 20)}"
        item_dir = out_root / folder_name
        if engine == "api":
            enriched = api_deep_analyze_video(item, item_dir, api_key=api_key)
        else:
            enriched = ytdlp_deep_analyze_video(item, item_dir, skip_frames=args.skip_frames)
        enriched["folder_name"] = folder_name
        results.append(enriched)

    write_summary_report(out_root, results, all_candidates, engine=engine)
    zip_path = pack_zip(out_root)

    print("\n" + "=" * 60)
    print(f"全部完成！引擎：{engine}，共拉片 {len(results)} 条爆款视频。")
    print(f"汇总报告：{out_root / 'summary.md'}")
    print(f"成品压缩包：{zip_path}")
    print("=" * 60)


if __name__ == "__main__":
    main()
