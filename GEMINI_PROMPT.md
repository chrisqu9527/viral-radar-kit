# Gemini 云主机一键启动指令库（v2 官方合规版）

本指令专为 **Gemini 远程云端沙盒** 优化：使用 **YouTube Data API v3** 合规拉取精准播放倍率、高清封面（`thumbnail.jpg`）与 Top 20 高赞评论（`comments.txt`），再由 Gemini 官方通道读取完整逐字稿，**完全不触发 `yt-dlp` 拦截**。

使用前把下面指令里的 `<你的YouTube_API_Key>` 替换成你自己的 `AIza...` 密钥即可（不要把 Key 写进 GitHub 仓库）。

---

## 指令 A：专攻 `Margin & Myth` 英文财经频道（最推荐）

> 请在你的远程云主机中执行以下任务：
> 1. 克隆仓库 `https://github.com/chrisqu9527/viral-radar-kit.git` 并进入目录（官方 API 模式无需安装 `yt-dlp`，直接用 Python 标准库即可运行）；
> 2. 设置环境变量 `YOUTUBE_API_KEY="<你的YouTube_API_Key>"`，运行官方 API 合规扫描：
>    `python viral_radar.py --engine api --category finance_margin --top 5`；
> 3. 脚本跑完后，请你**直接读取**输出目录里的 `summary.md` 以及每个 `top_XX` 文件夹中的 `thumbnail.jpg`（高清封面）和 `comments.txt`（高赞评论），并结合你内置的官方 YouTube 逐字稿能力读取这 5 条视频的完整逐字稿；
> 4. 结合我运营的英文财经与商业调查 YouTube 频道 **Margin & Myth**（风格：真实证据链 + 商业内幕调查 + 克制高级的叙事），输出一份《本周财经爆款拆解与复刻选题报告》：
>    - 逐条拆解这 5 条爆款的：**爆款归因、封面构图与点击率密码、前 15 秒冷启动钩子、评论区情绪痛点与观众追问**；
>    - 基于这 5 条爆款基因，为 **Margin & Myth** 提炼 **3 个可以直接立项的差异化英文选题**（每个选题给出：3 个高点击英文标题 + 封面视觉构图方案 + 前 15 秒英文开场钩子 + 四幕结构大纲）；
> 5. 最后把生成的 `viral_pack.zip`（含汇总报告、5 张高清封面和 5 份高赞评论）提供给我下载。

---

## 指令 B：历史人文 / 社科 / 时政跨平台复刻（供 B站 / 抖音 / 公众号）

> 请在你的远程云主机中执行以下任务：
> 1. 克隆仓库 `https://github.com/chrisqu9527/viral-radar-kit.git` 并进入目录；
> 2. 设置环境变量 `YOUTUBE_API_KEY="<你的YouTube_API_Key>"`，运行扫描（可把 `history_humanities` 换成 `social_science`、`geopolitics` 或 `all`）：
>    `python viral_radar.py --engine api --category history_humanities --top 5`；
> 3. 跑完后直接读取 `summary.md`、每个爆款目录里的 `thumbnail.jpg` 和 `comments.txt`，并用官方通道读取这 5 条视频的完整逐字稿，为我输出：
>    - 每条爆款的**核心反常识切口、叙事骨架、观众为什么在评论区吵起来**；
>    - 挑选最适合中文受众的 **3 个选题**，做“本土化降维复刻”设计：分别给出适合 **B站长视频（8-12分钟）** 和 **抖音竖屏/公众号长文** 的切入角度、3 个中文爆款标题、开头 3 句话钩子，以及需要补充的中国视角/史料案例；
> 4. 最后把 `viral_pack.zip` 提供给我下载。

---

## 补充：本地精准抽帧（需要 4x4 分镜缩略图墙时）
挑中 1~2 条最想细看画面节奏的视频后，把链接放进本地 `manual_links.txt`，在自己电脑上运行：
```bash
python viral_radar.py --engine ytdlp --manual-only
```
即可补齐 `storyboard.jpg`（4x4 分镜图墙）。
