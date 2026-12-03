#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
云主机中文内容一键推送至内容中台（https://hub.chrisqulab.com）
零第三方依赖（纯 Python 标准库），专为网页版 Gemini 云主机定时任务设计。

功能：
1. 批量或单篇读取 ./cn_drafts/ 下的中文 Markdown 成稿（支持头条精选 / AI博物志 等频道）
2. 自动附带同名事实底稿（<slug>-fact-sheet.md）与同名封面图（<slug>.png/.jpg/.webp/.svg）
3. 通过 HUB_TOKEN（Bearer）直推至 https://hub.chrisqulab.com/api/articles/import，
   文章直接出现在中台「待推送」看板，方便一键复制富文本发今日头条 / 微信公众号。
"""

import argparse
import datetime
import json
import mimetypes
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List


DEFAULT_HUB_URL = "https://hub.chrisqulab.com"


def parse_frontmatter(md_text: str) -> tuple[Dict[str, str], str]:
    """解析可选的 YAML Frontmatter，返回 (meta, 正文)"""
    meta: Dict[str, str] = {}
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n?", md_text, flags=re.DOTALL)
    if not m:
        return meta, md_text.strip()
    for line in m.group(1).splitlines():
        kv = re.match(r'^([A-Za-z0-9_]+)\s*:\s*"?([^"\n]+)"?\s*$', line.strip())
        if kv:
            meta[kv.group(1)] = kv.group(2).strip()
    body = md_text[m.end() :].strip()
    return meta, body


def extract_title_and_digest(meta: Dict[str, str], body: str, fallback_slug: str) -> tuple[str, str]:
    """提取主标题与导语摘要"""
    title = meta.get("title", "").strip()
    if not title:
        m = re.match(r"^#\s+(.+)$", body, flags=re.MULTILINE)
        if m:
            title = m.group(1).strip()
    if not title:
        title = fallback_slug

    digest = meta.get("subtitle", "").strip() or meta.get("summary", "").strip()
    if not digest:
        for para in re.split(r"\n\s*\n", body):
            clean = para.strip()
            if not clean or clean.startswith("#") or clean.startswith(">") or clean.startswith("---"):
                continue
            digest = re.sub(r"[*_`#]", "", clean).strip()[:120]
            break
    return title, digest or title


def sanitize_id(slug: str, prefix: str = "gm") -> str:
    """生成稳定幂等的文章 ID"""
    clean = re.sub(r"[^a-zA-Z0-9_-]+", "-", slug).strip("-").lower()
    if not clean:
        clean = datetime.datetime.now().strftime("%Y%m%d%H%M%S")
    return f"{prefix}-{clean[:48]}"


def api_request(url: str, token: str, method: str, data: bytes, content_type: str) -> Dict[str, Any]:
    """发送带 Bearer Token 的中台 API 请求"""
    req = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": content_type,
            "User-Agent": "ViralRadarHubSync/1.0",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=45) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            return json.loads(raw) if raw else {"ok": True}
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"中台接口 {url} 返回 HTTP {e.code}：{err_body[:400]}")


def push_one_article(
    article_path: Path,
    hub_url: str,
    token: str,
    account: str,
    layout_tpl: str,
) -> str:
    """将单篇中文文章及同名配图推送至内容中台"""
    raw_text = article_path.read_text(encoding="utf-8")
    meta, body = parse_frontmatter(raw_text)
    slug = article_path.stem
    title, digest = extract_title_and_digest(meta, body, slug)
    today = datetime.date.today().isoformat()
    aid = sanitize_id(f"{today}-{slug}", prefix="gm")

    # 查找可选同名事实底稿
    fact_md = ""
    for cand_name in (f"{slug}-fact-sheet.md", f"{slug}_fact_sheet.md", "fact-sheet.md"):
        fp = article_path.parent / cand_name
        if fp.is_file():
            fact_md = fp.read_text(encoding="utf-8").strip()
            break

    # 查找可选备选标题清单
    alt_titles: List[str] = []
    for cand_name in (f"{slug}-titles.md", "titles.md"):
        tp = article_path.parent / cand_name
        if tp.is_file():
            for ln in tp.read_text(encoding="utf-8").splitlines():
                s = re.sub(r"^[\d\.\-\*\s]+", "", ln).strip()
                if len(s) >= 6:
                    alt_titles.append(s)
            break

    payload: Dict[str, Any] = {
        "id": aid,
        "account": account,
        "status": "待推送",
        "title": title,
        "kind": meta.get("category", "云主机自动采编"),
        "topic_note": f"【来源】Gemini 云主机自动采编（{today}）\n【导语】{digest}",
        "material": fact_md,
        "article_md": body,
        "meta": {
            "title": title,
            "titles": alt_titles[:6] or [title],
            "digest": digest[:120],
            "slug": slug,
        },
        "review_md": "",
        "layout_tpl": layout_tpl,
        "feishu_record": "",
    }

    import_url = f"{hub_url.rstrip('/')}/api/articles/import"
    res = api_request(
        import_url,
        token=token,
        method="POST",
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        content_type="application/json; charset=utf-8",
    )
    if not res.get("ok", True):
        raise RuntimeError(f"导入失败：{res}")
    print(f"-> 已推送文章至中台 [{account}]：{title}（ID: {aid}）")

    # 自动查找并上传同名封面图（若有）与正文配图（<slug>-illus-1.* ~ illus-4.*）
    for ext in (".png", ".jpg", ".jpeg", ".webp", ".svg"):
        img_path = article_path.parent / f"{slug}{ext}"
        if img_path.is_file():
            remote_name = f"cover{ext}"
            mime = mimetypes.guess_type(remote_name)[0] or "application/octet-stream"
            upload_url = f"{hub_url.rstrip('/')}/api/articles/{aid}/files/{remote_name}"
            api_request(
                upload_url,
                token=token,
                method="PUT",
                data=img_path.read_bytes(),
                content_type=mime,
            )
            print(f"   ↳ 已附带上传封面图：{remote_name}")
            break

    for idx in range(1, 5):
        for ext in (".png", ".jpg", ".jpeg", ".webp", ".svg"):
            illus_path = article_path.parent / f"{slug}-illus-{idx}{ext}"
            if illus_path.is_file():
                remote_name = f"illus_{idx}{ext}"
                mime = mimetypes.guess_type(remote_name)[0] or "application/octet-stream"
                upload_url = f"{hub_url.rstrip('/')}/api/articles/{aid}/files/{remote_name}"
                api_request(
                    upload_url,
                    token=token,
                    method="PUT",
                    data=illus_path.read_bytes(),
                    content_type=mime,
                )
                print(f"   ↳ 已附带上传正文配图：{remote_name}")
                break

    return aid


def main() -> None:
    parser = argparse.ArgumentParser(description="将云主机中文成稿一键推送至内容中台 hub.chrisqulab.com")
    parser.add_argument("--article", default="", help="单篇模式：中文文章 .md 文件路径")
    parser.add_argument("--articles-dir", default="", help="批量模式：存放多篇中文 .md 的目录")
    parser.add_argument("--account", default="头条精选", help="目标中台频道名称（如：头条精选 / AI博物志）")
    parser.add_argument("--layout-tpl", default="toutiao-ink", help="排版模板（默认 toutiao-ink）")
    parser.add_argument("--hub-url", default=DEFAULT_HUB_URL, help="内容中台地址")
    parser.add_argument("--hub-token", default="", help="中台 Bearer Token（也可通过 HUB_TOKEN 环境变量传入）")
    args = parser.parse_args()

    token = (args.hub_token or os.environ.get("HUB_TOKEN", "")).strip()
    if not token:
        print("[错误] 未提供 --hub-token 或 HUB_TOKEN 环境变量。", file=sys.stderr)
        sys.exit(1)

    files: List[Path] = []
    if args.articles_dir:
        d = Path(args.articles_dir)
        if not d.is_dir():
            print(f"[错误] 找不到目录：{d}", file=sys.stderr)
            sys.exit(1)
        for p in sorted(d.glob("*.md")):
            ln = p.name.lower()
            if "fact-sheet" in ln or "fact_sheet" in ln or ln.endswith("-titles.md") or ln in ("titles.md", "readme.md"):
                continue
            files.append(p)
    elif args.article:
        p = Path(args.article)
        if not p.is_file():
            print(f"[错误] 找不到文件：{p}", file=sys.stderr)
            sys.exit(1)
        files.append(p)
    else:
        print("[错误] 请指定 --article 或 --articles-dir。", file=sys.stderr)
        sys.exit(1)

    if not files:
        print("[错误] 未找到可推送的中文 .md 文章。", file=sys.stderr)
        sys.exit(1)

    pushed_ids = []
    for fp in files:
        aid = push_one_article(fp, args.hub_url, token, args.account, args.layout_tpl)
        pushed_ids.append(aid)

    print("\n" + "=" * 60)
    print(f"全部推送完成（共 {len(pushed_ids)} 篇）！请打开内容中台审核并一键复制发布：")
    print(args.hub_url)
    print("=" * 60)


if __name__ == "__main__":
    main()
