# Margin & Myth · English Deep-Dive Magazine Style Guide
*(Adapted from the Toutiao Jingxuan Structural Methodology for English-Language Longform)*

Use this guide whenever turning a YouTube radar topic into a publish-ready English investigative essay for **Margin & Myth** (compatible directly with Astro `src/content/articles/*.md`).

---

## 1. The Core Formula

```text
Flagship English Essay = Counter-Intuitive Hook × Primary Filings/Ledger × Hidden Structural Lens × 2–3 Clean Visual Callouts × Restrained Ending
```

### Gate 1: The Structural Paradox (3-Step Framing)
Never write Wikipedia biographies or shallow hot takes. Before drafting, lock in:
1. **Surface vs. Ledger**: *"Conventional wisdom blames greed, personality, or bad luck; the balance sheet reveals a structural trap."*
2. **Hidden Analytical Scalpel (No Jargon-Dropping)**: Explain the underlying mechanism in plain, razor-sharp English (principal-agent conflict, vendor-financing loop, information asymmetry, tragedy of the commons, regulatory capture, path dependence) without sounding like a textbook.
3. **Implicit Resonance**: Let readers recognize their own industry, portfolio, or era on their own. **Never write preachy takeaways** like *"What this teaches us today"* or *"The lesson for investors is..."*.

### Gate 2: Mandatory Pre-Draft `fact-sheet.md` (Anti-Hallucination & Anti-Nitpick Shield)
Before writing `article.md`, you must produce `fact-sheet.md`:
1. Selected Archetype (A / B / C / D);
2. **3–5 Hard Primary Anchors**: exact filing numbers (10-K, S-1, court dockets, official trade stats, primary historical texts), exact years, and sources. Zero fabricated statistics;
3. **Steelman Counter-Argument Test**: Predict the sharpest critique a skeptical Wall Street analyst, Hacker News reader, or historian would leave in the comments—and neutralize it calmly inside the essay with 1–2 measured paragraphs.

---

## 2. Four Longform Archetypes (Target: 1,800 – 2,800 English Words)

### Archetype A: The Balance-Sheet & Incentive Ledger *(Business, Finance, Corporate Collapse)*
1. **Anomalous Cold Open (120–180 words)**: Drop an absurd financial ratio, filing contradiction, or boardroom scene on sentence one. Zero warm-up.
2. **Reconstruct Real Constraints (300–450 words)**: Show the exact liquidity pressure, competitive threat, or incentive structure that made the protagonist's decision look rational at the time.
3. **Three-Stage Mechanism & Follow-the-Money Breakdown (700–1,100 words)**: Trace how the structure snowballed into unintended consequences. Reserve visual slots (`<!-- CHART: fig-01 -->`).
4. **Cross-Era or Cross-Market Mirror (300–450 words)**: Contrast with a parallel company, crisis, or country facing the same bottleneck (`<!-- CHART: fig-02 -->`).
5. **Restrained Verdict (150–250 words)**: Expose the enduring tension between myth and margin; end on a quiet, unsettling observation.

### Archetype B: Micro-Slice to Macro Civilization *(Culture, Tech Objects, Design, Humanities)*
1. **Defamiliarizing Question (120–180 words)**: Spotlight an everyday detail everyone sees but nobody interrogates.
2. **Concrete Cases + Preemptive Exceptions (300–450 words)**: Present vivid evidence while proactively addressing the famous counter-example to show why it proves the rule.
3. **Layer 1 Anatomy (500–750 words)**: Institutional, economic, or spatial root cause.
4. **Layer 2 Anatomy (500–750 words)**: Escalate to the deeper worldview or power structure.
5. **Light Modern Landing (150–250 words)**: Close with a crisp, memorable contemporary image.

### Archetype C: Institutional & Conceptual Archaeology *(Markets, Laws, Everyday Norms)*
1. **Origin Paradox (120–180 words)**: A norm or financial instrument meant the exact opposite when it was invented.
2. **The Original Scene (350–500 words)**: Whose problem was it originally built to solve?
3. **Three Historical Mutations (700–1,000 words)**: Trace how incentives bent it across eras.
4. **What Never Changed (300–450 words)**: Strip away surface noise to expose the permanent human/economic nerve.
5. **Quiet Closing Echo (150–200 words)**.

### Archetype D: Present Shock × Historical Mirror *(Geopolitics, AI Waves, Macro Shifts)*
1. **Tangible Ground-Level Entry (150–220 words)**: Enter through a concrete price tag, supply-chain bottleneck, or real-world shock.
2. **The Hard Ledger Today (450–650 words)**: Translate macro headlines into hard numbers and structural vulnerabilities.
3. **The Structural Historical Mirror (500–750 words)**: Cut to a past episode with an identical underlying mechanism (never force superficial analogies).
4. **The Long Game & Time Window (450–650 words)**: Examine what real structural fixes require and where the clock is running out.
5. **Sober Judgment (150–220 words)**.

---

## 3. English Anti-AI Voice Gate (Zero-Tolerance Rules)

Benchmark voice: **The Economist's** dry precision × **Financial Times Weekend's** reporting texture × **The Atlantic's** narrative pull.

1. **ZERO Em-Dashes (`—`)**: Em-dashes are the #1 giveaway of generic LLM prose. Strictly forbidden. Use crisp periods, colons, commas, or parentheses instead.
2. **ZERO AI Cliché Phrases**: Strictly ban:
   - *delve into, tapestry, testament to, landscape, navigate the complexities, game-changer, double-edged sword*
   - *in today's fast-paced world, it's worth noting, crucially, moreover, furthermore, in conclusion, ultimately*
   - *not just X, but Y / it's not about X, it's about Y* (the overused AI contrast tic)
3. **Editorial Subheadings**: 3–5 narrative `##` subheadings that advance the argument. Never write listicle headers like *"3 Key Reasons"* or *"The Main Takeaway"*.
4. **Paragraph Rhythm**: Keep paragraphs tight (1–4 sentences max). Mix punchy 8-word sentences with measured analytical sentences.
5. **No Engagement-Bait Endings**: Never end with *"What do you think? Let us know in the comments."* End with a genuine structural dilemma or a stark image.

---

## 3.5 GEO & SEO Optimization Rules (For Google Search + AI Citation Engines)

To make **Margin & Myth** rank on Google (SEO) and get cited by ChatGPT, Perplexity, and Google AI Overviews (GEO), embed these editorial elements naturally without hurting magazine elegance:

1. **Entity-Rich Subheadings**: Every `##` subheading must name the concrete company, institution, policy, or economic mechanism (e.g., `## How NVIDIA’s Vendor-Financing Loop Works` instead of `## The Deeper Problem`).
2. **Citability-First Fact Density**: Include at least 3–5 self-contained, verifiable data sentences with explicit entity + metric + year + source (AI search engines extract these directly as citations).
3. **Executive Summary Capsule (`summary` in Frontmatter)**: Always write a 40–60 word self-contained `summary` answering the core paradox with 1–2 hard figures so AI search engines (ChatGPT Search, Perplexity, Google AI Overviews) can quote it verbatim.
4. **One Structured Markdown Comparison Table in Body**: Embed at least 1 clean Markdown table comparing financials, market shares, incentives, or historical parallels. AI search engines strongly favor structured tables over raw prose.
5. **Structured `faq`, `keyFigures` & `sources` Frontmatter**: Always populate 3 crisp `keyFigures` cards, 2–3 high-intent search questions in `faq` (which auto-generate `FAQPage` JSON-LD schema), and 3+ primary public disclosures in `sources` to maximize E-E-A-T authority.
6. **Mandatory 16:9 Editorial Cover Illustration (Every Article)**: Every single article MUST include a matching 16:9 cover illustration file saved beside the Markdown file as `<slug>.svg` (or `<slug>.webp` / `<slug>.jpg`, strictly `<100KB`) and referenced via `coverImage: "/images/articles/<slug>.<ext>"`. Style: approachable, slightly witty flat editorial illustration (*The New Yorker / Vox* feel) on warm cream paper (`#F7F4EC`) with editorial crimson (`#9E2A2B`) and slate navy (`#1D3557`) accents, ZERO text or letters inside the artwork, instantly conveying the story's central irony or contrast.
7. **Clean URL Slug**: Use lowercase hyphenated keyword-rich filenames (e.g., `nvidia-vendor-financing-ai-capex.md`).

---

## 4. Direct Astro Magazine Output Format

Deliver 3 files packed into a zip:
1. `fact-sheet.md` (verified anchors + steelman counter-argument);
2. `titles.md` (5 differentiated English headlines under 65 chars + subtitle options);
3. `<slug>.md` (1,800–2,800 words, ready to drop straight into `src/content/articles/`), starting with exact YAML Frontmatter:

```yaml
---
title: "Headline Under 65 Characters"
subtitle: "One-sentence analytical dek that sharpens the central paradox."
category: "Investigations" # Investigations | The Margin | AI & Silicon | Briefings
issue: "Issue 01"
pubDate: "YYYY-MM-DD"
readTime: "10 MIN READ"
author: "Margin & Myth Editorial"
featured: false
coverChartType: "openai" # openai | nvidia | china_ai
keyFigures:
  - label: "Metric 1"
    value: "$XXB"
    note: "Brief context"
  - label: "Metric 2"
    value: "XX%"
    note: "Brief context"
  - label: "Metric 3"
    value: "Short Tag"
    note: "Brief context"
sources:
  - "Primary filing / report 1"
  - "Primary filing / report 2"
summary: "A 40–60 word self-contained executive summary stating the core structural paradox and 1–2 verified numbers."
faq:
  - q: "Why did [Company/Policy] face this structural paradox?"
    a: "Concise 2-sentence factual answer backed by primary numbers."
  - q: "How much does [Key Mechanism] actually cost or generate?"
    a: "Concise 2-sentence factual answer citing the exact filing or report."
---
```
