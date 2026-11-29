# Gemini 云主机一键启动指令库

把本仓库推送到 GitHub 后，每次打开 Gemini 的云端任务对话窗口，直接复制下面对应的指令（把 `<你的仓库地址>` 换成你的真实 GitHub URL）发给它即可。

---

## 指令 A：专攻 `Margin & Myth` 英文财经频道（最推荐）

> 请在你的远程云主机中执行以下任务：
> 1. 克隆仓库 `https://github.com/chrisqu9527/viral-radar-kit.git` 并进入目录；
> 2. 安装依赖：`pip install -r requirements.txt`；
> 3. 运行财经商业赛道扫描：`python viral_radar.py --category finance_margin --top 5`；
> 4. 脚本跑完后，请你**直接读取**输出目录里的 `summary.md` 以及每个 `top_XX` 文件夹中的 `transcript.txt`、`comments.txt`、`thumbnail.jpg` 和 `storyboard.jpg`；
> 5. 结合我运营的英文财经与商业调查 YouTube 频道 **Margin & Myth**（风格：真实证据链 + 商业内幕调查 + 克制高级的叙事），输出一份《本周财经爆款拆解与复刻选题报告》：
>    - 逐条拆解这 5 条爆款的：**爆款归因、前 15 秒冷启动钩子、视觉节奏与证据呈现方式、评论区情绪痛点**；
>    - 基于这 5 条爆款基因，为 **Margin & Myth** 提炼 **3 个可以直接立项的差异化英文选题**（每个选题给出：3 个高点击英文标题 + 封面视觉构图方案 + 前 15 秒英文开场钩子 + 四幕结构大纲）；
> 6. 最后把生成的 `viral_pack.zip` 提供给我下载。

---

## 指令 B：历史人文 / 社科 / 时政跨平台复刻（供 B站 / 抖音 / 公众号）

> 请在你的远程云主机中执行以下任务：
> 1. 克隆仓库 `https://github.com/chrisqu9527/viral-radar-kit.git` 并进入目录；
> 2. 安装依赖：`pip install -r requirements.txt`；
> 3. 运行扫描（可把 `history_humanities` 换成 `social_science`、`geopolitics` 或 `all`）：
>    `python viral_radar.py --category history_humanities --top 5`；
> 4. 跑完后直接读取 `summary.md` 以及每个爆款目录里的逐字稿、高赞评论和分镜图，为我输出：
>    - 每条爆款的**核心反常识切口、叙事骨架、观众为什么在评论区吵起来**；
>    - 挑选最适合中文受众的 **3 个选题**，做“本土化降维复刻”设计：分别给出适合 **B站长视频（8-12分钟）** 和 **抖音竖屏/公众号长文** 的切入角度、3 个中文爆款标题、开头 3 句话钩子，以及需要补充的中国视角/史料案例；
> 5. 最后把 `viral_pack.zip` 提供给我下载。

---

## 指令 C：定向拆解我攒的 B站 / YouTube 单条爆款链接

> 请在你的远程云主机中执行以下任务：
> 1. 克隆仓库 `https://github.com/chrisqu9527/viral-radar-kit.git` 并进入目录；
> 2. 安装依赖：`pip install -r requirements.txt`；
> 3. 把下面这几个视频链接写入 `manual_links.txt`：
>    - <贴链接1>
>    - <贴链接2>
> 4. 运行：`python viral_radar.py --manual-only`；
> 5. 读取拉片产出的字幕、评论、封面和 4x4 分镜图，帮我做逐帧级结构拆解，并给出复刻脚本大纲，最后把 `viral_pack.zip` 发我下载。
