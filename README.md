# skills

Personal collection of Agent Skills.

## Available Skills

- **[`video-reader`](skills/video-reader/SKILL.md)**: Download and preprocess YouTube, Bilibili, Douyin, or local videos into timestamped transcripts (`transcript.txt`), keyframe contact sheets (`frames/grid_*.jpg`), and local `.mp4` files for multimodal LLM analysis.
- **[`tech-article-writing`](skills/tech-article-writing/SKILL.md)**: Architecture-first long-form Chinese technical writing workflow with 6 article archetypes, evidence-boundary discipline, scannable layout conventions, and a deterministic Python audit CLI (`scripts/article_audit.py`).
- **[`article-visual-system`](skills/article-visual-system/SKILL.md)**: End-to-end visual storyboard and prompt compiler for technical articles with 9 curated visual styles, Style Reference anchoring, anti-prop-repetition guardrails, and a dual-track AI concept art + Mermaid whiteboard CLI (`scripts/visual_plan.py`).

## Install

```bash
# Install all skills
npx skills add suqihui1102-a11x/skills

# Or install a specific skill
npx skills add suqihui1102-a11x/skills --skill video-reader
npx skills add suqihui1102-a11x/skills --skill tech-article-writing
npx skills add suqihui1102-a11x/skills --skill article-visual-system
```
