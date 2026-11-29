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


# =====================================================================
# 飞书自建应用完整通道：自动建飞书云文档 + 写入正文 + 授权 + 私聊双按钮卡片
# =====================================================================


def feishu_api_request(
    method: str,
    path: str,
    token: str = "",
    payload: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """调用飞书开放平台 REST API"""
    url = f"https://open.feishu.cn{path}"
    headers = {"Content-Type": "application/json; charset=utf-8"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as resp:
        res = json.loads(resp.read().decode("utf-8", errors="replace"))
    if res.get("code", 0) != 0:
        raise RuntimeError(f"飞书接口 {path} 返回错误：{res.get('code')} - {res.get('msg')}")
    return res


def feishu_get_tenant_token(app_id: str, app_secret: str) -> str:
    """获取飞书自建应用 tenant_access_token"""
    res = feishu_api_request(
        "POST",
        "/open-apis/auth/v3/tenant_access_token/internal",
        payload={"app_id": app_id, "app_secret": app_secret},
    )
    return res["tenant_access_token"]


def md_to_feishu_blocks(md_text: str, subtitle: str = "", pr_url: str = "") -> list[Dict[str, Any]]:
    """将 Markdown 正文转为飞书 Docx 标准块（支持二级标题、引用块、普通段落）"""
    # 剥离顶部 YAML Frontmatter
    body = re.sub(r"^---\s*\n.*?\n---\s*\n?", "", md_text, count=1, flags=re.DOTALL).strip()
    blocks: list[Dict[str, Any]] = []

    def make_text_block(content: str, block_type: int = 2, key: str = "text") -> Dict[str, Any]:
        clean = re.sub(r"\*\*(.*?)\*\*", r"\1", content).strip()
        return {
            "block_type": block_type,
            key: {"elements": [{"text_run": {"content": clean[:1800]}}]},
        }

    # 顶部插入导语与 PR 签发链接说明
    if subtitle:
        blocks.append(make_text_block(f"导语：{subtitle}", block_type=15, key="quote"))
    if pr_url:
        blocks.append(make_text_block(f"GitHub PR 签发地址：{pr_url}"))

    # 按空行切分 Markdown 块
    for chunk in re.split(r"\n\s*\n", body):
        chunk = chunk.strip()
        if not chunk:
            continue
        if chunk.startswith("### "):
            blocks.append(make_text_block(chunk[4:].strip(), block_type=5, key="heading3"))
        elif chunk.startswith("## "):
            blocks.append(make_text_block(chunk[3:].strip(), block_type=4, key="heading2"))
        elif chunk.startswith("# "):
            blocks.append(make_text_block(chunk[2:].strip(), block_type=3, key="heading1"))
        elif chunk.startswith(">"):
            quote_text = " ".join(line.lstrip("> ").strip() for line in chunk.splitlines())
            blocks.append(make_text_block(quote_text, block_type=15, key="quote"))
        else:
            para = " ".join(line.strip() for line in chunk.splitlines())
            blocks.append(make_text_block(para, block_type=2, key="text"))

    return blocks


def feishu_create_doc_and_notify(
    app_id: str,
    app_secret: str,
    receive_id: str,
    article_title: str,
    subtitle: str,
    category: str,
    word_count: int,
    md_text: str,
    pr_url: str,
    branch_name: str,
) -> Optional[str]:
    """完整飞书自建应用流程：建云文档 -> 写全文 -> 授权可编辑 -> 发私聊/群双按钮审稿卡片"""
    try:
        token = feishu_get_tenant_token(app_id, app_secret)
    except Exception as e:
        print(f"  [警告] 获取飞书应用 Token 失败：{e}")
        return None

    doc_url = ""
    # 1. 创建飞书云文档并写入完整正文
    try:
        doc_res = feishu_api_request(
            "POST",
            "/open-apis/docx/v1/documents",
            token=token,
            payload={"title": f"[待签发] {article_title}"},
        )
        doc_id = doc_res["data"]["document"]["document_id"]
        doc_url = f"https://feishu.cn/docx/{doc_id}"

        blocks = md_to_feishu_blocks(md_text, subtitle=subtitle, pr_url=pr_url)
        # 飞书单次接口最多写入 50 个 block，自动分批写入
        for i in range(0, len(blocks), 45):
            batch = blocks[i : i + 45]
            feishu_api_request(
                "POST",
                f"/open-apis/docx/v1/documents/{doc_id}/blocks/{doc_id}/children",
                token=token,
                payload={"children": batch},
            )
        print(f"-> 飞书云文档已创建并写入全文：{doc_url}")

        # 2. 授予接收人编辑权限（若 receive_id 为个人 open_id）
        if receive_id.startswith("ou_"):
            try:
                feishu_api_request(
                    "POST",
                    f"/open-apis/drive/v1/permissions/{doc_id}/members?type=docx&need_notification=false",
                    token=token,
                    payload={
                        "member_type": "openid",
                        "member_id": receive_id,
                        "perm": "full_access",
                    },
                )
            except Exception as perm_err:
                print(f"  [提示] 文档自动授权未生效（可在应用权限开启 drive:permission）：{perm_err}")
    except Exception as e:
        print(f"  [警告] 创建/写入飞书云文档失败（将继续发送飞书审稿卡片）：{e}")

    # 3. 发送飞书交互卡片（私聊 ou_ 或群聊 oc_ 自动识别）
    receive_type = "chat_id" if receive_id.startswith("oc_") else "open_id"
    now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")

    actions = []
    if doc_url:
        actions.append(
            {
                "tag": "button",
                "text": {"tag": "plain_text", "content": "📄 在飞书云文档中审阅全文"},
                "type": "primary",
                "url": doc_url,
            }
        )
    if pr_url:
        actions.append(
            {
                "tag": "button",
                "text": {"tag": "plain_text", "content": "🚀 打开 GitHub PR 一键签发"},
                "type": "default" if doc_url else "primary",
                "url": pr_url,
            }
        )

    card_obj = {
        "header": {
            "title": {"tag": "plain_text", "content": "📰 Margin & Myth 新稿待总编签发"},
            "template": "carmine",
        },
        "elements": [
            {
                "tag": "markdown",
                "content": (
                    f"**标题**：{article_title}\n"
                    f"**导语**：{subtitle or '（详见飞书云文档全文）'}\n"
                    f"**栏目**：{category}  |  **约字数**：{word_count} 词  |  **分支**：`{branch_name}`\n"
                    f"**提交时间**：{now_str}"
                ),
            },
            {"tag": "hr"},
            {"tag": "action", "actions": actions},
        ],
    }

    try:
        feishu_api_request(
            "POST",
            f"/open-apis/im/v1/messages?receive_id_type={receive_type}",
            token=token,
            payload={
                "receive_id": receive_id,
                "msg_type": "interactive",
                "content": json.dumps(card_obj, ensure_ascii=False),
            },
        )
        print("-> 飞书私聊/群审稿卡片已成功发送！")
    except Exception as e:
        print(f"  [警告] 发送飞书应用卡片失败：{e}")

    return doc_url or None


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
    parser.add_argument(
        "--feishu-app-id",
        default="",
        help="飞书自建应用 App ID（也可通过环境变量 FEISHU_APP_ID 传入）",
    )
    parser.add_argument(
        "--feishu-app-secret",
        default="",
        help="飞书自建应用 App Secret（也可通过环境变量 FEISHU_APP_SECRET 传入）",
    )
    parser.add_argument(
        "--feishu-receive-id",
        default="",
        help="飞书接收人 open_id（ou_开头）或群 chat_id（oc_开头）（也可通过 FEISHU_RECEIVE_ID 传入）",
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

        # 5. 发送飞书（自建应用云文档+私聊卡片 / 群Webhook）与/或微信（Server酱）审稿提醒
        notified = False
        f_app_id = (args.feishu_app_id or os.environ.get("FEISHU_APP_ID", "")).strip()
        f_app_secret = (args.feishu_app_secret or os.environ.get("FEISHU_APP_SECRET", "")).strip()
        f_receive_id = (args.feishu_receive_id or os.environ.get("FEISHU_RECEIVE_ID", "")).strip()
        if f_app_id and f_app_secret and f_receive_id:
            feishu_create_doc_and_notify(
                app_id=f_app_id,
                app_secret=f_app_secret,
                receive_id=f_receive_id,
                article_title=article_title,
                subtitle=subtitle,
                category=category,
                word_count=word_count,
                md_text=md_text,
                pr_url=pr_url,
                branch_name=branch_name,
            )
            notified = True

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
            notified = True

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
            notified = True

        if not notified:
            print("-> 未配置飞书或 Server酱通知参数，跳过即时消息推送。")

        print("\n" + "=" * 60)
        print("交稿完成！总编只需打开 PR 审阅并点 Merge 即可全球上线：")
        print(pr_url)
        print("=" * 60)
    finally:
        shutil.rmtree(tmp_root, ignore_errors=True)


if __name__ == "__main__":
    main()
