# Gemini 云主机一键启动指令库（v3 多领域两段式工作流）

支持 **5 大细分赛道（29 个已验真顶级频道）**：
- `finance_margin`（财经与商业调查，7 个）
- `history`（历史叙事与文明兴衰，6 个）
- `humanities`（人文、艺术、哲学与叙事，5 个）
- `social_science`（社科、经济与系统拆解，6 个）
- `geopolitics`（时政与地缘政治，5 个）

> **安全提示**：不要把你的密钥写进公开的 GitHub 仓库，每次放在指令里作为临时环境变量传入即可。

---

## 🤖 全自动无人值守版（推荐直接设为网页版 Gemini 定时任务 Scheduled Actions）

已配合 `margin-myth-magazine` 的 GitHub Actions 自动体检合并流程：**云主机写完提交 PR → 自动运行 `npm run build` 校验 Frontmatter → 通过后自动合并到 `main` → 30 秒内上线 `https://margin.chrisqulab.com` 并推送飞书云文档备份**。

直接把下面整段指令复制进网页版 Gemini 定时任务（每天跑一次，默认自动挑 2 篇写完直发）：

> 请在你的远程云主机中执行今日全自动采编发任务（全程无需等我确认，写完后一次性交稿）：
> 1. 克隆或更新仓库 `https://github.com/chrisqu9527/viral-radar-kit.git` 并进入目录；
> 2. 设置环境变量 `YOUTUBE_API_KEY="把你的AIza密钥贴这里"`，运行 5 大赛道爆款雷达 + 全网多维情报扫描（含自有 `invest.chrisqulab.com` 的 X 平台 Grok 高分异动信号）：
>    `python viral_radar.py --engine api --category all --per-category 2 && python intel_radar.py`；
> 3. 先拉取 `https://api.github.com/repos/chrisqu9527/margin-myth-magazine/contents/src/content/articles` 查看线上已有文章列表，**避开已写过的相似选题**；
> 4. 读取 `summary.md`、高赞评论、官方完整逐字稿以及 `output/*_intel/intel_brief.md`，从中自动精选 **2 篇**最具反常识切口、硬核数据支撑和 GEO/SEO 潜力的选题；
> 5. 读取 `style_guides/margin_myth_english_edition.md`（严格执行英文头条精选心法 + GEO/SEO 优化 + 0 英文长破折号 `—` + 0 AI 套路词 + 合法 Astro YAML Frontmatter），联网核查一手公开数据后，将 2 篇成稿（每篇 1,800–2,800 英文词，文件名为 `<slug>.md`）及对应 `<slug>-fact-sheet.md` 全部保存到 `./drafts/` 目录；**【强制要求·每篇必配】必须为每一篇文章生成 1 张 16:9 通俗幽默的扁平杂志插画（*The New Yorker / Vox* 风格，奶油纸底 `#F7F4EC` + 绯红 `#9E2A2B` / 藏青 `#1D3557` 配色，图内严禁出现任何文字或字母，一眼看懂故事反差），保存为 `<slug>.svg`（或压缩至 `<100KB` 的 `<slug>.webp` / `<slug>.jpg`）放在 `./drafts/` 同目录下**（未配图会被交稿脚本拦截）；
> 6. 2 篇全部写完后，**只运行这 1 次批量交稿命令**（提交后 GitHub Actions 会自动构建体检、自动合并并发布上线）：
>    ```bash
>    export GITHUB_TOKEN="把你的github_pat密钥贴这里"
>    export FEISHU_APP_ID="cli_aa8c404979389cef"
>    export FEISHU_APP_SECRET="把你的飞书AppSecret贴这里"
>    export FEISHU_RECEIVE_ID="ou_0d050ab39a31a0d860acc4a6ac781d65"
>    python submit_pr.py --articles-dir ./drafts --repo chrisqu9527/margin-myth-magazine
>    ```
> 7. 完成后给我输出今日自动发布的 2 篇文章中文标题、英文标题、PR 链接以及预计上线地址（`https://margin.chrisqulab.com/articles/<slug>`）。

---

## 🌙 英文站晚班快评版（每天再补 2 篇，专盯 X 实时异动 + SEC + HN 抢首发）

配合早班定时任务组成 **每日 4 篇（月产 120 篇）** 的 SEO/GEO 高速供稿引擎，直接新建第 2 个网页版 Gemini 定时任务（如每晚 21:00）：

> 请在你的远程云主机中执行今日晚班快评采编发任务（全程无需等我确认，写完后一次性交稿）：
> 1. 克隆或更新仓库 `https://github.com/chrisqu9527/viral-radar-kit.git` 并进入目录；
> 2. 运行全网多维情报扫描（自动拉取自有 `invest.chrisqulab.com` 的 X 平台 Grok 高分异动 + SEC EDGAR 8-K/10-Q + Hacker News + Substack）：
>    `python intel_radar.py`；
> 3. 先拉取 `https://api.github.com/repos/chrisqu9527/margin-myth-magazine/contents/src/content/articles` 查看线上已有文章列表，**严格避开已写过的相似选题**；
> 4. 重点从 `output/*_intel/intel_brief.md` 的「零、Grok Bot × X 平台一手实时异动」「二、SEC EDGAR」「三、Hacker News」中精选 **2 个刚发酵、大媒体尚未深挖的突发商业/政策/AI 异动**；
> 5. 读取 `style_guides/margin_myth_english_edition.md`，联网核查一手财报/法案/新闻后，写 2 篇 1,200–1,800 英文词的深度快评（`category` 选 `"Briefings"` 或 `"AI & Silicon"`，带 `summary` 摘要盒、1 张对比数据表和 `faq`），连同 `<slug>-fact-sheet.md` 保存到 `./drafts/`；**【强制要求·每篇必配】为每篇生成 1 张 16:9 通俗幽默扁平杂志插画（奶油纸底 `#F7F4EC` + 绯红 `#9E2A2B` / 藏青 `#1D3557`，零文字），保存为 `./drafts/<slug>.svg`（或 `<100KB` 的 `.webp`/`.jpg`）**；
> 6. 2 篇全部写完后，只运行 1 次交稿命令：
>    ```bash
>    export GITHUB_TOKEN="把你的github_pat密钥贴这里"
>    python submit_pr.py --articles-dir ./drafts --repo chrisqu9527/margin-myth-magazine
>    ```
> 7. 完成后输出今日晚班自动发布的 2 篇文章中英文标题、PR 链接与上线地址（`https://margin.chrisqulab.com/articles/<slug>`）。

---

## 📊 周末美股与持仓风险体检版（每周五晚自动跑，不发文、只给自己看）

新建一个每周五晚 22:00 的网页版 Gemini 定时任务，直接把你的关注标的贴在括号里（只存在你的私有 Gemini 定时任务中，不进公开仓库）：

> 请在你的远程云主机中执行本周美股与核心关注池的风险体检任务：
> 1. 克隆或更新仓库 `https://github.com/chrisqu9527/viral-radar-kit.git` 并运行 `python intel_radar.py`，读取 `output/*_intel/intel_brief.md` 中的 X 平台高分异动与 SEC EDGAR 公告；
> 2. 针对我的核心关注标的：**【在这里填你的关注代码，如 NVDA, MSFT, TSM, AAPL, BABA, 腾讯, 或你的 A 股/港股代码】**，逐一联网核查过去 7 天内是否出现：
>    - SEC 8-K / 10-Q / 10-K 或港交所/交易所重大公告；
>    - 财报电话会指引变化、大行评级/目标价大幅调整、产业链上下游砍单/扩产信号；
>    - 宏观利率、关税或地缘政策对该标的的直接传导；
> 3. 严格按以下**五类内容分离协议**输出中文《周末持仓与异动风险体检简报》（若某标的本周无实质增量信息，直接标注 **NO EDGE / 无显著变化**，严禁硬凑废话）：
>    - **一、硬核事实（Facts）**：本周已发生、有明确信源与数字支撑的事件；
>    - **二、下周关键事件日历（Event Radar）**：财报日、FOMC/CPI、法案表决、解禁或产品发布；
>    - **三、核心因果假设与证伪信号（Hypotheses）**：哪些看多/看空逻辑本周被强化或出现裂缝；
>    - **四、概率区间判断（Probabilities）**：给出客观区间（而非拍脑袋喊单）；
>    - **五、风险警示与操作观察点（Risk Watch）**：仅列出需要警惕的破位/基本面恶化锚点。

---

## 🇨🇳 中文内容中台自动供稿版（直推 `https://hub.chrisqulab.com`，供发头条精选 / 公众号 / AI博物志）

新建一个每日定时任务（如每天中午 12:30），让网页版 Gemini 直接把海外爆款与 X 异动写成中文深度长文，自动推到你的内容中台看板（只需 1 个 `HUB_TOKEN`，推完你在中台一键复制富文本发头条/公众号）：

> 请在你的远程云主机中执行今日中文深度内容采编任务，写完后一次性推送到我的内容中台：
> 1. 克隆或更新仓库 `https://github.com/chrisqu9527/viral-radar-kit.git` 并进入目录；
> 2. 运行全网多维情报扫描：`python intel_radar.py`（自动拉取 `invest.chrisqulab.com` 的 X 实时异动 + Substack + HN + SEC）；
> 3. 读取 `style_guides/cshu_toutiao_jingxuan.md` 和 `style_guides/folio_cover_styles.md`，从今日情报里精选 **1 个最有反常识切口与中文读者共鸣的选题**；
> 4. 联网核查一手公开数据，写出 1 篇 2,500–3,500 字中文深度长文（严禁破折号泛滥、严禁 AI 套话、多用具体案例与硬数字），保存为 `./cn_drafts/<slug>.md`（顶部带 `title` 与 `subtitle` Frontmatter），事实底稿存为 `./cn_drafts/<slug>-fact-sheet.md`，5 个备选标题存为 `./cn_drafts/<slug>-titles.md`；**严格按 `style_guides/folio_cover_styles.md` 的「复古叙事 × 角色漫画融合风（Ligne Claire 清晰墨线复古画报风）」调用原生生图能力生成 1 张 16:9 精致封面图（无文字，人物表情与时代场景有强烈故事张力）保存为 `./cn_drafts/<slug>.png`（或 `.jpg`），并可选生成 1 张同画风的 3–4 格横版漫画图解保存为 `./cn_drafts/<slug>-illus-1.png`**；
> 5. 全部写完后，运行 1 次中台同步命令（频道可按需改 `"头条精选"` 或 `"AI博物志"`）：
>    ```bash
>    export HUB_TOKEN="把你的中台HUB_TOKEN贴这里"
>    python submit_hub.py --articles-dir ./cn_drafts --account "头条精选"
>    ```
> 6. 完成后给我输出文章标题和内容中台链接 `https://hub.chrisqulab.com`。

---

## 📜 C叔聊历史：每日四类混搭历史线索雷达（直推内容中台，0 额外 API 费用）

新建一个每日定时任务（如每天早上 07:30），让网页版 Gemini 利用自带联网搜索能力，每天自动采集 **12 条四类混搭历史线索**，一次性批量推入 `https://hub.chrisqulab.com` 的「C叔聊历史 → 线索」页（全程只执行 1 次提交命令）：

> 请在你的远程云主机中执行今日「C叔聊历史」历史线索采集任务，并一次性推送到我的内容中台：
> 1. 克隆或更新仓库 `https://github.com/chrisqu9527/viral-radar-kit.git` 并进入目录；
> 2. 设置环境变量并拉取中台近期已有线索清单用于避重：
>    ```bash
>    export HUB_TOKEN="把你的中台HUB_TOKEN贴这里"
>    python submit_leads.py --account "C叔聊历史" --fetch-recent
>    ```
> 3. 结合今天日期，利用你的联网搜索能力与可靠史料，按「C叔聊历史」的口味（从**人的处境、制度账本、具体器物与反常识细节**切入，拒绝空洞鸡汤、拒绝营销号段子、拒绝编造史实），采集 **12 条四类混搭线索（每类 3 条，严格避开上面已有线索）**：
>    - **`考古文博`（3 条）**：最近 14 天内真实的考古新发现、重要博物馆特展、文物热点或热播历史剧引发的真实史实讨论；
>    - **`历史上的今天`（3 条）**：今天或未来 3 天内，中国史/世界史上真实发生过但大众不太熟、戏剧张力强的冷门事件或人物转折点；
>    - **`诗词人物`（3 条）**：经典古诗词或知名历史人物身上，所有人都听过但几乎没人看透的反常识细节、账本隐情或人生暗线；
>    - **`古今对照`（3 条）**：当下社会/国际/职场/经济热议事件，在真实历史上最精准的一次制度对照或人物困局映射。
> 4. 将全部 12 条线索保存为 `./history_leads.json`（合法 JSON 数组），每条必须包含字段：
>    - `"title"`：20~42 字，点出具体事件/人物与反差感；
>    - `"category"`：必须是 `"考古文博"` / `"历史上的今天"` / `"诗词人物"` / `"古今对照"` 之一；
>    - `"summary"`：100~220 字，写清核心史实/新闻事实与具体细节，最后用一句「切口：...」给出 C 叔的切入角度；
>    - `"url"`：联网检索到的真实公开出处链接（无可靠网页链接则填空字符串 `""`，严禁编造假链接）；
>    - `"who"`：简短锚点标签（如 `"唐代 · 杜甫"`、`"陕西考古"`、`"明代财政"`）。
> 5. 全部写完后，**只运行这 1 次批量提交命令**将 12 条线索一次性写入内容中台：
>    ```bash
>    export HUB_TOKEN="把你的中台HUB_TOKEN贴这里"
>    python submit_leads.py --file ./history_leads.json --account "C叔聊历史"
>    ```
> 6. 完成后按 4 个分类给我列出今日入库的 12 条线索标题与一句话推荐理由，并附上中台链接 `https://hub.chrisqulab.com`。

---

## ⭐ 半自动精挑：杂志社“10 选 N”批量铺内容模式（专供快速做大独立站 GEO + SEO）

### 第 1 步：让云主机自动扫榜，呈上 10 个编号选题（可直接设成每日定时任务）

> 请在你的远程云主机中执行以下任务：
> 1. 克隆仓库 `https://github.com/chrisqu9527/viral-radar-kit.git` 并进入目录（官方 API 模式零依赖）；
> 2. 设置环境变量 `YOUTUBE_API_KEY="把你的AIza密钥贴这里"`，运行 YouTube 5 大赛道扫描 + 全网多维财经/Substack/HN/SEC 情报扫描：
>    `python viral_radar.py --engine api --category all --per-category 2 && python intel_radar.py`；
> 3. 读取 `summary.md`、各目录的高赞评论与官方完整逐字稿，并结合 `output/*_intel/intel_brief.md` 中的主流财经/Substack/Hacker News/SEC 异动交叉碰撞，用最清晰的列表给我呈上 **1~10 号候选选题**，每条必须包含：
>    - **编号**（1~10）
>    - **中文标题**（直白好懂，一眼看清讲什么）
>    - **拟定英文杂志标题**（65 字符以内，符合 Margin & Myth 质感）
>    - **推荐理由**（2–3 句中文讲清：为什么值得写、核心反常识切口、评论区观众痛点、GEO/SEO 潜力）
>    - **爆款倍率与原视频播放量**
> 4. **先不要写正文，等我回复编号**（我会直接回你如 `1, 2` 或 `全写`）。

### 第 2 步：你只需回一句编号（如 `1, 2, 5` 或 `全写`），它全部写完后**一次性批量交稿**（全程只需点 1 次【允许】）

> 写第 **【这里填编号，如 1, 2 或 全部】** 篇！
> 请读取仓库中的 `style_guides/margin_myth_english_edition.md`（严格执行英文头条精选心法 + GEO/SEO 优化 + 0 英文长破折号 `—` + 0 AI 套路词），联网核查一手公开数据后执行：
> 1. **先把我选中的全部篇目一次性全部写完**，统一保存到 `./drafts/` 目录（每篇 1,800–2,800 英文词，文件名为 `<slug>.md` 带 Astro Frontmatter，事实底稿存为 `<slug>-fact-sheet.md`）；**写稿期间不要逐篇提交 PR**；
> 2. 全部写完后，**只运行这 1 次批量交稿命令**，一次性推成 1 个合集 PR、逐篇生成飞书云文档并只发 1 张汇总审稿卡片：
>    ```bash
>    export GITHUB_TOKEN="把你的github_pat密钥贴这里"
>    export FEISHU_APP_ID="cli_aa8c404979389cef"
>    export FEISHU_APP_SECRET="把你的飞书AppSecret贴这里"
>    export FEISHU_RECEIVE_ID="ou_0d050ab39a31a0d860acc4a6ac781d65"
>    python submit_pr.py --articles-dir ./drafts --repo chrisqu9527/margin-myth-magazine
>    ```
> 3. 完成后给我输出合集 PR 链接即可。

---

## 第一段：每日全领域爆款雷达（广度扫榜，每天早上自动跑）

> 请在你的远程云主机中执行以下任务：
> 1. 克隆仓库 `https://github.com/chrisqu9527/viral-radar-kit.git` 并进入目录（官方 API 模式零依赖，无需安装 `yt-dlp`）；
> 2. 设置环境变量 `YOUTUBE_API_KEY="把你的AIza密钥贴这里"`，按 5 大赛道各取 Top 2 运行每日全领域扫描：
>    `python viral_radar.py --engine api --category all --per-category 2`；
> 3. 脚本跑完后，直接读取 `summary.md` 以及每个 `top_XX` 文件夹里的 `thumbnail.jpg`（高清封面）和 `comments.txt`（高赞评论），并结合你内置的官方 YouTube 逐字稿能力读取这 10 条视频的完整逐字稿；
> 4. 按【财经 / 历史 / 人文 / 社科 / 时政】5 个栏目分板块输出《今日全领域爆款雷达简报》：
>    - 每条标明：**爆款倍率、核心反常识切口、内容风格与表现力亮点、评论区观众争议/追问、一句话借鉴建议**；
>    - 最后从这 10 条里，帮我精选 **1 条最适合 Margin & Myth（英文财经）** 和 **2 条最适合中文历史人文/社科频道** 的当日首选立项推荐；
> 5. 把生成的 `viral_pack.zip` 发给我下载。

---

## 第二段：点名某 1 条触发“云端真·看片深度拉片 + 出复刻脚本”

当你看完第一段日报、挑中某 1 条（比如第 2 条）想深扒画面并直接复刻时，在**同一个 Gemini 对话里**直接回复：

> 请直接加载观看第 **X** 条视频的**正片音视频内容**，做一次逐段视听拉片，并读取仓库中对应的风格指南（英文财经读 `style_guides/margin_and_myth_en.md`，中文赛道读 `style_guides/cshu_chinese_longform.md`）：
> 1. **视听表现力拆解**：重点分析前 15 秒的声画配合、画面视觉风格、图表/B-roll/地图切换频率、情绪转折点的配乐与停顿设计；
> 2. **差异化复刻方案**：提出 1 个不抄袭、但保留其爆款基因的差异化新角度，列出需要补充查证的公开信源/数据清单；
> 3. **直接产出可开拍初稿**：严格按对应 `style_guides/` 规范，输出**3 个备选标题 + 封面视觉构图方案 + 完整口播脚本与对应画面分镜表**。

---

## 第三段：单赛道专攻（如专攻 Margin & Myth 英文财经）

> 请在你的远程云主机中执行以下任务：
> 1. 克隆仓库 `https://github.com/chrisqu9527/viral-radar-kit.git` 并进入目录；
> 2. 设置环境变量 `YOUTUBE_API_KEY="把你的AIza密钥贴这里"`，运行财经赛道扫描：
>    `python viral_radar.py --engine api --category finance_margin --top 5`；
> 3. 读取 `summary.md`、各目录的 `thumbnail.jpg` 与 `comments.txt`、以及仓库中的 `style_guides/margin_and_myth_en.md`，结合官方完整逐字稿输出《本周 Margin & Myth 财经爆款拆解与 3 个英文立项方案》，最后把 `viral_pack.zip` 发我下载。

---

## 第四段：按「英文杂志版·头条精选心法」成稿 → 自动开 PR + 飞书卡片提醒总编签发（告别 Zip）

当你看完日报、挑中某 1 条（比如第 X 条）想直接写成 **Margin & Myth 英文独立杂志长文** 并推送到杂志仓库审稿时，在同一对话里直接回复：

> 请更新/克隆仓库 `https://github.com/chrisqu9527/viral-radar-kit.git`，读取 `style_guides/margin_myth_english_edition.md`。基于第 **X** 条爆款视频的完整逐字稿、高赞评论，并补充联网核查的一手公开财报/新闻/史料，严格按英文杂志风格指南成稿并自动交稿：
> 1. 生成 `fact-sheet.md`（A/B/C/D 变体、3–5 个一手数据锚点、Steelman 反方抗辩压力测试）；
> 2. 生成 `titles.md`（5 个 65 字符以内的英文杂志级标题 + 副标题）；
> 3. 生成 `<slug>.md`（1,800–2,800 英文词，顶部带完全符合 Astro 杂志站要求的 YAML Frontmatter；**严格执行英文长破折号 `—` 零容忍、英文 AI 套路词零容忍、单段 ≤4 句**）；
> 4. **不要打包 zip**！直接设置临时环境变量并运行自动交稿脚本，推送到我的杂志仓库开 PR + 自动生成飞书云文档 + 飞书私聊双按钮卡片通知（可选同时推微信）：
>    ```bash
>    export GITHUB_TOKEN="把你的细粒度GitHub_Token贴这里"
>    export FEISHU_APP_ID="把你的飞书自建应用AppID贴这里"
>    export FEISHU_APP_SECRET="把你的飞书自建应用AppSecret贴这里"
>    export FEISHU_RECEIVE_ID="把你的飞书open_id(ou_开头)或群chat_id(oc_开头)贴这里"
>    # 可选：同时推送个人微信
>    # export SERVERCHAN_KEY="把你的Server酱SendKey贴这里"
>    python submit_pr.py --article <slug>.md --fact-sheet fact-sheet.md --titles titles.md --repo chrisqu9527/margin-myth-magazine
>    ```
> 5. 完成后直接把 PR 链接发给我即可。

*（注：如果要写**中文**头条精选长文，只需把风格文件换成 `style_guides/cshu_toutiao_jingxuan.md` 即可。）*

---

## 第五段（彩蛋）：自己剪完样片后的云端视觉诊断

把你剪好的样片（或前 60 秒粗剪）直接拖进 Gemini 对话框，发一句：

> 这是我参考前面拆解的爆款剪出来的样片，请直接观看它的音视频画面，对照对标爆款的节奏和 `style_guides/` 规范，帮我做一轮**前 15 秒留存风险诊断 + 画面信息密度体检 + 具体到秒级的修改建议**。
