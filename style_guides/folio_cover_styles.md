# Folio 视觉风格配图圣经（中台封面与正文配图专用）

> 提炼自 `folio-card` 风格套件，专用于 **今日头条精选** 与 **AI 博物志** 的 16:9 封面及正文配图。
> **核心铁律**：优先调用网页版 Gemini 原生生图能力输出真正的 16:9 高清插画（`.png` / `.jpg` / `.webp`），不要用简陋的纯几何线条 SVG 糊弄封面！

---

## 一、「头条精选」主风格：`retro` 复古叙事 × `comic` 角色漫画融合风

### 1. 视觉定位
**复古清线漫画画报风（Ligne Claire × 复古印刷画报）**——像《丁丁历险记》遇上《纽约客》复古封面：
- 既有历史与时代场景的厚重温度（泛黄纸质感、建筑、器物、地图、报刊细节）；
- 又有漫画人物鲜明生动的微表情与戏剧冲突动作，在今日头条信息流里一眼抓人、通俗好懂、不端着。

### 2. 视觉语法（生图提示词核心骨架）
- **画风**：Vintage narrative comic illustration, clean bold black ink outlines (Ligne Claire), warm aged cream paper texture (`#F5EFE2`), limited retro print color palette (editorial crimson red, muted Prussian blue, ochre mustard yellow, charcoal ink), soft flat color washes with subtle halftone grain.
- **构图（封面 16:9）**：
  - 围绕文章最荒诞或最核心的一个戏剧瞬间展开（1 个主要场景 + 1–2 个动作鲜明的漫画人物 + 关键道具）；
  - 人物表情夸张但克制、视线与肢体直接交代利益冲突或反差；
  - 画面四周留出呼吸感，**封面图内严禁塞入杂乱文字、乱码英文或大段中文**（标题交给头条/中台展示）。
- **正文内嵌配图（可选 1–2 张，保存为 `<slug>-illus-1.png`）**：
  - 采用同画风的 **3 格或 4 格横版漫画小剧场**（从左到右：提出反常识悬念 → 展示利益博弈过程 → 揭开荒诞真相），把复杂的制度、财报或博弈机制一图讲透。

### 3. 标准英文生图 Prompt 模板（头条精选封面）
```text
16:9 horizontal vintage narrative comic illustration in Ligne Claire style, warm aged cream paper background with subtle retro print halftone grain, crisp black ink outlines, limited nostalgic color palette of crimson red, deep slate blue, and mustard ochre. Scene: [用2句英文具体描述1个充满戏剧张力的漫画场景、人物动作微表情与时代道具]. Expressive character silhouettes, rich storytelling details, clean editorial composition, approachable and witty tone, NO text, NO letters, NO numbers, NO watermarks.
```

---

## 二、「AI 博物志」主风格：固定人物 IP × 场景内容结合（`comic` + `notes`）

### 1. 视觉定位
**C叔固定人物 IP 带你上手实操**——用同一位亲切、懂行、带点幽默感的“历史老炮儿/AI一线实操者”角色走进本期 AI 工具或事件现场：
- 人物保持统一辨识度（同一发型、眼镜/穿搭特征、亲切松弛的姿态）；
- 画面把“人”和“本期具体内容道具”（比如电脑屏幕、发疯的机器人助手、堆积如山的表格、一键魔法按钮）直接互动起来；
- 暖白纸感 + 清晰黑色漫画轮廓 + 柔和平涂 + 少量绯红强调色，轻松好读、适合收藏转发。

### 2. 使用要点
- 在网页版 Gemini 定时任务里，若上传/附上 C叔人物参考图，则直接要求保持角色五官、发型与服装完全一致；
- 画面聚焦 **“普通人用 AI 解决具体痛点”或“踩坑反转”** 的直观瞬间，避免冰冷的赛博朋克蓝光和机械大脑套图。
