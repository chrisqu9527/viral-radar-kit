#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
云主机线索一键推送至内容中台（https://hub.chrisqulab.com）
零第三方依赖（纯 Python 标准库），专为网页版 Gemini 云主机定时任务（Scheduled Actions）设计。

用法：
1. 采集前先查已有线索避重：
   export HUB_TOKEN="你的中台HUB_TOKEN"
   python submit_leads.py --account "C叔聊历史" --fetch-recent

2. 采集完成后，将本地 JSON 文件一次性批量推入中台：
   export HUB_TOKEN="你的中台HUB_TOKEN"
   python submit_leads.py --file ./history_leads.json --account "C叔聊历史"
"""

import argparse
import datetime
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List


DEFAULT_HUB_URL = "https://hub.chrisqulab.com"
VALID_HISTORY_CATS = {"考古文博", "历史上的今天", "诗词人物", "古今对照"}


def api_request(
    url: str,
    token: str,
    method: str = "GET",
    payload: Dict[str, Any] | None = None,
) -> Dict[str, Any]:
    """发送带 Bearer Token 与显式 User-Agent 的中台 API 请求（防止 Cloudflare 403）。"""
    data = None
    headers = {
        "Authorization": f"Bearer {token}",
        "User-Agent": "ViralRadarHubLeads/1.0",
        "Accept": "application/json",
    }
    if payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json; charset=utf-8"

    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=45) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            return json.loads(raw) if raw else {"ok": True}
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"中台接口 {url} 返回 HTTP {e.code}：{err_body[:400]}")


def fetch_recent(hub_url: str, token: str, account: str, limit: int = 50) -> None:
    """拉取中台指定频道最近的线索与文章标题，供 Gemini 采集前避重。"""
    q_acct = urllib.parse.quote(account)
    leads_res = api_request(f"{hub_url.rstrip('/')}/api/leads?account={q_acct}", token=token, method="GET")
    leads = leads_res.get("leads") or []
    print(f"# 频道「{account}」近期已有线索（共 {len(leads)} 条，展示最近 {min(limit, len(leads))} 条）：")
    for it in leads[:limit]:
        cat = (it.get("extra") or {}).get("category") or it.get("source") or ""
        print(f"- [{cat}] {it.get('title', '').strip()}")
    if not leads:
        print("（当前暂无历史线索，可直接放开采集）")


def normalize_items(raw_items: List[Dict[str, Any]], source: str, account: str) -> List[Dict[str, Any]]:
    """校验并规范化线索数组，适配内容中台 /api/leads/import 结构。"""
    now_hm = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=8)).strftime("%m-%d %H:%M")
    items: List[Dict[str, Any]] = []
    seen = set()

    for row in raw_items:
        if not isinstance(row, dict):
            continue
        title = str(row.get("title") or "").strip()
        summary = str(row.get("summary") or "").strip()
        if not title or not summary:
            continue

        url = str(row.get("url") or "").strip()
        if url and not re.match(r"^https?://", url):
            url = ""

        dedup_key = url or title
        if dedup_key in seen:
            continue
        seen.add(dedup_key)

        extra = dict(row.get("extra") or {})
        cat = str(row.get("category") or extra.get("category") or extra.get("kind") or "").strip()
        if account == "C叔聊历史" and cat not in VALID_HISTORY_CATS:
            cat = "诗词人物"
        who = str(row.get("who") or extra.get("who") or cat or "Gemini 云主机").strip()[:32]

        extra.update({
            "from": extra.get("from") or "Gemini 云主机历史雷达",
            "category": cat,
            "kind": cat,
            "who": who,
        })

        items.append({
            "source": str(row.get("source") or source).strip() or source,
            "title": title[:120],
            "url": url,
            "summary": summary[:500],
            "published_at": str(row.get("published_at") or now_hm).strip(),
            "extra": extra,
        })
    return items


def main() -> int:
    parser = argparse.ArgumentParser(description="将云主机采集的线索批量导入内容中台")
    parser.add_argument("--file", help="线索 JSON 文件路径（数组或含 items 字段的对象）")
    parser.add_argument("--account", default="C叔聊历史", help="目标频道名（默认：C叔聊历史）")
    parser.add_argument("--source", default="history_gemini", help="默认线索来源标识（默认：history_gemini）")
    parser.add_argument("--hub-url", default=os.environ.get("HUB_URL", DEFAULT_HUB_URL), help="内容中台地址")
    parser.add_argument("--fetch-recent", action="store_true", help="仅拉取中台已有线索标题用于避重")
    parser.add_argument("--limit", type=int, default=50, help="--fetch-recent 最多展示条数")
    args = parser.parse_args()

    token = os.environ.get("HUB_TOKEN", "").strip() or os.environ.get("RUNNER_TOKEN", "").strip()
    if not token:
        print("错误：请先设置环境变量 HUB_TOKEN", file=sys.stderr)
        return 1

    if args.fetch_recent:
        fetch_recent(args.hub_url, token, args.account, args.limit)
        return 0

    if not args.file:
        print("错误：请指定 --file <leads.json> 或使用 --fetch-recent", file=sys.stderr)
        return 1

    fp = Path(args.file)
    if not fp.is_file():
        print(f"错误：找不到线索文件 {fp}", file=sys.stderr)
        return 1

    parsed = json.loads(fp.read_text(encoding="utf-8"))
    raw_items = parsed.get("items") if isinstance(parsed, dict) else parsed
    if not isinstance(raw_items, list):
        print("错误：JSON 内容必须是数组或包含 items 数组的对象", file=sys.stderr)
        return 1

    items = normalize_items(raw_items, source=args.source, account=args.account)
    if not items:
        print("错误：没有校验通过的有效线索（每条必须包含 title 和 summary）", file=sys.stderr)
        return 1

    import_url = f"{args.hub_url.rstrip('/')}/api/leads/import"
    res = api_request(
        import_url,
        token=token,
        method="POST",
        payload={"account": args.account, "items": items},
    )
    if not res.get("ok", True):
        print(f"导入失败：{res}", file=sys.stderr)
        return 1

    added = res.get("added", len(items))
    print(f"✅ 已推送 {len(items)} 条线索到「{args.account}」（新增入库 {added} 条，重复自动跳过）")
    for idx, it in enumerate(items, start=1):
        print(f"  {idx:02d}. [{it['extra'].get('category', '')}] {it['title']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
