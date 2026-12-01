# `article-visual-system` — 生产级多风格文章配图与视觉设计系统

> 一套面向深度技术长文与专栏的可复用视觉设计 Skill，将「单篇高度统一、跨篇按题切风」「AI 概念图 + 极简 Mermaid 白板双轨协同」「Style Reference 母图锚定 + 反道具复读 JSON Prompt」整套工业级配图方法论固化为确定性工作流。

---

## 内置 9 大风格速览

| 编号 | 风格 ID | 中文名称 | 默认画幅 | 最适配文体 |
| :-: | :--- | :--- | :---: | :--- |
| **01** | `01-warm-doodle-infographic` | 暖白涂鸦扁平信息图 | `4:3` / `3:2` | 产品范式拆解、性能评测、架构概念科普 |
| **02** | `02-paper-dark-terminal-pixel` | 暖纸左栏×暗黑终端·像素 IP 卡片 | `16:9` | 公众号/小红书爆款科普、零代码新手前传 |
| **03** | `03-crayon-vertical-sketchnote` | 极净白底炭笔蜡笔竖版笔记流 | `4:5` / `2:3` 竖幅 | 系统范式演进、连载架构长文、双栏镜像对比 |
| **04** | `04-warm-watercolor-flowchart` | 暖米纸彩铅/水彩手绘架构与流程图 | `3:2` / `21:9` / `1:2` | 系统蓝图总纲、竞品深度逆向、Workflow 演进 |
| **05** | `05-cleanline-isometric-metaphor` | 纯白清线等轴测生活隐喻图 | `16:9` | 底层结构逆向、抽象工程哲学降维隐喻 |
| **06** | `06-monochrome-mermaid-whiteboard` | 极简黑白/浅冰蓝 Mermaid 工程白板 | Mermaid 矢量 | 精确多方时序、并发 `par`、状态机、运维分层 RFC |
| **07** | `07-frosted-glass-3d-stack` | 3D 柔光磨砂玻璃分层架构母图 | `4:3` | 系列教程旗舰「镇馆总地图」（跨篇复用） |
| **08** | `08-vintage-editorial-plate` | 奶油纸复古技术书刊编辑插画风 | `16:9` | 行业思想综论、经典工程哲学二次解读 |
| **09** | `09-cinematic-and-hero-banners` | 纪实电影宽幅 / 赛博 IP 封面 / 3D 粘土系列横幅 | `16:9` / `21:9` / `3:1` | L1 运营封面、连载系列头图、组织人文随笔题图 |

---

## 核心工作流（5 步闭环）

1. **全篇视觉分镜**：先通读全文规划整篇配图清单（`storyboard.md` + `plan.json`），明确每张图属于「L1 运营封面 / L2 概念心智 / L3 精确白板与实证截图」。
2. **人工锁定 1 套主力风格**：从 9 套风格中只选 **1 套**作为正文概念主力风，并与 `06` Mermaid 白板敲定双轨分工。
3. **脚本确定性校验 + 先出母图**：用 `scripts/visual_plan.py` 校验单篇锁风、节点上限、协议轨分流、反道具复读与文字风险，编译出第 1 张 **Style Anchor 母图** Prompt，生图后肉眼验收通过才进入下一阶段。
4. **基于母图逐张生成**：将母图作为 Style Reference，携带自动注入的 `avoid_from_previous` 负向约束逐张生成（不批量齐发），精确协议图直接输出 Mermaid 源码。
5. **7 项肉眼质检与局部精修**：逐图排查汉字崩坏、英文拼写、母图道具泄漏、有向图漏箭、术语穿帮、商标变形与风格串味，局部瑕疵用多图精修定点修复。

---

## CLI 工具快速上手（`scripts/visual_plan.py`）

纯 Python 3 标准库实现，零第三方依赖，支持递进式 `--help`：

```bash
# 1. 查看 9 套内置风格速览（支持 --json）
python3 scripts/visual_plan.py list-styles

# 2. 校验整篇文章配图分镜计划（单篇锁风 / 节点数 / Mermaid 强制分流 / 反道具复读 / 文字上限）
python3 scripts/visual_plan.py validate templates/visual-plan-template.json

# 3. 编译为可直接交给生图工具的结构化 JSON Prompt 与 Mermaid 脚手架
python3 scripts/visual_plan.py compile templates/visual-plan-template.json --out-dir /tmp/visual-out

# 4. 运行纯标准库单元测试，验证全部校验规则与多风格编译透传
python3 -m unittest discover -s tests -v
```

---

## 与其他 Skill 的协作边界

- **`tech-article-writing`**：负责写文章正文、大纲与金句（并经 `haohao-shuohua` 清洗定稿、保护 `[配图占位]`/`[白板占位]` 标记）；正文与术语冻结后，交给 `article-visual-system` 解析占位符并统筹全篇视觉系统。
- **内置生图子代理（如 `image-generator`）或外部生图工具（GPT Images / Nano Banana / 即梦）**：负责像素级图像渲染；本 Skill 负责编排全篇风格 DNA、校验约束并输出结构化 JSON Prompt。
- **`lark-whiteboard`**：负责将本 Skill 编译输出的 `06` 轨道 Mermaid 源码写入或导出飞书白板。
- **关于权限声明**：本 Skill 作为跨平台（Antigravity / Claude Code / Codex）写作配图工作流，不硬锁特定平台的 `allowed-tools` 字段，以保证在各 Agent 宿主间无缝复用。

---

## 目录结构

```text
article-visual-system/
├── SKILL.md                                # AI 入口（严格控制在 95–110 行，渐进披露索引）
├── README.md                               # 面向人类读者的风格目录与快速上手指南
├── references/
│   ├── style-catalog.md                    # 9 套风格对比矩阵 + 6 大体裁映射 + 选型决策树
│   ├── auxiliary-and-qa.md                 # 蓝管图/截图轻量标注 + AIGC 6 铁律 + 7 项质检清单
│   └── styles/
│       ├── 01-warm-doodle-infographic.md
│       ├── 02-paper-dark-terminal-pixel.md
│       ├── 03-crayon-vertical-sketchnote.md
│       ├── 04-warm-watercolor-flowchart.md
│       ├── 05-cleanline-isometric-metaphor.md
│       ├── 06-monochrome-mermaid-whiteboard.md
│       ├── 07-frosted-glass-3d-stack.md
│       ├── 08-vintage-editorial-plate.md
│       └── 09-cinematic-and-hero-banners.md
├── templates/
│   ├── visual-plan-template.json           # 整篇配图分镜标准 JSON 模板（可直接用 CLI 校验/编译）
│   └── storyboard-template.md              # 人类审核用 Markdown 分镜简表模板
├── examples/
│   └── prompt-and-mermaid-gallery.md       # 跨 9 套风格的实测可跑 Prompt 与 Mermaid 源码样板
├── scripts/
│   └── visual_plan.py                      # 纯标准库校验与 Prompt/Mermaid 编译 CLI
└── tests/
    └── test_visual_plan.py                 # 纯标准库 unittest 回归测试套件
```
