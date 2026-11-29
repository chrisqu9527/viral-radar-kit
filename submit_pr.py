#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
云端编辑部一键交稿脚本（零第三方依赖，纯 Python 标准库）
功能：
1. 将云主机写好的杂志文章 <slug>.md 推送到目标杂志仓库的独立草稿分支（draft/YYYY-MM-DD-<slug>）
2. 调用 GitHub REST API 自动创建 Pull Request（审稿签发单），把备选标题与 fact-sheet 附在 PR 说明里
3. 自动发送飞书群交互卡片提醒总编审阅并一键 Merge 上线，彻底告别手动 zip 打包
"""

import argparse
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, Optional


def run_git(cmd: list[str], cwd: Path) -> str:
    """执行 git 命令并在失败时抛出清晰错误"""
    proc = subprocess.run(
        cmd,
        cwd=str(cwd),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if proc.returncode != 0:
        raise RuntimeError(f"命令失败：{' '.join(cmd)}\n{proc.stderr.strip()}")
    return proc.stdout.strip()


def parse_frontmatter(md_text: str) -> Dict[str, str]:
    """极简解析 Markdown 顶部 YAML Frontmatter 中的核心字段"""
    meta: Dict[str, str] = {}
    m = re.match(r"^---\s*\n(.*?)\n---", md_text, flags=re.DOTALL)
    if not m:
        return meta
    for line in m.group(1).splitlines():
        kv = re.match(r'^([A-Za-z0-9_]+)\s*:\s*"?([^"\n]+)"?\s*$', line.strip())
        if kv:
            meta[kv.group(1)] = kv.group(2).strip()
    return meta


def sanitize_slug(name: str) -> str:
    """规范化文章 slug"""
    s = re.sub(r"[^a-zA-Z0-9-]+", "-", name.lower()).strip("-")
    return s or "new-dispatch"


def create_github_pr(
    repo: str,
    token: str,
    head_branch: str,
    base_branch: str,
    title: str,
    body: str,
) -> Dict[str, Any]:
    """调用 GitHub REST API 创建 Pull Request"""
    url = f"https://api.github.com/repos/{repo}/pulls"
    payload = json.dumps(
        {
            "title": title,
            "head": head_branch,
            "base": base_branch,
            "body": body,
        }
    ).encode("utf-8")

    req = urllib.request.Request(
        url,
        data=payload,
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "Content-Type": "application/json",
            "User-Agent": "ViralRadarKit/3.1",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"创建 GitHub PR 失败（HTTP {e.code}）：{err_body[:400]}")


def send_feishu_card(
    webhook_url: str,
    article_title: str,
    category: str,
    word_count: int,
    pr_url: str,
    branch_name: str,
    subtitle: str = "",
) -> bool:
    """向飞书群自定义机器人发送交互卡片提醒总编签发"""
    now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    card_payload = {
        "msg_type": "interactive",
        "card": {
            "header": {
                "title": {
                    "tag": "plain_text",
                    "content": "📰 Margin & Myth 新稿待总编签发",
                },
                "template": "carmine",
            },
            "elements": [
                {
                    "tag": "markdown",
                    "content": (
                        f"**标题**：{article_title}\n"
                        f"**导语**：{subtitle or '（详见 PR 正文）'}\n"
                        f"**栏目**：{category}  |  **约字数**：{word_count} 词  |  **分支**：`{branch_name}`\n"
                        f"**提交时间**：{now_str}"
                    ),
                },
                {"tag": "hr"},
                {
                    "tag": "action",
                    "actions": [
                        {
                            "tag": "button",
                            "text": {
                                "tag": "plain_text",
                                "content": "打开 GitHub PR 预览并一键签发上线",
                            },
                            "type": "primary",
                            "url": pr_url,
                        }
                    ],
                },
            ],
        },
    }

    data = json.dumps(card_payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        webhook_url,
        data=data,
        method="POST",
        headers={"Content-Type": "application/json; charset=utf-8"},
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            res = json.loads(resp.read().decode("utf-8", errors="replace"))
            if res.get("code", 0) == 0 or res.get("StatusCode", 0) == 0:
                print("-> 飞书审稿卡片已成功发送！")
                return True
            print(f"  [警告] 飞书返回异常：{res}")
            return False
    except Exception as e:
        print(f"  [警告] 发送飞书提醒失败：{e}")
        return False


def send_serverchan_wechat(
    sendkey_or_url: str,
    article_title: str,
    category: str,
    word_count: int,
    pr_url: str,
    branch_name: str,
    subtitle: str = "",
) -> bool:
    """通过 Server酱向个人微信发送 Markdown 审稿提醒（支持传入 SendKey 或完整 .send URL）"""
    raw = sendkey_or_url.strip()
    if raw.startswith("http://") or raw.startswith("https://"):
        url = raw
    else:
        url = f"https://sctapi.ftqq.com/{raw}.send"

    now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    # Server酱 title 最大 32 字符
    short_title = f"新稿待审：{article_title}"[:32]
    desp = (
        f"### 📰 Margin & Myth 新稿待总编签发\n\n"
        f"- **文章标题**：{article_title}\n\n"
        f"- **导语**：{subtitle or '（详见 PR 正文）'}\n\n"
        f"- **栏目 / 字数**：{category} · 约 {word_count} 词\n\n"
        f"- **草稿分支**：`{branch_name}`\n\n"
        f"- **提交时间**：{now_str}\n\n"
        f"---\n\n"
        f"👉 **[点击打开 GitHub PR 预览排版并一键 Merge 上线]({pr_url})**"
    )

    body = urllib.parse.urlencode({"title": short_title, "desp": desp}).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        method="POST",
        headers={"Content-Type": "application/x-www-form-urlencoded; charset=utf-8"},
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            res = json.loads(resp.read().decode("utf-8", errors="replace"))
            if res.get("code", 0) == 0:
                print("-> 微信（Server酱）审稿提醒已成功发送！")
                return True
            print(f"  [警告] Server酱返回异常：{res}")
            return False
    except Exception as e:
        print(f"  [警告] 发送 Server酱微信提醒失败：{e}")
        return False


def main() -> None:
    parser = argparse.ArgumentParser(description="云主机一键向杂志仓库提交 PR 并推送飞书提醒")
    parser.add_argument("--article", required=True, help="写好的杂志文章 .md 文件路径")
    parser.add_argument("--fact-sheet", default="", help="可选：前置 fact-sheet.md 文件路径")
    parser.add_argument("--titles", default="", help="可选：备选标题 titles.md 文件路径")
    parser.add_argument(
        "--repo",
        default="chrisqu9527/margin-myth-magazine",
        help="目标杂志 GitHub 仓库（格式 owner/repo）",
    )
    parser.add_argument("--base", default="main", help="目标主分支名称（默认 main）")
    parser.add_argument(
        "--github-token",
        default="",
        help="GitHub Fine-grained Token（也可通过环境变量 GITHUB_TOKEN 传入）",
    )
    parser.add_argument(
        "--feishu-webhook",
        default="",
        help="飞书群机器人 Webhook URL（也可通过环境变量 FEISHU_WEBHOOK_URL 传入）",
    )
    parser.add_argument(
        "--serverchan-key",
        default="",
        help="Server酱 SendKey 或推送 URL（也可通过环境变量 SERVERCHAN_KEY 传入，直接推微信）",
    )
    args = parser.parse_args()

    token = (args.github_token or os.environ.get("GITHUB_TOKEN", "")).strip()
    if not token:
        print("[错误] 未提供 --github-token 或 GITHUB_TOKEN 环境变量。")
        sys.exit(1)

    article_path = Path(args.article)
    if not article_path.exists():
        print(f"[错误] 找不到文章文件：{article_path}")
        sys.exit(1)

    md_text = article_path.read_text(encoding="utf-8")
    meta = parse_frontmatter(md_text)
    article_title = meta.get("title") or article_path.stem
    subtitle = meta.get("subtitle", "")
    category = meta.get("category", "Investigations")
    word_count = len(re.findall(r"\b\w+\b", md_text))

    slug = sanitize_slug(article_path.stem)
    today = datetime.date.today().isoformat()
    branch_name = f"draft/{today}-{slug}"

    # 1. 在临时目录克隆目标杂志仓库，避免污染当前工作区
    tmp_root = Path(tempfile.mkdtemp(prefix="mm_pr_"))
    try:
        repo_dir = tmp_root / "magazine"
        auth_url = f"https://x-access-token:{token}@github.com/{args.repo}.git"
        print(f"-> 正在拉取杂志仓库 {args.repo} ...")
        run_git(["git", "clone", "--depth", "1", "-b", args.base, auth_url, str(repo_dir)], tmp_root)

        run_git(["git", "config", "user.name", "Margin & Myth Cloud Desk"], repo_dir)
        run_git(["git", "config", "user.email", "bot@marginandmyth.com"], repo_dir)
        run_git(["git", "checkout", "-b", branch_name], repo_dir)

        # 2. 放入杂志文章与可选的事实底稿
        articles_dir = repo_dir / "src" / "content" / "articles"
        articles_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(article_path, articles_dir / f"{slug}.md")

        pr_body_parts = [
            f"## 📰 新稿签发单：{article_title}",
            f"- **栏目**：`{category}`",
            f"- **导语**：{subtitle}",
            f"- **约字数**：{word_count} 词",
            f"- **文章路径**：`src/content/articles/{slug}.md`",
            "",
        ]

        if args.titles and Path(args.titles).exists():
            titles_text = Path(args.titles).read_text(encoding="utf-8").strip()
            pr_body_parts.extend(["### 备选标题清单", "", titles_text, ""])

        if args.fact_sheet and Path(args.fact_sheet).exists():
            fs_text = Path(args.fact_sheet).read_text(encoding="utf-8").strip()
            notes_dir = repo_dir / "editorial_notes"
            notes_dir.mkdir(exist_ok=True)
            shutil.copy2(Path(args.fact_sheet), notes_dir / f"{slug}-fact-sheet.md")
            pr_body_parts.extend(["### 事实底稿与反方抗辩自检（Fact Sheet）", "", fs_text[:3000], ""])

        # 3. 提交并推送草稿分支
        run_git(["git", "add", "."], repo_dir)
        run_git(["git", "commit", "-m", f"稿件草稿：{article_title}"], repo_dir)
        print(f"-> 正在推送草稿分支 {branch_name} ...")
        run_git(["git", "push", "-u", "origin", branch_name], repo_dir)

        # 4. 自动创建 Pull Request
        print("-> 正在创建 GitHub Pull Request ...")
        pr_res = create_github_pr(
            repo=args.repo,
            token=token,
            head_branch=branch_name,
            base_branch=args.base,
            title=f"[新稿待审] {article_title}",
            body="\n".join(pr_body_parts),
        )
        pr_url = pr_res.get("html_url", "")
        print(f"-> PR 创建成功：{pr_url}")

        # 5. 发送飞书与/或微信（Server酱）审稿提醒
        feishu_url = (args.feishu_webhook or os.environ.get("FEISHU_WEBHOOK_URL", "")).strip()
        if feishu_url and pr_url:
            send_feishu_card(
                webhook_url=feishu_url,
                article_title=article_title,
                category=category,
                word_count=word_count,
                pr_url=pr_url,
                branch_name=branch_name,
                subtitle=subtitle,
            )

        sc_key = (args.serverchan_key or os.environ.get("SERVERCHAN_KEY", "")).strip()
        if sc_key and pr_url:
            send_serverchan_wechat(
                sendkey_or_url=sc_key,
                article_title=article_title,
                category=category,
                word_count=word_count,
                pr_url=pr_url,
                branch_name=branch_name,
                subtitle=subtitle,
            )

        if not feishu_url and not sc_key:
            print("-> 未配置飞书或 Server酱通知参数，跳过即时消息推送。")

        print("\n" + "=" * 60)
        print("交稿完成！总编只需打开 PR 审阅并点 Merge 即可全球上线：")
        print(pr_url)
        print("=" * 60)
    finally:
        shutil.rmtree(tmp_root, ignore_errors=True)


if __name__ == "__main__":
    main()
