# Viral Radar Kit v3（多领域爆款雷达与云端两段式拉片工具）

专为 **Gemini 远程云端 Linux 沙盒** 设计的零依赖、纯官方 YouTube Data API v3 爆款雷达与复刻工作流。

## 内置 5 大细分赛道（29 个已实测验真的顶级对标频道）
- `finance_margin`（7 个）：财经与商业调查（专供 **Margin & Myth** 对标）
- `history`（6 个）：历史叙事与文明兴衰
- `humanities`（5 个）：人文、艺术、哲学与叙事
- `social_science`（6 个）：社科、经济与系统拆解
- `geopolitics`（5 个）：时政与地缘政治

## 内置复刻风格指南（`style_guides/`）
- `style_guides/margin_and_myth_en.md`：Margin & Myth 英文财经商业调查复刻规范
- `style_guides/cshu_chinese_longform.md`：中文历史 / 人文 / 社科 / 时政一鱼多吃复刻规范

## 常用命令（云端官方 API 模式零第三方依赖）

```bash
# 1. 每日全领域雷达（5 大赛道各取 Top 2 = 10 条爆款，均衡覆盖全领域）
python viral_radar.py --engine api --category all --per-category 2

# 2. 单赛道深度扫描（如专攻 Margin & Myth 财经赛道 Top 5）
python viral_radar.py --engine api --category finance_margin --top 5

# 3. 本地补抽 4x4 分镜图墙（仅在需要本地离线抽帧时使用）
python viral_radar.py --engine ytdlp --manual-only
```

完整的一键启动指令（含“每日广度扫榜 → 点名真·看片拉片 → 成片视觉诊断”）请直接查看 `GEMINI_PROMPT.md`。
