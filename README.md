# Viral Radar Kit（爆款雷达与云端自动拉片工具）

专为 **Gemini 远程云端 Linux 沙盒** 设计的零 API Key 爆款扫描与拉片工具包。

## 内置 4 大赛道（24 个顶级对标频道）
- `finance_margin`（7 个）：财经与商业调查（专供 **Margin & Myth** 对标）
- `history_humanities`（6 个）：历史与人文叙事
- `social_science`（6 个）：社科、经济与系统拆解
- `geopolitics`（5 个）：时政与地缘政治

## 3 步推到 GitHub 并开始使用

```bash
cd e:\Antigravitydata\viral-radar-kit
git init
git add .
git commit -m "初始化爆款雷达与拉片工具包"
# 在 GitHub 新建一个空仓库（如 viral-radar-kit），然后推送：
git branch -M main
git remote add origin https://github.com/chrisqu9527/viral-radar-kit.git
git push -u origin main
```

推送完成后，直接打开 `GEMINI_PROMPT.md`，复制里面的启动指令发给 Gemini 云主机即可一键运行。

## 常用命令行参数

```bash
# 1. 只扫财经赛道，拉取 Top 5 爆款并抽 4x4 分镜图
python viral_radar.py --category finance_margin --top 5

# 2. 极速模式（只抓字幕、高赞评论和封面，不下视频抽帧，约 1-2 分钟跑完）
python viral_radar.py --category all --top 8 --skip-frames

# 3. 仅拆解 manual_links.txt 里的手动链接（适合 B站 / 指定 YouTube 视频）
python viral_radar.py --manual-only
```
