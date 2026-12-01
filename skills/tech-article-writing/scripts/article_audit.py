#!/usr/bin/env python3
"""Tech Article Writing 稿件结构与版式确定性体检 CLI（纯 Python 标准库）。

支持标准 Markdown 与飞书导出 Markdown（自动剥离 <synced-source> 等同步目录块）。
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

ARCHETYPES: dict[str, dict[str, Any]] = {
    "101-ladder": {
        "name": "101 演进阶梯长文",
        "avg_para_range": (45, 95),
        "bold_ratio_range": (0.25, 0.65),
        "capsules_min": 2,
        "visual_max_gap_cn": 2200,
        "require_visual": True,
        "require_epistemic": False,
        "preferred_persona": "bishi_mixed",
        "desc": "从最小原型按问题阶梯递进，配知识胶囊与边界泼冷水",
    },
    "mechanism-deep-dive": {
        "name": "硬核底层机制剥洋葱剖析",
        "avg_para_range": (45, 90),
        "bold_ratio_range": (0.20, 0.68),
        "capsules_min": 1,
        "visual_max_gap_cn": 2400,
        "require_visual": True,
        "require_epistemic": True,
        "preferred_persona": "bishi_mixed",
        "desc": "反常识悖论破冰，二八倾斜深拆协议/双路径/经济账",
    },
    "product-forensics": {
        "name": "标杆产品法医级逆向与二手升维",
        "avg_para_range": (45, 90),
        "bold_ratio_range": (0.20, 0.60),
        "capsules_min": 0,
        "visual_max_gap_cn": 2500,
        "require_visual": True,
        "require_epistemic": True,
        "preferred_persona": "objective_or_bishi",
        "desc": "严守四级证据边界，拆解标杆产品并升维通用架构",
    },
    "architecture-rfc": {
        "name": "系统架构 RFC 与渐进落地",
        "avg_para_range": (40, 88),
        "bold_ratio_range": (0.18, 0.60),
        "capsules_min": 1,
        "visual_max_gap_cn": 2400,
        "require_visual": True,
        "require_epistemic": True,
        "preferred_persona": "bishi_mixed",
        "desc": "逆主流提问、最小协议代码、防杠接缝与轻量单进程起步",
    },
    "industry-essay": {
        "name": "行业随笔与范式思辨",
        "avg_para_range": (45, 95),
        "bold_ratio_range": (0.25, 0.68),
        "capsules_min": 1,
        "visual_max_gap_cn": 2600,
        "require_visual": True,
        "require_epistemic": False,
        "preferred_persona": "bishi_mixed",
        "desc": "文化/现实刺痛开局，历史纵轴或双刀排除法，落到抓手与分众寄语",
    },
    "hands-on-manual": {
        "name": "Code-First 实操教程与工具手册",
        "avg_para_range": (25, 85),
        "bold_ratio_range": (0.18, 0.60),
        "capsules_min": 0,
        "visual_max_gap_cn": 4500,
        "require_visual": False,
        "require_epistemic": False,
        "preferred_persona": "any",
        "desc": "成果/代码先行，二八重点深拆，强调可复制配置与实跑验证",
    },
}

HOLLOW_OPENING_PATTERNS: list[tuple[str, str]] = [
    (r"随着.{0,18}(?:飞速|快速|不断|蓬勃)发展", "宏大套话起手（随着……发展）"),
    (r"在当今.{0,14}时代", "宏大套话起手（在当今……时代）"),
    (r"本文(?:将)?带(?:您|你)深入", "营销/教程模板起手（本文将带您深入）"),
    (r"正深刻(?:重塑|改变|影响)", "空洞宏大叙事（正深刻重塑/改变）"),
]

# 仅作初稿高频 AI 腔粗筛，严禁扩张为完整词典；深度去 AI 味与表达清洗统一单向交由 haohao-shuohua。
AI_CLICHE_PATTERNS: list[tuple[str, str]] = [
    (r"总而言之", "AI 套话「总而言之」→ 直接给判断或换具体收束"),
    (r"综上所述", "AI 套话「综上所述」→ 删去过渡套话直接落结论"),
    (r"不难发现", "AI 套话「不难发现」→ 直接陈述发现的事实"),
    (r"毋庸置疑", "AI 套话「毋庸置疑」→ 用具体证据替代强词断言"),
    (r"值得关注的是|值得注意的是", "AI 套话「值得注意/关注的是」→ 直接说重点"),
    (r"是一把双刃剑", "AI 套话「是一把双刃剑」→ 拆出具体收益与具体代价"),
    (r"让我们拭目以待", "AI 软尾「让我们拭目以待」→ 改用开放问题或具体风险预警"),
    (r"赋能", "黑话「赋能」→ 换成具体动词（省去/接管/加速/降低）"),
    (r"生态闭环", "空洞黑话「生态闭环」→ 说清具体哪两个环节形成回流"),
    (r"痛点与机遇并存", "空洞对仗「痛点与机遇并存」→ 讲清具体卡点和机会"),
    (r"前所未有的(?:变革|机遇|挑战)", "夸张修饰「前所未有的……」→ 用数据或具体变化替代"),
    (r"深刻重塑", "空洞修饰「深刻重塑」→ 换成可观察的结构变化"),
]

CLICHE_HEADINGS = {"引言", "概述与背景", "总结与展望", "结语与展望", "未来展望", "总结与思考"}

EPISTEMIC_SIGNALS = re.compile(
    r"(?:截至|以\s*20\d{2}\s*年|实测|逻辑归纳|推断|尚未公开|未公开|不作(?:进一步)?假设|边界|本文扩展|不代表|未能证实|没有运行|未计入|inferred|Verified)"
)

CJK_RE = re.compile(r"[\u4e00-\u9fff]")
CJK_ASCII_LEFT = re.compile(r"([\u4e00-\u9fff])([A-Za-z0-9])")
CJK_ASCII_RIGHT = re.compile(r"([A-Za-z0-9])([\u4e00-\u9fff])")
# 左侧（汉字+英文/数字）仅豁免「第1」「第20」类序数，防漏报「在2026年」
LEFT_SPACING_EXEMPT = re.compile(r"^第[0-9]+")
# 右侧（英文/数字+汉字）锚定在交界处豁免合法复合词（如 B端、2026年、10次、工业级等）
RIGHT_SPACING_EXEMPT_PREFIX = re.compile(r"(?:^|[^A-Za-z0-9])(?:[BCbc]|[0-9]+|[A-Za-z0-9]+)$")
RIGHT_SPACING_EXEMPT_UNITS = re.compile(
    r"^(?:后|年|月|日|号|个|次|条|章|节|篇|层|步|点|种|类|倍|万|亿|千|百|元|分|秒|人|份|张|块|段|行|字|版|期|轮|台|把|家|位|页|天|周|岁|小时|分钟|毫秒|天内)"
)
YAML_KEY_LINE = re.compile(r"^[A-Za-z_][A-Za-z0-9_.-]*\s*:")


@dataclass
class Issue:
    severity: str  # P0, P1, P2
    category: str
    message: str
    lines: list[int] = field(default_factory=list)
    suggestion: str = ""


def count_cn(text: str) -> int:
    return len(CJK_RE.findall(text))


def strip_inline_markup_for_spacing(line: str) -> str:
    # Remove inline code, markdown links/images, HTML tags, URLs, media placeholders
    s = re.sub(r"`[^`]*`", " ", line)
    s = re.sub(r"\[\[.*?\]\]", " ", s)
    s = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", s)
    s = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", s)
    s = re.sub(r"<[^>]+>", " ", s)
    s = re.sub(r"https?://\S+", " ", s)
    return s


def find_spacing_glitches(line: str) -> list[str]:
    clean = strip_inline_markup_for_spacing(line)
    hits: list[str] = []
    for m in CJK_ASCII_LEFT.finditer(clean):
        tail = clean[m.start() : min(len(clean), m.end() + 5)]
        if LEFT_SPACING_EXEMPT.match(tail):
            continue
        ctx = clean[max(0, m.start() - 2) : min(len(clean), m.end() + 4)]
        hits.append(ctx.strip())
    for m in CJK_ASCII_RIGHT.finditer(clean):
        ascii_ch, cjk_ch = m.group(1), m.group(2)
        before = clean[max(0, m.start() - 6) : m.start() + 1]
        after = clean[m.end() - 1 : min(len(clean), m.end() + 3)]
        is_exempt = False
        if cjk_ch == "端" and re.search(r"(?:^|[^A-Za-z0-9])[BCbc]$", before):
            is_exempt = True
        elif ascii_ch.isdigit() and RIGHT_SPACING_EXEMPT_UNITS.match(after):
            is_exempt = True
        elif cjk_ch == "级" and RIGHT_SPACING_EXEMPT_PREFIX.search(before):
            is_exempt = True
        if is_exempt:
            continue
        ctx = clean[max(0, m.start() - 3) : min(len(clean), m.end() + 3)]
        hits.append(ctx.strip())
    return hits


def detect_yaml_frontmatter_lines(raw_lines: list[str]) -> set[int]:
    """仅当首行为 `---`、存在闭合 `---` 且中间非空行全部符合 YAML frontmatter 格式时才跳过。"""
    if not raw_lines or raw_lines[0].strip() != "---":
        return set()
    close_idx: int | None = None
    has_key = False
    for j in range(1, len(raw_lines)):
        ln = raw_lines[j]
        st = ln.strip()
        if st == "---":
            close_idx = j
            break
        if not st:
            continue
        if YAML_KEY_LINE.match(ln):
            has_key = True
            continue
        if has_key and (ln.startswith((" ", "\t")) or re.match(r"^-\s+\S", ln) or st.startswith("#")):
            continue
        if not has_key and ln.startswith((" ", "\t")) and st.startswith("#"):
            continue
        # 遇到普通正文、Markdown 标题等非 YAML 行，说明首行 `---` 不是 frontmatter
        return set()
    if close_idx is not None and has_key:
        return set(range(0, close_idx + 1))
    return set()


def analyze_document(text: str, archetype_id: str | None = None) -> dict[str, Any]:
    raw_lines = text.splitlines()
    # Build line mask skipping validated YAML frontmatter and <synced-source> blocks
    skip_lines: set[int] = detect_yaml_frontmatter_lines(raw_lines)

    in_synced = False
    for i, line in enumerate(raw_lines):
        if "<synced-source" in line:
            in_synced = True
        if in_synced:
            skip_lines.add(i)
        if "</synced-source>" in line:
            in_synced = False

    # First pass: classify every active line (code, visual, heading, hr, table, callout, blockquote, list, prose)
    headings: list[tuple[int, int, str]] = []  # (line_no, level, title)
    code_blocks: list[tuple[int, int, str]] = []  # (start_line, line_count, lang)
    visual_lines: list[tuple[int, str]] = []  # (line_no, kind)
    callout_lines: list[int] = []
    capsule_lines: list[int] = []
    table_lines: list[int] = []
    hr_lines: list[int] = []
    prose_blocks: list[dict[str, Any]] = []

    in_fenced_code = False
    in_pre_code = False
    code_start = 0
    code_lang = ""
    code_len = 0

    in_table = False
    consecutive_prose = 0
    consecutive_prose_cn = 0
    max_consecutive_prose = 0
    prose_run_warnings: list[tuple[int, int, int]] = []  # (start_line, run_len, run_cn)
    prose_run_start = 0
    prose_run_flagged = False

    # For tracking max gap without visual/table/code
    cn_since_anchor = 0
    anchor_gap_start = 1
    max_gap_without_anchor = (0, 1, 1)  # (cn_chars, start_line, end_line)
    cn_since_visual = 0
    visual_gap_start = 1
    max_gap_without_visual = (0, 1, 1)

    total_cn = 0
    prose_text_lines: list[tuple[int, str]] = []

    for i, line in enumerate(raw_lines):
        line_no = i + 1
        if i in skip_lines:
            continue
        stripped = line.strip()

        # Skip pure Feishu structural wrappers
        if stripped in {"[GRID_START]", "[GRID_END]", "[COL]", "[/COL]"} or stripped.startswith("[GRID_START") or stripped.startswith("[COL ") or stripped.startswith("[[SYNCED_REF"):
            continue

        # Fenced code blocks
        if not in_pre_code and stripped.startswith("```"):
            if not in_fenced_code:
                in_fenced_code = True
                code_start = line_no
                code_lang = stripped[3:].strip().lower()
                code_len = 0
                if code_lang == "mermaid":
                    visual_lines.append((line_no, "mermaid"))
                    if cn_since_visual > max_gap_without_visual[0]:
                        max_gap_without_visual = (cn_since_visual, visual_gap_start, line_no)
                    cn_since_visual = 0
                    visual_gap_start = line_no
                if cn_since_anchor > max_gap_without_anchor[0]:
                    max_gap_without_anchor = (cn_since_anchor, anchor_gap_start, line_no)
                cn_since_anchor = 0
                anchor_gap_start = line_no
                consecutive_prose = 0
                consecutive_prose_cn = 0
                prose_run_flagged = False
            else:
                in_fenced_code = False
                if code_lang != "mermaid":
                    code_blocks.append((code_start, code_len, code_lang))
            continue

        if in_fenced_code:
            code_len += 1
            continue

        # Feishu <pre> code blocks
        if stripped.startswith("<pre"):
            in_pre_code = True
            code_start = line_no
            m_lang = re.search(r'lang="([^"]+)"', stripped)
            code_lang = m_lang.group(1) if m_lang else ""
            code_len = 0
            if cn_since_anchor > max_gap_without_anchor[0]:
                max_gap_without_anchor = (cn_since_anchor, anchor_gap_start, line_no)
            cn_since_anchor = 0
            anchor_gap_start = line_no
            consecutive_prose = 0
            consecutive_prose_cn = 0
            prose_run_flagged = False
            if "</pre>" in stripped:
                in_pre_code = False
                code_blocks.append((code_start, 1, code_lang))
            continue

        if in_pre_code:
            if "</pre>" in stripped:
                in_pre_code = False
                code_blocks.append((code_start, max(1, code_len), code_lang))
            else:
                code_len += 1
            continue

        if not stripped:
            continue

        # Visuals & placeholders
        is_visual = False
        if re.search(r"!\[[^\]]*\]\([^)]+\)", stripped):
            visual_lines.append((line_no, "markdown_image"))
            is_visual = True
        elif re.search(r"\[\[MEDIA:(?:IMG|WHITEBOARD):", stripped):
            kind = "feishu_whiteboard" if "WHITEBOARD" in stripped else "feishu_image"
            visual_lines.append((line_no, kind))
            is_visual = True
        elif re.search(r"\[\[READONLY_BLOCK\s+type=\"isv\"\]\]", stripped):
            visual_lines.append((line_no, "feishu_isv_diagram"))
            is_visual = True
        elif re.search(r"\[(?:配图占位|白板占位|图表占位|图示占位)(?:\s*[:：][^\]]*|\s*)\]", stripped):
            visual_lines.append((line_no, "placeholder"))
            is_visual = True

        if is_visual:
            if cn_since_visual > max_gap_without_visual[0]:
                max_gap_without_visual = (cn_since_visual, visual_gap_start, line_no)
            cn_since_visual = 0
            visual_gap_start = line_no
            if cn_since_anchor > max_gap_without_anchor[0]:
                max_gap_without_anchor = (cn_since_anchor, anchor_gap_start, line_no)
            cn_since_anchor = 0
            anchor_gap_start = line_no
            consecutive_prose = 0
            consecutive_prose_cn = 0
            prose_run_flagged = False
            continue

        # Horizontal rules
        if stripped in {"---", "***", "___"}:
            hr_lines.append(line_no)
            consecutive_prose = 0
            consecutive_prose_cn = 0
            prose_run_flagged = False
            in_table = False
            continue

        # Headings
        m_h = re.match(r"^(#{1,4})\s+(.+)$", stripped)
        if m_h:
            lvl = len(m_h.group(1))
            title = m_h.group(2).strip()
            headings.append((line_no, lvl, title))
            consecutive_prose = 0
            consecutive_prose_cn = 0
            prose_run_flagged = False
            in_table = False
            continue

        # Tables (both standard markdown & Feishu pipe rows)
        if stripped.startswith("|") or re.match(r"^\|[\s:|-]+\|$", stripped):
            if not in_table:
                table_lines.append(line_no)
                in_table = True
                if cn_since_anchor > max_gap_without_anchor[0]:
                    max_gap_without_anchor = (cn_since_anchor, anchor_gap_start, line_no)
                cn_since_anchor = 0
                anchor_gap_start = line_no
            consecutive_prose = 0
            consecutive_prose_cn = 0
            prose_run_flagged = False
            total_cn += count_cn(stripped)
            continue
        else:
            in_table = False

        # Callouts & Blockquotes
        if stripped.startswith(">"):
            cn_c = count_cn(stripped)
            total_cn += cn_c
            prose_text_lines.append((line_no, stripped))
            if "[CALLOUT" in stripped or re.match(r"^>\s*[🎁💡📖📦💻⚠️🔥🍭🤖😀🎛️📚]", stripped):
                callout_lines.append(line_no)
            if "你知道吗" in stripped or "题外话" in stripped:
                capsule_lines.append(line_no)
            consecutive_prose = 0
            consecutive_prose_cn = 0
            prose_run_flagged = False
            continue

        # Lists
        if re.match(r"^(?:[-*+]|\d+\.)\s+", stripped):
            cn_c = count_cn(stripped)
            total_cn += cn_c
            cn_since_anchor += cn_c
            cn_since_visual += cn_c
            prose_text_lines.append((line_no, stripped))
            consecutive_prose = 0
            consecutive_prose_cn = 0
            prose_run_flagged = False
            continue

        # Pure HTML tags / figures / comments
        if stripped.startswith("<") and stripped.endswith(">"):
            continue

        # Otherwise: Prose paragraph
        cn_c = count_cn(stripped)
        total_cn += cn_c
        cn_since_anchor += cn_c
        cn_since_visual += cn_c
        prose_text_lines.append((line_no, stripped))
        if "你知道吗" in stripped and line_no not in capsule_lines:
            # Handle callout body where 你知道吗 appears on standalone line
            if stripped.startswith("**你知道吗") or stripped.startswith("你知道吗"):
                capsule_lines.append(line_no)

        if cn_c >= 10:
            bold_spans = re.findall(r"\*\*([^*\n]+)\*\*", stripped)
            bold_cn = sum(count_cn(b) for b in bold_spans)
            prose_blocks.append(
                {
                    "line": line_no,
                    "cn": cn_c,
                    "has_bold": bool(bold_spans),
                    "bold_count": len(bold_spans),
                    "bold_cn_ratio": (bold_cn / cn_c) if cn_c > 0 else 0.0,
                    "preview": stripped[:42] + ("…" if len(stripped) > 42 else ""),
                }
            )
            if consecutive_prose == 0:
                prose_run_start = line_no
                prose_run_flagged = False
            consecutive_prose += 1
            consecutive_prose_cn += cn_c
            if consecutive_prose > max_consecutive_prose:
                max_consecutive_prose = consecutive_prose
            if not prose_run_flagged and consecutive_prose >= 5 and consecutive_prose_cn >= 450:
                prose_run_warnings.append((prose_run_start, consecutive_prose, consecutive_prose_cn))
                prose_run_flagged = True

    # Finalize trailing gaps
    last_line = len(raw_lines)
    if cn_since_visual > max_gap_without_visual[0]:
        max_gap_without_visual = (cn_since_visual, visual_gap_start, last_line)
    if cn_since_anchor > max_gap_without_anchor[0]:
        max_gap_without_anchor = (cn_since_anchor, anchor_gap_start, last_line)

    # Full cleaned text for regex checks (excluding code & synced blocks)
    joined_prose = "\n".join(txt for _, txt in prose_text_lines)

    # Metrics summary
    para_lens = [p["cn"] for p in prose_blocks]
    avg_para = round(statistics.mean(para_lens), 1) if para_lens else 0.0
    med_para = round(statistics.median(para_lens), 1) if para_lens else 0.0
    max_para = max(para_lens) if para_lens else 0
    over_180 = [p for p in prose_blocks if 180 < p["cn"] <= 220]
    over_220 = [p for p in prose_blocks if p["cn"] > 220]
    bold_paras = sum(1 for p in prose_blocks if p["has_bold"])
    bold_ratio = round(bold_paras / len(prose_blocks), 3) if prose_blocks else 0.0
    over_bolded = [p for p in prose_blocks if p["cn"] >= 60 and p["bold_cn_ratio"] > 0.55]

    # Spacing audit
    spacing_hits: list[dict[str, Any]] = []
    for ln, txt in prose_text_lines:
        glitches = find_spacing_glitches(txt)
        if glitches:
            spacing_hits.append({"line": ln, "samples": glitches[:3]})

    # AI cliché & hollow opening audit
    hollow_hits: list[dict[str, Any]] = []
    first_3_prose = prose_blocks[:3]
    first_3_lines = {p["line"] for p in first_3_prose}
    for ln, txt in prose_text_lines:
        if ln in first_3_lines:
            for pat, desc in HOLLOW_OPENING_PATTERNS:
                if re.search(pat, txt):
                    hollow_hits.append({"line": ln, "reason": desc, "snippet": txt[:45]})

    cliche_hits: list[dict[str, Any]] = []
    for ln, txt in prose_text_lines:
        for pat, desc in AI_CLICHE_PATTERNS:
            if re.search(pat, txt):
                cliche_hits.append({"line": ln, "reason": desc, "snippet": txt[:45]})

    # Persona & rhetoric counts
    bishi_cnt = len(re.findall(r"笔者", joined_prose))
    wo_cnt = len(re.findall(r"(?<![自你他它])我(?![们国司])", joined_prose))
    women_cnt = len(re.findall(r"我们", joined_prose))
    ni_cnt = len(re.findall(r"你(?!知道吗)", joined_prose))
    bushi_ershi = len(re.findall(r"不是.{1,30}?而是", joined_prose))
    budengyu = len(re.findall(r"不等于|并不等于|不是一回事", joined_prose))
    epistemic_cnt = len(EPISTEMIC_SIGNALS.findall(joined_prose))

    # H2 section balance check
    h1s = [h for h in headings if h[1] == 1]
    h2s = [h for h in headings if h[1] == 2]
    h3s = [h for h in headings if h[1] == 3]
    cliche_heading_hits = [(ln, t) for ln, _, t in headings if t.strip("# ").strip() in CLICHE_HEADINGS]
    long_code_blocks = [(st, cnt, lg) for st, cnt, lg in code_blocks if cnt > 55]

    # Build actionable issues list
    cfg = ARCHETYPES.get(archetype_id, ARCHETYPES["mechanism-deep-dive"]) if archetype_id else None
    issues: list[Issue] = []

    # 1. Skeleton checks
    if len(h2s) < 3 and len(h3s) < 5:
        issues.append(
            Issue(
                "P0",
                "标题骨架",
                f"一级大章过少（H2={len(h2s)}, H3={len(h3s)}），缺乏清晰推进骨架。",
                suggestion="参考 templates/article-blueprints.md 建立 5–8 个职责分明的 H2 章节。",
            )
        )
    if cliche_heading_hits:
        issues.append(
            Issue(
                "P2",
                "标题骨架",
                f"发现模板化弱标题：{', '.join(f'L{ln}「{t}」' for ln, t in cliche_heading_hits)}。",
                lines=[ln for ln, _ in cliche_heading_hits],
                suggestion="将泛化标题改为有观点或动作指向的短句/两字意象标题。",
            )
        )

    # 2. Hollow opening & AI clichés
    if hollow_hits:
        issues.append(
            Issue(
                "P0",
                "开篇立靶",
                f"前 3 段命中宏大/套话开篇（{len(hollow_hits)} 处）：{hollow_hits[0]['reason']}。",
                lines=sorted({h["line"] for h in hollow_hits}),
                suggestion="删去百科式铺垫，改为反常识悖论、一线痛点或去魅剥皮开局。",
            )
        )
    if len(cliche_hits) >= 3:
        issues.append(
            Issue(
                "P0",
                "AI 套话",
                f"检测到 {len(cliche_hits)} 处典型 AI 腔/黑话（如：{cliche_hits[0]['reason']}）。",
                lines=sorted({h["line"] for h in cliche_hits})[:8],
                suggestion="先替换空洞套话为具体事实与边界判断，定稿后再交 haohao-shuohua 按标准档清洗。",
            )
        )
    elif cliche_hits:
        issues.append(
            Issue(
                "P1",
                "AI 套话",
                f"检测到 {len(cliche_hits)} 处疑似 AI 套话（如：{cliche_hits[0]['reason']}）。",
                lines=sorted({h["line"] for h in cliche_hits}),
                suggestion="替换为具体动作、事实或因果判断，并在完稿后过 haohao-shuohua。",
            )
        )

    # 3. Paragraph breathability
    if over_220:
        issues.append(
            Issue(
                "P0",
                "超长憋气段",
                f"有 {len(over_220)} 个自然段超过 220 汉字（最长 {max_para} 字），严重影响扫读。",
                lines=[p["line"] for p in over_220[:8]],
                suggestion="拆分为 60–120 字短段，或将并列论点转为列表/表格。",
            )
        )
    if over_180:
        issues.append(
            Issue(
                "P1",
                "偏长段落",
                f"有 {len(over_180)} 个自然段在 181–220 汉字之间（均长 {avg_para} 字，中位 {med_para} 字）。",
                lines=[p["line"] for p in over_180[:6]],
                suggestion="检查是否把两个独立判断揉进了一段，建议拆段并提炼 1 句加粗脊梁。",
            )
        )
    if prose_run_warnings:
        issues.append(
            Issue(
                "P1",
                "文字墙节奏",
                f"出现 {len(prose_run_warnings)} 处连续 ≥5 段且累计 ≥450 字的纯文字墙（最长连排 {max_consecutive_prose} 段）。",
                lines=[st for st, _, _ in prose_run_warnings[:5]],
                suggestion="每 3–4 段穿插小标题、短断言独段、表格、胶囊或配图占位。",
            )
        )

    # 4. Bold secondary scanning layer
    bold_lo, bold_hi = cfg["bold_ratio_range"] if cfg else (0.18, 0.68)
    if len(prose_blocks) >= 12:
        if bold_ratio < 0.12:
            issues.append(
                Issue(
                    "P0",
                    "二级扫读层",
                    f"粗体覆盖率过低（仅 {bold_ratio*100:.1f}% 段落含粗体，建议 {bold_lo*100:.0f}%–{bold_hi*100:.0f}%），长文缺乏扫读脊梁。",
                    suggestion="只为每节的核心论断、段首钉子与关键数据加粗，让读者扫粗体即可抓 70% 主干。",
                )
            )
        elif bold_ratio < bold_lo:
            issues.append(
                Issue(
                    "P1",
                    "二级扫读层",
                    f"粗体覆盖率偏低（{bold_ratio*100:.1f}%，该文体参考区间 {bold_lo*100:.0f}%–{bold_hi*100:.0f}%）。",
                    suggestion="在关键反转句与核心结论处补足加粗锚点。",
                )
            )
        elif bold_ratio > 0.78:
            issues.append(
                Issue(
                    "P1",
                    "二级扫读层",
                    f"粗体过密（{bold_ratio*100:.1f}% 段落含粗体），重点反而被稀释。",
                    suggestion="删去次要修饰性加粗，每段最多保留 1–2 处核心锚点。",
                )
            )
    if over_bolded:
        issues.append(
            Issue(
                "P1",
                "整段加粗",
                f"有 {len(over_bolded)} 个 ≥60 字的长段落超过 55% 字数被加粗。",
                lines=[p["line"] for p in over_bolded[:5]],
                suggestion="只保留最核心的 15–30 字加粗，勿整段涂黑。",
            )
        )

    # 5. Capsules & code density
    if cfg and total_cn >= 3000 and len(capsule_lines) < cfg["capsules_min"]:
        issues.append(
            Issue(
                "P2",
                "知识胶囊",
                f"全文约 {total_cn} 汉字但仅有 {len(capsule_lines)} 个「你知道吗」知识胶囊（该文体建议 ≥{cfg['capsules_min']} 个）。",
                suggestion="把词源补课、防脑补排雷或经济学算账抽进 `> 🎁/💡 **你知道吗——XXX？**`，让主线更轻快。",
            )
        )
    if long_code_blocks:
        issues.append(
            Issue(
                "P1",
                "代码块长度",
                f"发现 {len(long_code_blocks)} 处超过 55 行的超长代码块（最长 {max(x[1] for x in long_code_blocks)} 行）。",
                lines=[x[0] for x in long_code_blocks],
                suggestion="正文代码尽量精简至 10–35 行；完整长脚本请加 `// ─── Phase N ───` 分块或移至附录/仓库链接。",
            )
        )

    # 6. Visual pacing（未指定 --archetype 时仍保留通用配图占位节奏兜底检查）
    require_visual = cfg["require_visual"] if cfg else True
    visual_max_gap = cfg["visual_max_gap_cn"] if cfg else 2500
    if require_visual and total_cn >= 2000:
        if len(visual_lines) == 0:
            issues.append(
                Issue(
                    "P0",
                    "配图节奏",
                    f"正文约 {total_cn} 汉字但无任何配图、白板或 `[配图占位: ...]` / `[白板占位: ...]` 标记。",
                    suggestion="每 1,200–2,000 字安排 1 处核心概念图或 Mermaid 白板占位，待正文清洗冻结后交 article-visual-system 落地。",
                )
            )
        elif max_gap_without_visual[0] > visual_max_gap:
            issues.append(
                Issue(
                    "P1",
                    "无图跨度过长",
                    f"存在连续 {max_gap_without_visual[0]} 汉字无配图/图表占位（L{max_gap_without_visual[1]}–L{max_gap_without_visual[2]}）。",
                    lines=[max_gap_without_visual[1], max_gap_without_visual[2]],
                    suggestion="在该区间核心架构或对比节点插入 1 处 `[配图占位: ...]` 或 `[白板占位: ...]`。",
                )
            )

    # 7. CJK-ASCII spacing
    if len(spacing_hits) >= 15:
        sample_str = "、".join(spacing_hits[0]["samples"][:2])
        issues.append(
            Issue(
                "P1",
                "中英排版空格",
                f"有 {len(spacing_hits)} 行存在中英文/中数粘连（示例：{sample_str}）。",
                lines=[s["line"] for s in spacing_hits[:8]],
                suggestion="汉字与英文术语/数字间保留半角空格（行内代码与专名如 B端/3D 已豁免）。",
            )
        )
    elif spacing_hits:
        sample_str = "、".join(spacing_hits[0]["samples"][:2])
        issues.append(
            Issue(
                "P2",
                "中英排版空格",
                f"有 {len(spacing_hits)} 行存在少量中英/中数粘连（示例：{sample_str}）。",
                lines=[s["line"] for s in spacing_hits[:6]],
                suggestion="顺手补齐半角空格以提升阅读清爽度。",
            )
        )

    # 8. Epistemic boundary check
    if cfg and cfg["require_epistemic"] and epistemic_cnt < 2:
        issues.append(
            Issue(
                "P1",
                "证据边界声明",
                f"当前体裁（{cfg['name']}）强调证据边界洁癖，但文中仅检测到 {epistemic_cnt} 处边界/版本/实测限定信号。",
                suggestion="显式注明观测日期与版本，区分实测确认、逻辑归纳、有据推断与未知留白。",
            )
        )

    # 9. Persona sanity check
    if bishi_cnt >= 4 and wo_cnt >= 8 and archetype_id in {"mechanism-deep-dive", "product-forensics", "architecture-rfc"}:
        issues.append(
            Issue(
                "P2",
                "人称一致性",
                f"文中同时高频出现「笔者」({bishi_cnt} 次) 与「我」({wo_cnt} 次)。",
                suggestion="核查是否按功能切档（亲历故事用「我」、架构判断用「笔者」）；如系随机混用请统一主档。",
            )
        )

    p0_cnt = sum(1 for x in issues if x.severity == "P0")
    p1_cnt = sum(1 for x in issues if x.severity == "P1")
    p2_cnt = sum(1 for x in issues if x.severity == "P2")

    return {
        "archetype": archetype_id or "auto",
        "archetype_name": cfg["name"] if cfg else "通用技术长文",
        "metrics": {
            "total_cn_chars": total_cn,
            "headings": {"h1": len(h1s), "h2": len(h2s), "h3": len(h3s)},
            "horizontal_rules": len(hr_lines),
            "paragraphs": {
                "count": len(prose_blocks),
                "avg_cn": avg_para,
                "median_cn": med_para,
                "max_cn": max_para,
                "over_180_count": len(over_180),
                "over_220_count": len(over_220),
                "max_consecutive_plain": max_consecutive_prose,
            },
            "bold_layer": {
                "bold_paragraph_ratio": bold_ratio,
                "over_bolded_paragraphs": len(over_bolded),
            },
            "components": {
                "callouts": len(callout_lines),
                "knowledge_capsules": len(capsule_lines),
                "tables": len(table_lines),
                "code_blocks": len(code_blocks),
                "long_code_blocks_over_55": len(long_code_blocks),
                "visuals_and_placeholders": len(visual_lines),
                "max_cn_gap_without_visual": max_gap_without_visual[0],
                "max_cn_gap_without_anchor": max_gap_without_anchor[0],
            },
            "rhetoric_and_voice": {
                "bishi": bishi_cnt,
                "wo": wo_cnt,
                "women": women_cnt,
                "ni": ni_cnt,
                "bushi_ershi": bushi_ershi,
                "budengyu": budengyu,
                "epistemic_signals": epistemic_cnt,
            },
            "hygiene": {
                "spacing_glitch_lines": len(spacing_hits),
                "hollow_opening_hits": len(hollow_hits),
                "ai_cliche_hits": len(cliche_hits),
            },
        },
        "summary": {
            "status": "FAIL_P0" if p0_cnt > 0 else ("WARN_P1" if p1_cnt > 0 else "PASS"),
            "p0": p0_cnt,
            "p1": p1_cnt,
            "p2": p2_cnt,
        },
        "issues": [
            {
                "severity": it.severity,
                "category": it.category,
                "message": it.message,
                "lines": it.lines,
                "suggestion": it.suggestion,
            }
            for it in sorted(issues, key=lambda x: {"P0": 0, "P1": 1, "P2": 2}[x.severity])
        ],
    }


def render_human_report(file_path: str, res: dict[str, Any]) -> str:
    m = res["metrics"]
    s = res["summary"]
    lines: list[str] = [
        f"=== 技术文章稿件体检报告：{Path(file_path).name} ===",
        f"体裁基准：{res['archetype_name']} ({res['archetype']}) | 结论：{s['status']} (P0={s['p0']}, P1={s['p1']}, P2={s['p2']})",
        "",
        "【核心结构指标】",
        f"  - 正文汉字：{m['total_cn_chars']} 字 | 标题：H1={m['headings']['h1']}, H2={m['headings']['h2']}, H3={m['headings']['h3']} | 分割线：{m['horizontal_rules']}",
        f"  - 段落节奏：{m['paragraphs']['count']} 段 | 均长 {m['paragraphs']['avg_cn']} 字（中位 {m['paragraphs']['median_cn']} 字，最长 {m['paragraphs']['max_cn']} 字）| >180字={m['paragraphs']['over_180_count']}，>220字={m['paragraphs']['over_220_count']} | 最长连排纯段={m['paragraphs']['max_consecutive_plain']}",
        f"  - 二级扫读：粗体段落占比 {m['bold_layer']['bold_paragraph_ratio']*100:.1f}% | 整段过粗={m['bold_layer']['over_bolded_paragraphs']}",
        f"  - 构件密度：Callout={m['components']['callouts']}（你知道吗胶囊={m['components']['knowledge_capsules']}）| 表格={m['components']['tables']} | 代码块={m['components']['code_blocks']}（>55行={m['components']['long_code_blocks_over_55']}）| 配图/占位={m['components']['visuals_and_placeholders']}（最大无图跨度 {m['components']['max_cn_gap_without_visual']} 字）",
        f"  - 语态修辞：笔者={m['rhetoric_and_voice']['bishi']} / 我={m['rhetoric_and_voice']['wo']} / 我们={m['rhetoric_and_voice']['women']} / 你={m['rhetoric_and_voice']['ni']} | 纠偏句(不是…而是/不等于)={m['rhetoric_and_voice']['bushi_ershi']}+{m['rhetoric_and_voice']['budengyu']} | 证据边界信号={m['rhetoric_and_voice']['epistemic_signals']}",
        f"  - 卫生扫描：宏大开篇={m['hygiene']['hollow_opening_hits']} | AI 套话={m['hygiene']['ai_cliche_hits']} | 中英空格粘连行={m['hygiene']['spacing_glitch_lines']}",
        "",
        "【可执行修订清单】",
    ]
    if not res["issues"]:
        lines.append("  ✅ 未发现结构与版式告警！可按阶段 5 先交 haohao-shuohua 清洗定稿，正文冻结后再交 article-visual-system 出图。")
    else:
        for it in res["issues"]:
            loc = f" [行号: {', '.join(map(str, it['lines']))}]" if it["lines"] else ""
            lines.append(f"  - [{it['severity']}][{it['category']}] {it['message']}{loc}")
            if it["suggestion"]:
                lines.append(f"      → 建议：{it['suggestion']}")
    return "\n".join(lines)


def cmd_archetypes(args: argparse.Namespace) -> int:
    if args.json:
        print(json.dumps(ARCHETYPES, ensure_ascii=False, indent=2))
        return 0
    print("=== 六大技术文章体裁基准 ===")
    for aid, cfg in ARCHETYPES.items():
        lo, hi = cfg["bold_ratio_range"]
        plo, phi = cfg["avg_para_range"]
        print(f"- {aid:<20} | {cfg['name']}")
        print(f"    定位：{cfg['desc']}")
        print(
            f"    基准：段均 {plo}-{phi}字 | 粗体 {int(lo*100)}-{int(hi*100)}% | 胶囊≥{cfg['capsules_min']} | "
            f"配图必选={'是' if cfg['require_visual'] else '否'} | 证据边界={'强检查' if cfg['require_epistemic'] else '常规'}"
        )
    return 0


def cmd_audit(args: argparse.Namespace) -> int:
    path = Path(args.file)
    if not path.is_file():
        print(f"错误：找不到文件 {path}", file=sys.stderr)
        return 2
    text = path.read_text(encoding="utf-8")
    res = analyze_document(text, archetype_id=args.archetype)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(render_human_report(str(path), res))
    return 1 if res["summary"]["p0"] > 0 else 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="article_audit.py",
        description="Tech Article Writing 稿件结构、节奏与版式确定性体检工具（纯标准库）。",
        epilog="渐进式查看子命令参数：python3 article_audit.py <subcommand> --help",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_arch = sub.add_parser(
        "archetypes",
        help="列出 6 大内置文体 ID 及对应的段长/粗体/胶囊/配图体检基准",
        description="打印 6 大技术文章体裁基准表，供选型与传入 --archetype 使用。",
    )
    p_arch.add_argument("--json", action="store_true", help="以 JSON 格式输出")
    p_arch.set_defaults(func=cmd_archetypes)

    p_audit = sub.add_parser(
        "audit",
        help="对指定 Markdown 稿件运行结构、憋气段、粗体摘要、胶囊、配图、空格与 AI 套话体检",
        description="确定性检测标准 Markdown 或飞书导出 Markdown 的结构与版式健康度，并输出分级修订清单。退出码：0=PASS/WARN_P1，1=存在 P0 阻断项，2=文件不存在或参数错误。",
    )
    p_audit.add_argument("file", help="待检测的 Markdown 稿件路径")
    p_audit.add_argument(
        "--archetype",
        choices=sorted(ARCHETYPES.keys()),
        default=None,
        help="指定 6 大体裁之一以启用对应基准校验（不填则使用通用规则）",
    )
    p_audit.add_argument("--json", action="store_true", help="输出结构化 JSON 体检报告")
    p_audit.set_defaults(func=cmd_audit)
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
