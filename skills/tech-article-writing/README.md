# tech-article-writing

面向深度中文技术长文的写作架构 Skill，覆盖 101 科普演进、硬核底层机制剖析、标杆产品逆向、系统架构 RFC、行业范式随笔与 Code-First 工程实战六大体裁。

> `SKILL.md` 是给 Agent 执行的精简指令索引；本 `README.md` 供人类快速了解用法、目录结构、退出码约定与三技能协作流。

## 适合什么时候用

- 撰写或深度重构 **101 科普演进长文**、**底层机制剥洋葱剖析**、**标杆产品逆向拆解 / 海外爆款二手升维**、**系统架构 RFC**、**行业范式随笔**、**Code-First 实操教程与工具手册**。
- 对已有技术草稿做结构诊断、节奏体检与重写（先跑 `article_audit.py` 拿确定性修订清单）。

**不适合**：纯 API/Swagger 接口文档、纯外文逐字翻译、周报/日报/群通知/邮件等轻量日常文本。

## 三技能串行协作流（先清洗定稿，再按冻结正文出图）

```text
[1] tech-article-writing（本技能）
    选题立靶 → 选 6 大骨架 → 单案例贯穿起草（埋入 [配图占位]/[白板占位]）→ article_audit.py 门禁通过（退出码 0）
          │
          ▼
[2] haohao-shuohua（先清洗定稿）
    按标准档去 AI 味与翻译腔；保护表格/列表/知识胶囊/代码块/证据限定词/[配图占位]/[白板占位]，
    并豁免本体系 15–30 字二级扫读粗体锚点（若运行时因 disable-model-invocation 禁自动调用，则按其规范执行或显式触发）
          │
          ▼
[3] article-visual-system（正文与术语冻结后出图）
    消费定稿与全部图槽占位，锁死单篇画风并按 100% 字符对齐产出概念图与 Mermaid 白板
```

## 触发示例

- 「帮我按 `tech-article-writing` 的 **机制剖析** 骨架写一篇《分布式缓存失效陷阱与工程账本》，先给我大纲和贯穿案例。」
- 「我想把刚拆完的某开源调度引擎源码写成一篇 **标杆逆向** 长文，请按 `tech-article-writing` 走五阶段流程，严格标明实测和推断边界。」
- 「用 `tech-article-writing` 检查我这份草稿 `draft.md` 的段落节奏、粗体摘要层和 AI 套话，并给出修订清单。」

## 目录结构

```text
tech-article-writing/
├── SKILL.md                                # Agent 主流程与按需路由索引（≤105 行）
├── README.md                               # 本人类使用说明
├── references/
│   ├── archetypes.md                       # 6 大文体蓝图详表（骨架/权重/转场/收尾）
│   ├── pedagogy-and-architecture.md        # 概念降维、架构六切刀、证据四分级、隐喻原则
│   └── voice-and-layout.md                 # 人称档位、粗体摘要、知识胶囊、版式与移交契约
├── templates/
│   └── article-blueprints.md               # 6 套可直接套用的写作大纲模板 + 完稿自查清单
├── examples/
│   └── exemplars-and-antipatterns.md       # 正面实战范例 vs AI 写作反例对照库
├── scripts/
│   └── article_audit.py                    # 纯 Python 标准库稿件体检 CLI
└── tests/
    └── test_article_audit.py               # 纯标准库 unittest 回归测试套件
```

> 注：本 Skill 为跨平台写作技能（兼顾 Antigravity / Codex / Claude Code），需要读写用户指定草稿并调用本地 Python 脚本，因此刻意未在 Frontmatter 硬绑定单一平台的 `allowed-tools` 工具名。

## 本地运行体检脚本与回归测试

```bash
# 查看递进式帮助与内置 6 大文体基准
python3 scripts/article_audit.py --help
python3 scripts/article_audit.py archetypes

# 审计指定 Markdown 草稿（支持标准 Markdown 与飞书导出 Markdown）
python3 scripts/article_audit.py audit path/to/draft.md --archetype mechanism-deep-dive

# 输出机器可读 JSON 报告（不传 --archetype 时仍自动运行通用配图与卫生检查）
python3 scripts/article_audit.py audit path/to/draft.md --json

# 运行纯标准库单元测试
python3 -m unittest discover -s tests -v
```

### `article_audit.py audit` 退出码约定
- **`0`**：`PASS` 或仅含 `WARN_P1`/`P2`（无 P0 阻断项）
- **`1`**：`FAIL_P0`（存在 ≥1 条 P0 必改项；完整文本或 JSON 报告仍会正常输出至 stdout）
- **`2`**：目标文件不存在或命令行参数错误
