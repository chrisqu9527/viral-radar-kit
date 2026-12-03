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
            "title": {"tag": "plain_text", "content": "📰 Margin & Myth 新稿已交稿（体检通过将自动上线）"},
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
    parser = argparse.ArgumentParser(description="云主机一键向杂志仓库提交 PR 并推送飞书/微信提醒（支持单篇与批量）")
    parser.add_argument("--article", default="", help="单篇模式：写好的杂志文章 .md 文件路径")
    parser.add_argument(
        "--articles-dir",
        default="",
        help="批量模式：存放多篇待发 .md 文章的目录（自动忽略 fact-sheet/titles，一次性推成 1 个合集 PR，只需点 1 次允许）",
    )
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
    parser.add_argument(
        "--allow-missing-cover",
        action="store_true",
        help="允许无封面图提交（默认强制要求每篇文章附带同名 16:9 封面插画）",
    )
    args = parser.parse_args()

    token = (args.github_token or os.environ.get("GITHUB_TOKEN", "")).strip()
    if not token:
        print("[错误] 未提供 --github-token 或 GITHUB_TOKEN 环境变量。")
        sys.exit(1)

    # 收集待提交文章列表（兼容单篇 --article 与批量 --articles-dir）
    article_files: list[Path] = []
    if args.articles_dir:
        d = Path(args.articles_dir)
        if not d.exists() or not d.is_dir():
            print(f"[错误] 找不到批量稿件目录：{d}")
            sys.exit(1)
        for p in sorted(d.glob("*.md")):
            lower_name = p.name.lower()
            if "fact-sheet" in lower_name or "fact_sheet" in lower_name or lower_name in ("titles.md", "readme.md"):
                continue
            article_files.append(p)
    elif args.article:
        p = Path(args.article)
        if not p.exists():
            print(f"[错误] 找不到文章文件：{p}")
            sys.exit(1)
        article_files.append(p)
    else:
        print("[错误] 请提供 --article <文件路径> 或 --articles-dir <目录路径>。")
        sys.exit(1)

    if not article_files:
        print("[错误] 未找到可提交的杂志文章 .md 文件。")
        sys.exit(1)

    # 强制封面图检查：确保每篇新稿都配有同名 16:9 通俗插画（.svg/.webp/.jpg/.png）
    img_exts = (".svg", ".webp", ".jpg", ".jpeg", ".png")
    if not args.allow_missing_cover:
        missing_covers = []
        for ap in article_files:
            text_head = ap.read_text(encoding="utf-8")[:1500]
            has_inline_cover = "coverImage:" in text_head
            has_sidecar_img = any((ap.parent / f"{ap.stem}{ext}").exists() for ext in img_exts)
            if not has_inline_cover and not has_sidecar_img:
                missing_covers.append(ap.name)
        if missing_covers:
            print(
                f"[错误] 以下文章缺少同名 16:9 封面插画（请先生成 <slug>.svg/.webp/.jpg 放在同目录）：{', '.join(missing_covers)}"
            )
            sys.exit(1)

    parsed_articles: list[Dict[str, Any]] = []
    for ap in article_files:
        text = ap.read_text(encoding="utf-8")
        meta = parse_frontmatter(text)
        parsed_articles.append(
            {
                "path": ap,
                "slug": sanitize_slug(ap.stem),
                "text": text,
                "title": meta.get("title") or ap.stem,
                "subtitle": meta.get("subtitle", ""),
                "category": meta.get("category", "Investigations"),
                "word_count": len(re.findall(r"\b\w+\b", text)),
            }
        )

    is_batch = len(parsed_articles) > 1
    today = datetime.date.today().isoformat()
    if is_batch:
        branch_name = f"draft/{today}-batch-{len(parsed_articles)}-articles"
        pr_title = f"[批量新稿待审 · {len(parsed_articles)}篇] {today} Margin & Myth 精选合集"
    else:
        branch_name = f"draft/{today}-{parsed_articles[0]['slug']}"
        pr_title = f"[新稿待审] {parsed_articles[0]['title']}"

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

        # 2. 拷贝全部文章、同名封面配图（若有）与可选的事实底稿
        articles_dir = repo_dir / "src" / "content" / "articles"
        articles_dir.mkdir(parents=True, exist_ok=True)
        images_dir = repo_dir / "public" / "images" / "articles"
        img_exts = (".webp", ".jpg", ".jpeg", ".png", ".svg")

        for item in parsed_articles:
            article_text = item["text"]
            src_dir = item["path"].parent
            found_img = None
            for ext in img_exts:
                cand = src_dir / f"{item['path'].stem}{ext}"
                if cand.exists():
                    found_img = cand
                    break
            if found_img:
                images_dir.mkdir(parents=True, exist_ok=True)
                dest_img_name = f"{item['slug']}{found_img.suffix.lower()}"
                shutil.copy2(found_img, images_dir / dest_img_name)
                public_img_path = f"/images/articles/{dest_img_name}"
                # 若 Frontmatter 尚未声明 coverImage，则自动补齐
                if "coverImage:" not in article_text[:1500]:
                    article_text = re.sub(
                        r"^(---\s*\n.*?)(\n---)",
                        rf'\1\ncoverImage: "{public_img_path}"\2',
                        article_text,
                        count=1,
                        flags=re.DOTALL,
                    )
                print(f"-> 已附带封面配图：{public_img_path}")
            (articles_dir / f"{item['slug']}.md").write_text(article_text, encoding="utf-8")

        # 若批量目录下也有 fact-sheet 文件，一并归档到 editorial_notes/
        if args.articles_dir:
            notes_dir = repo_dir / "editorial_notes"
            for fp in sorted(Path(args.articles_dir).glob("*fact*sheet*.md")):
                notes_dir.mkdir(exist_ok=True)
                shutil.copy2(fp, notes_dir / fp.name)

        total_words = sum(a["word_count"] for a in parsed_articles)
        pr_body_parts = [
            f"## 📰 Margin & Myth 签发单（共 {len(parsed_articles)} 篇 · 总计约 {total_words} 词）",
            "",
            "| 序号 | 栏目 | 标题 | 约字数 | 文件路径 |",
            "| :--- | :--- | :--- | :--- | :--- |",
        ]
        for idx, item in enumerate(parsed_articles, 1):
            pr_body_parts.append(
                f"| {idx} | `{item['category']}` | {item['title'].replace('|', ' ')} | {item['word_count']} | `src/content/articles/{item['slug']}.md` |"
            )
        pr_body_parts.append("")

        if args.titles and Path(args.titles).exists():
            titles_text = Path(args.titles).read_text(encoding="utf-8").strip()
            pr_body_parts.extend(["### 备选标题清单", "", titles_text, ""])

        if args.fact_sheet and Path(args.fact_sheet).exists():
            fs_text = Path(args.fact_sheet).read_text(encoding="utf-8").strip()
            notes_dir = repo_dir / "editorial_notes"
            notes_dir.mkdir(exist_ok=True)
            shutil.copy2(Path(args.fact_sheet), notes_dir / f"{parsed_articles[0]['slug']}-fact-sheet.md")
            pr_body_parts.extend(["### 事实底稿与反方抗辩自检（Fact Sheet）", "", fs_text[:3000], ""])

        # 3. 一次性提交并推送草稿分支
        run_git(["git", "add", "."], repo_dir)
        run_git(["git", "commit", "-m", pr_title], repo_dir)
        print(f"-> 正在推送草稿分支 {branch_name}（共 {len(parsed_articles)} 篇文章）...")
        run_git(["git", "push", "-u", "origin", branch_name], repo_dir)

        # 4. 自动创建 1 个 Pull Request
        print("-> 正在创建 GitHub Pull Request ...")
        pr_res = create_github_pr(
            repo=args.repo,
            token=token,
            head_branch=branch_name,
            base_branch=args.base,
            title=pr_title,
            body="\n".join(pr_body_parts),
        )
        pr_url = pr_res.get("html_url", "")
        print(f"-> PR 创建成功：{pr_url}")

        # 5. 发送飞书（自建应用云文档 + 单张汇总审稿卡片 / 群Webhook）与/或微信提醒
        notified = False
        f_app_id = (args.feishu_app_id or os.environ.get("FEISHU_APP_ID", "")).strip()
        f_app_secret = (args.feishu_app_secret or os.environ.get("FEISHU_APP_SECRET", "")).strip()
        f_receive_id = (args.feishu_receive_id or os.environ.get("FEISHU_RECEIVE_ID", "")).strip()

        if f_app_id and f_app_secret and f_receive_id:
            if not is_batch:
                a0 = parsed_articles[0]
                feishu_create_doc_and_notify(
                    app_id=f_app_id,
                    app_secret=f_app_secret,
                    receive_id=f_receive_id,
                    article_title=a0["title"],
                    subtitle=a0["subtitle"],
                    category=a0["category"],
                    word_count=a0["word_count"],
                    md_text=a0["text"],
                    pr_url=pr_url,
                    branch_name=branch_name,
                )
            else:
                # 批量模式：逐篇生成飞书云文档并授权，但只发送 1 张汇总审稿卡片（避免刷屏）
                try:
                    f_token = feishu_get_tenant_token(f_app_id, f_app_secret)
                    doc_links_md: list[str] = []
                    for idx, item in enumerate(parsed_articles, 1):
                        doc_link = ""
                        try:
                            doc_res = feishu_api_request(
                                "POST",
                                "/open-apis/docx/v1/documents",
                                token=f_token,
                                payload={"title": f"[待签发] {item['title']}"},
                            )
                            doc_id = doc_res["data"]["document"]["document_id"]
                            doc_link = f"https://feishu.cn/docx/{doc_id}"
                            blocks = md_to_feishu_blocks(item["text"], subtitle=item["subtitle"], pr_url=pr_url)
                            for i in range(0, len(blocks), 45):
                                feishu_api_request(
                                    "POST",
                                    f"/open-apis/docx/v1/documents/{doc_id}/blocks/{doc_id}/children",
                                    token=f_token,
                                    payload={"children": blocks[i : i + 45]},
                                )
                            if f_receive_id.startswith("ou_"):
                                try:
                                    feishu_api_request(
                                        "POST",
                                        f"/open-apis/drive/v1/permissions/{doc_id}/members?type=docx&need_notification=false",
                                        token=f_token,
                                        payload={
                                            "member_type": "openid",
                                            "member_id": f_receive_id,
                                            "perm": "full_access",
                                        },
                                    )
                                except Exception:
                                    pass
                            print(f"-> [{idx}/{len(parsed_articles)}] 飞书云文档已建：{doc_link}")
                        except Exception as de:
                            print(f"  [警告] 第 {idx} 篇建云文档失败：{de}")

                        if doc_link:
                            doc_links_md.append(
                                f"{idx}. [{item['title']}]({doc_link})（`{item['category']}` · {item['word_count']}词）"
                            )
                        else:
                            doc_links_md.append(
                                f"{idx}. {item['title']}（`{item['category']}` · {item['word_count']}词）"
                            )

                    receive_type = "chat_id" if f_receive_id.startswith("oc_") else "open_id"
                    now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
                    summary_card = {
                        "header": {
                            "title": {
                                "tag": "plain_text",
                                "content": f"📰 Margin & Myth 本批 {len(parsed_articles)} 篇新稿已交稿（体检通过自动上线）",
                            },
                            "template": "carmine",
                        },
                        "elements": [
                            {
                                "tag": "markdown",
                                "content": (
                                    f"已全部写入飞书云文档（点击标题直接审阅全文）：\n\n"
                                    + "\n".join(doc_links_md)
                                    + f"\n\n**总字数**：约 {total_words} 词 ｜ **提交时间**：{now_str}"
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
                                            "content": f"🚀 打开合集 PR 一键签发全部 {len(parsed_articles)} 篇",
                                        },
                                        "type": "primary",
                                        "url": pr_url,
                                    }
                                ],
                            },
                        ],
                    }
                    feishu_api_request(
                        "POST",
                        f"/open-apis/im/v1/messages?receive_id_type={receive_type}",
                        token=f_token,
                        payload={
                            "receive_id": f_receive_id,
                            "msg_type": "interactive",
                            "content": json.dumps(summary_card, ensure_ascii=False),
                        },
                    )
                    print("-> 飞书批量汇总审稿卡片已成功发送！")
                except Exception as fe:
                    print(f"  [警告] 飞书批量推送异常：{fe}")
            notified = True

        feishu_url = (args.feishu_webhook or os.environ.get("FEISHU_WEBHOOK_URL", "")).strip()
        if feishu_url and pr_url:
            send_feishu_card(
                webhook_url=feishu_url,
                article_title=pr_title,
                category=parsed_articles[0]["category"] if not is_batch else f"合集({len(parsed_articles)}篇)",
                word_count=total_words,
                pr_url=pr_url,
                branch_name=branch_name,
                subtitle="、".join(a["title"] for a in parsed_articles[:3]),
            )
            notified = True

        sc_key = (args.serverchan_key or os.environ.get("SERVERCHAN_KEY", "")).strip()
        if sc_key and pr_url:
            send_serverchan_wechat(
                sendkey_or_url=sc_key,
                article_title=pr_title,
                category=parsed_articles[0]["category"] if not is_batch else f"合集({len(parsed_articles)}篇)",
                word_count=total_words,
                pr_url=pr_url,
                branch_name=branch_name,
                subtitle="；".join(a["title"] for a in parsed_articles[:4]),
            )
            notified = True

        if not notified:
            print("-> 未配置飞书或 Server酱通知参数，跳过即时消息推送。")

        print("\n" + "=" * 60)
        print(f"全部交稿完成（共 {len(parsed_articles)} 篇）！GitHub Actions 体检通过后将自动合并上线：")
        print(f"PR 链接：{pr_url}")
        for item in parsed_articles:
            print(f"预计上线地址：https://margin.chrisqulab.com/articles/{item['slug']}")
        print("=" * 60)
    finally:
        shutil.rmtree(tmp_root, ignore_errors=True)


if __name__ == "__main__":
    main()
