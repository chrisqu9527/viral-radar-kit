#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
全网多维情报雷达（零第三方依赖，纯 Python 标准库）
覆盖四大非 YouTube 稳定信源：
1. 英文主流财经/科技媒体官方 RSS（FT / Economist / CNBC / Ars Technica / The Verge）
2. 顶级 Substack 与独立商业专栏 RSS（SemiAnalysis / Stratechery / Not Boring / Doomberg / Noahpinion）
3. Hacker News 官方 API 热帖（硅谷前沿商业与技术争议）
4. 美国 SEC EDGAR 官方财报与 8-K/10-K/10-Q 重大异动监控

输出：output/YYYY-MM-DD_intel/intel_brief.md，可直接交给 Gemini 与 YouTube 雷达交叉碰撞选题。
"""

import argparse
import datetime
import json
import os
import re
import time
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Dict, List


def http_get_bytes(
    url: str,
    user_agent: str = "Mozilla/5.0 (compatible; MarginMythRadar/1.0)",
    timeout: int = 18,
    extra_headers: Dict[str, str] | None = None,
) -> bytes:
    """发起标准 HTTPS GET 请求并返回字节流（带一次重试）"""
    headers = {"User-Agent": user_agent}
    if extra_headers:
        headers.update(extra_headers)
    last_err = None
    for attempt in range(2):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except Exception as e:
            last_err = e
            if attempt == 0:
                time.sleep(1.0)
    raise last_err if last_err else RuntimeError("请求失败")


def strip_html(text: str, max_len: int = 180) -> str:
    """清理摘要中的 HTML 标签并截断"""
    cleaned = re.sub(r"<[^>]+>", " ", text or "")
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return (cleaned[:max_len] + "...") if len(cleaned) > max_len else cleaned


def parse_rss_feed(url: str, limit: int = 5) -> List[Dict[str, str]]:
    """兼容 RSS 2.0 与 Atom 格式的零依赖解析器"""
    raw = http_get_bytes(url)
    root = ET.fromstring(raw)
    items: List[Dict[str, str]] = []

    # RSS 2.0 (<channel><item>)
    rss_items = root.findall(".//item")
    if rss_items:
        for it in rss_items[:limit]:
            title = (it.findtext("title") or "").strip()
            link = (it.findtext("link") or "").strip()
            pub = (it.findtext("pubDate") or "").strip()
            desc = strip_html(it.findtext("description") or "")
            if title:
                items.append({"title": title, "link": link, "date": pub, "summary": desc})
        return items

    # Atom (<feed><entry>)
    ns = {"atom": "http://www.w3.org/2005/Atom"}
    entries = root.findall(".//atom:entry", ns) or root.findall(".//entry")
    for en in entries[:limit]:
        title = (en.findtext("atom:title", namespaces=ns) or en.findtext("title") or "").strip()
        link_el = en.find("atom:link", ns) if en.find("atom:link", ns) is not None else en.find("link")
        link = link_el.attrib.get("href", "").strip() if link_el is not None else ""
        pub = (
            en.findtext("atom:published", namespaces=ns)
            or en.findtext("atom:updated", namespaces=ns)
            or en.findtext("published")
            or ""
        ).strip()
        desc = strip_html(
            en.findtext("atom:summary", namespaces=ns)
            or en.findtext("atom:content", namespaces=ns)
            or en.findtext("summary")
            or ""
        )
        if title:
            items.append({"title": title, "link": link, "date": pub[:10], "summary": desc})
    return items


def fetch_hacker_news(cfg: Dict[str, Any]) -> List[Dict[str, Any]]:
    """拉取 Hacker News 高赞热帖"""
    if not cfg.get("enabled", True):
        return []
    print("-> 正在扫描 Hacker News 热榜 ...")
    ids_raw = http_get_bytes("https://hacker-news.firebaseio.com/v0/topstories.json")
    top_ids = json.loads(ids_raw.decode("utf-8"))[: cfg.get("top_scan_limit", 35)]
    min_score = cfg.get("min_score", 180)
    max_out = cfg.get("max_output", 10)

    stories: List[Dict[str, Any]] = []
    for sid in top_ids:
        try:
            item_raw = http_get_bytes(f"https://hacker-news.firebaseio.com/v0/item/{sid}.json", timeout=10)
            item = json.loads(item_raw.decode("utf-8"))
            if not item or item.get("type") != "story":
                continue
            score = int(item.get("score") or 0)
            if score < min_score:
                continue
            stories.append(
                {
                    "title": item.get("title", ""),
                    "score": score,
                    "comments": int(item.get("descendants") or 0),
                    "url": item.get("url") or f"https://news.ycombinator.com/item?id={sid}",
                    "hn_url": f"https://news.ycombinator.com/item?id={sid}",
                }
            )
        except Exception:
            continue

    stories.sort(key=lambda x: x["score"], reverse=True)
    return stories[:max_out]


def fetch_sec_filings(cfg: Dict[str, Any]) -> List[Dict[str, str]]:
    """拉取重点美股公司在 SEC EDGAR 近 N 天内的重大公告（8-K/10-K/10-Q/S-1）"""
    if not cfg.get("enabled", True):
        return []
    print("-> 正在扫描 SEC EDGAR 重大财报与 8-K 异动 ...")
    ua = cfg.get("user_agent", "MarginAndMyth editorial@marginandmyth.com")
    lookback = int(cfg.get("lookback_days", 14))
    target_forms = set(cfg.get("forms", ["8-K", "10-K", "10-Q", "20-F", "S-1"]))
    cutoff = (datetime.date.today() - datetime.timedelta(days=lookback)).isoformat()

    filings: List[Dict[str, str]] = []
    for comp in cfg.get("watchlist", []):
        cik = comp["cik"].zfill(10)
        url = f"https://data.sec.gov/submissions/CIK{cik}.json"
        try:
            raw = http_get_bytes(url, user_agent=ua, timeout=15)
            data = json.loads(raw.decode("utf-8"))
            recent = data.get("filings", {}).get("recent", {})
            forms = recent.get("form", [])
            dates = recent.get("filingDate", [])
            acc_nums = recent.get("accessionNumber", [])
            prim_docs = recent.get("primaryDocument", [])
            descs = recent.get("primaryDocDescription", [])

            for form, fdate, acc, pdoc, desc in zip(forms, dates, acc_nums, prim_docs, descs):
                if fdate < cutoff:
                    break
                if form in target_forms:
                    acc_clean = acc.replace("-", "")
                    doc_url = f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{acc_clean}/{pdoc}"
                    filings.append(
                        {
                            "ticker": comp["ticker"],
                            "name": comp["name"],
                            "form": form,
                            "date": fdate,
                            "desc": desc or form,
                            "url": doc_url,
                        }
                    )
            time.sleep(0.15)  # 严格遵守 SEC 限频规范
        except Exception as e:
            print(f"  [警告] 拉取 SEC {comp['ticker']} 失败：{e}")
    filings.sort(key=lambda x: x["date"], reverse=True)
    return filings


def fetch_x_invest_radar(cfg: Dict[str, Any]) -> List[Dict[str, Any]]:
    """拉取自有 Grok Bot × X 平台高分实时异动信号（invest.chrisqulab.com）"""
    if not cfg.get("enabled", True):
        return []
    api_url = (os.environ.get("INVEST_RADAR_API_URL") or cfg.get("api_url") or "").strip()
    site_token = (os.environ.get("INVEST_RADAR_SITE_TOKEN") or "").strip()
    license_code = (os.environ.get("INVEST_RADAR_LICENSE_CODE") or "").strip()
    if not api_url:
        return []

    print("-> 正在拉取 Grok Bot × X 平台一手实时异动信号 ...")
    headers: Dict[str, str] = {"Accept": "application/json"}
    if site_token:
        headers["X-Site-Token"] = site_token
    if license_code:
        headers["X-License-Code"] = license_code

    try:
        raw = http_get_bytes(api_url, timeout=15, extra_headers=headers)
        data = json.loads(raw.decode("utf-8"))
        items = data.get("items", []) if isinstance(data, dict) else []
        max_out = int(cfg.get("max_output", 10))
        return items[:max_out]
    except Exception as e:
        print(f"  [提示] 拉取 X 投资早鸟哨兵信号未生效（如需访问口令请设置 INVEST_RADAR_SITE_TOKEN）：{e}")
        return []


def main() -> None:
    parser = argparse.ArgumentParser(description="全网多维情报雷达（RSS + Substack + HN + SEC）")
    parser.add_argument("--config", default="sources.json", help="信源配置文件路径")
    parser.add_argument("--per-feed", type=int, default=4, help="每个 RSS 源抓取最新几条（默认 4）")
    args = parser.parse_args()

    cfg_path = Path(args.config)
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))

    today = datetime.date.today().isoformat()
    out_dir = Path("output") / f"{today}_intel"
    out_dir.mkdir(parents=True, exist_ok=True)

    lines: List[str] = [
        f"# 全网多维财经与科技情报简报（{today}）",
        "",
        "供与 YouTube 爆款雷达交叉比对，捕捉一手 X 平台异动、财报公告、硅谷争议与顶级专栏视角。",
        "",
    ]

    # 0. Grok Bot × X 平台一手实时异动信号（比 YouTube 快 24–48 小时，置顶供抢首发）
    x_signals = fetch_x_invest_radar(cfg.get("x_invest_radar", {}))
    if x_signals:
        lines.extend(["## 零、Grok Bot × X 平台一手实时异动信号（抢占首发热点）", ""])
        for sig in x_signals:
            score = sig.get("score", "")
            market = sig.get("market", "")
            sector = sig.get("sector", "")
            title = sig.get("title", "未命名信号")
            summary = sig.get("summary_free", "")
            deep = sig.get("deep_analysis", "")
            src_url = sig.get("source_url", "")
            tickers = ", ".join(sig.get("tickers", []) or [])
            meta_parts = [p for p in [f"评分 {score}/5" if score else "", market, sector, f"标的: {tickers}" if tickers else ""] if p]
            meta_str = " | ".join(meta_parts)
            title_md = f"[{title}]({src_url})" if src_url else title
            lines.append(f"- **{meta_str}** — {title_md}")
            if summary:
                lines.append(f"  - 摘要：{summary}")
            if deep:
                lines.append(f"  - 深度逻辑：{deep[:280]}")
        lines.append("")

    # 1. Substack 与独立商业专栏（含金量最高）
    lines.extend(["## 一、顶级 Substack 与独立商业专栏最新长文", ""])
    for src in cfg.get("rss_substack", []):
        print(f"-> 扫描专栏：{src['name']} ...")
        try:
            items = parse_rss_feed(src["url"], limit=args.per_feed)
            lines.append(f"### {src['name']}（{src['focus']}）")
            for it in items:
                lines.append(f"- [{it['title']}]({it['link']}) — {it['summary']}")
            lines.append("")
        except Exception as e:
            print(f"  [警告] 抓取 {src['name']} 失败：{e}")

    # 2. SEC EDGAR 重点美股财报与 8-K 异动
    sec_list = fetch_sec_filings(cfg.get("sec_edgar", {}))
    lines.extend(["## 二、美国 SEC EDGAR 近期重大公告（8-K / 10-K / 10-Q）", ""])
    if sec_list:
        for f in sec_list[:20]:
            lines.append(
                f"- **{f['date']}** | `{f['ticker']}` ({f['name']}) | **{f['form']}** — [{f['desc']}]({f['url']})"
            )
    else:
        lines.append("- 近 14 天监控池内暂无重点 8-K/10-K/10-Q 更新。")
    lines.append("")

    # 3. Hacker News 硅谷高赞热议
    hn_list = fetch_hacker_news(cfg.get("hacker_news", {}))
    lines.extend(["## 三、Hacker News 硅谷高赞热帖", ""])
    for st in hn_list:
        lines.append(
            f"- **{st['score']} pts / {st['comments']} 评论** | [{st['title']}]({st['url']}) ([HN讨论]({st['hn_url']}))"
        )
    lines.append("")

    # 4. 英文主流财经与科技媒体
    lines.extend(["## 四、英文主流财经与科技媒体头条", ""])
    for src in cfg.get("rss_mainstream", []):
        print(f"-> 扫描媒体：{src['name']} ...")
        try:
            items = parse_rss_feed(src["url"], limit=args.per_feed)
            lines.append(f"### {src['name']}")
            for it in items:
                lines.append(f"- [{it['title']}]({it['link']})")
            lines.append("")
        except Exception as e:
            print(f"  [警告] 抓取 {src['name']} 失败：{e}")

    out_file = out_dir / "intel_brief.md"
    out_file.write_text("\n".join(lines), encoding="utf-8")
    print("\n" + "=" * 60)
    print(f"全网多维情报简报已生成：{out_file}")
    print("=" * 60)


if __name__ == "__main__":
    main()
