---
name: article-visual-system
description: >-
  当用户需要为技术长文、深度教程、产品拆解、飞书文档或公众号专栏规划全篇配图分镜、统一整篇文章配图画风、
  生成带 Style Reference 的结构化生图 Prompt 或划分「AI 概念图 + Mermaid 工程白板」双轨方案时触发。
  本 Skill 内置 9 套经过实战打磨的视觉风格体系与确定性 Python 校验/编译 CLI，
  通过「单篇锁风 + 母图锚定 + 反道具复读 + 7 项肉眼质检」保障单篇配图风格高度一致、零乱码零漏箭。
  不适用于：撰写文章正文（交由 `tech-article-writing`）；直接调用图像生成模型渲染像素（将本 Skill 编译出的
  JSON Prompt 交由内置生图子代理或外部生图工具如 GPT Images / Nano Banana / 即梦执行）；直接操作飞书白板 API
  写节点（Mermaid 源码交由 `lark-whiteboard` 或飞书原生白板落盘）；单张无上下文纯艺术画作、视频剪辑或前端页面开发。
---

# Article Visual System（文章配图与视觉设计系统）

> 核心心法：**单篇锁风，跨篇切风；三层隔离，双轨协同；先立母图，逐张精修。**

## 一、核心理念：三层隔离 × 双轨分工

1. **视觉三层严格隔离**：
   - **L1 运营 / 封面层**（头图、系列横幅、社群尾图）：仅限文首、前言末或文末，绝不侵入正文逻辑区。
   - **L2 正文概念心智层**（AI 概念/架构/隐喻图）：全篇**锁定唯一 1 套主力风格**（从 `01–08` 中择一；仅人文/组织随笔允许用 `09` 子类 9A 纪实摄影作章节题图）。
   - **L3 精确协议与实证层**（Mermaid 白板 + 真实截图）：3+ 角色时序、并发 `par`、精确状态机强制走 `06` Mermaid 白板；一手证据保持原生截图（最多加 1 处天蓝细框，严禁 AI 伪造高仿真聊天 UI）。
2. **渐进披露铁律（Just-in-Time Loading）**：选型阶段只读 `references/style-catalog.md`；用户敲定 1 套主力风格后，**只加载对应那 1 张** `references/styles/0X-*.md` 档案卡，绝不同时加载多套风格卡污染上下文。

## 二、5 步标准化出图工作流

### Step 1：通读定稿与占位符，产出全篇视觉分镜规划
- 通读已定稿/术语冻结的文章（若来自上游 `tech-article-writing`，**直接扫描并消费其中的 `[配图占位: 类型 | 承载论点 | 建议轨道]` 与 `[白板占位]` 标记**），按 `templates/storyboard-template.md` 产出分镜简表，并同步起草 `plan.json`（骨架见 `templates/visual-plan-template.json`）。
- 为每张图明确 `layer`（`hero_banner` / `body_concept` / `protocol_whiteboard` / `empirical_proof`）、`track`、`diagram_type`、节点清单与术语白名单（**与正文最终稿 100% 字符对齐**）。

### Step 2：HITL 选定唯一主力风格与双轨比例
- 读取 `references/style-catalog.md`（含 6 大体裁 `archetype-id` 推荐映射，或运行 `python3 scripts/visual_plan.py list-styles`），给出 1 套主推风格 + 1 套备选风格及双轨比例。
- **必须暂停并使用交互提问工具（如 `ask_question` / `AskUserQuestion`）让用户拍板**：① 锁定 1 套正文主力风格；② 确认 AI 概念图 vs Mermaid 白板分工；③ 确认是否配 L1 运营封面。
- 确认后，**只读取选中风格的 1 张档案卡**；若含白板或实证截图，按需加载 `references/styles/06-monochrome-mermaid-whiteboard.md` 与 `references/auxiliary-and-qa.md`。

### Step 3：确定性校验并先出第 1 张 Style Anchor 母图
- 补全 `plan.json`（第 1 张 L2 正文 AI 图标记 `"is_style_anchor": true`，严禁标在 `hero_banner` 上；每张续图填写非空 `"avoid_from_previous"`），执行校验与编译：
  ```bash
  python3 scripts/visual_plan.py validate <plan.json>
  python3 scripts/visual_plan.py compile <plan.json> --out-dir ./visual-prompts
  ```
- 校验退出码约定：`0` = 通过，`1` = 命中硬性视觉违禁阻断，`2` = 文件缺失或 JSON 非法；未通过前禁止进入生图。
- 将第 1 张 **Style Anchor 母图**编译出的 `.prompt.json` 交给内置生图子代理（如 `image-generator`）或外部生图工具（GPT Images / Nano Banana / 即梦）生成，**立即用图像查看工具（如 `read_file` / `Read` / `view_image`）肉眼验收**并请用户确认。母图未过关前，**严禁生成第 2..N 张**。

### Step 4：基于母图逐张生成其余配图与 Mermaid 源码
- 将通过验收的母图作为 `reference_image` 输入，**逐张生成**其余 AI 概念图（严禁并发批量齐发，避免角色与道具漂移）；每张续图强制携带 `avoid_from_previous` 与 `只参考版式、配色与质感，不复制原图内容，不增加额外标签` 约束。
- 所有 `06-monochrome-mermaid-whiteboard` 轨道图，直接将编译出的 `.mmd` 源码交由 `lark-whiteboard` 或飞书原生白板渲染，严禁让 AI 硬画多泳道时序或状态机。

### Step 5：全篇逐图肉眼质检与手术式局部修复
- 用图像查看工具（如 `read_file` / `Read` / `view_image`）逐张审视真实图片，对照 `references/auxiliary-and-qa.md` **7 项必检清单**核验：汉字字形、英文拼写与重复词、母图道具/标签泄漏、有向图入度出度漏箭、图文术语一致性、商标/水印洁净度、全篇画风统一性。
- 局部单字错误、饱和度过浓或道具穿帮优先走**多图参考局部精修**，避免推倒重抽破坏一致性；所有图注与 alt 必须人工校对。

## 三、双轨与协作边界

| 视觉诉求 | 强制路由轨道 | 说明 |
| :--- | :--- | :--- |
| 宏观分层、范式对比、空间隐喻、情绪钩子 | **L2 主力 AI 风格**（`01–08` 择一） | 单图 ≤8–9 节点，先出母图再逐张派生 |
| 3+ 角色时序、`par` 并发、精确状态机、路径剥离 | **L3 `06` Mermaid 白板** | 零错字零漏箭，参与者命名与主图 100% 对齐 |
| 终端运行日志、真实产品 UI、历史存档 | **L3 原生真实截图** | 保持直角/轻投影，最多 1 处 `#00A2FF` 细框 |
| 品牌封面、连载系列导航横幅、社群尾图 | **L1 `09` 封面层** | 按 `variant` 隔离 9A/9B/9C，绝不闯入正文逻辑 |

- **上游与下游分工**：先由 `tech-article-writing` 定稿并经 `haohao-shuohua` 清洗定型（保留 `[配图占位]`/`[白板占位]`），正文术语冻结后交本 Skill；编译产出 `.prompt.json` 交给内置生图子代理或外部生图工具（GPT Images / Nano Banana / 即梦），`.mmd` 交给 `lark-whiteboard`。

## 四、硬性风格纪律（违反即拦截或返工）

1. **单篇锁风**：同一篇文章 `body_concept` 轨道只允许出现 **1 套**主力 AI 风格，严禁混搭两套概念画风。
2. **协议轨强制分流**：含 3+ 角色时序、并发 `par` 块、精确状态机或路径/协议字面量交互的图，强制走 `06` Mermaid 白板。
3. **文字与节点天花板**：严守各风格字数红线（4:5 炭笔竖卡优先纯英文 1–4 词/框；暗黑终端卡总汉字 ≤35 字）；常规图节点 ≤8–9 个。
4. **跨图反道具复读**：带人物或具象道具的续图，必须显式排除前序已用道具（阻断 Style-Ref 道具泄漏）。
5. **术语零漂移**：图内节点、变量、路径、案例城市/数值必须与正文 100% 字符一致。

## 五、按需资源路由表（Progressive Disclosure）

### 工作流参考、模板与确定性脚本
| 阶段 / 需求 | 目标路径 / 命令 | 作用 |
| :--- | :--- | :--- |
| Step 1 分镜与计划模板 | `templates/storyboard-template.md`<br>`templates/visual-plan-template.json` | 人类审阅分镜表与校验/编译用 JSON 骨架 |
| Step 2 风格选型总表 | `references/style-catalog.md` | 9 套风格对比矩阵 + 6 大体裁映射 + 选型树 |
| Step 3–4 校验与编译 CLI | `python3 scripts/visual_plan.py --help` | `list-styles` / `validate` / `compile` 纯标准库 CLI |
| Step 4 配方与源码参考 | `examples/prompt-and-mermaid-gallery.md` | 跨 9 套风格的实测可跑 Prompt 与 Mermaid 样板 |
| Step 4–5 截图规范与质检 | `references/auxiliary-and-qa.md` | 蓝管图/截图轻量标注 + AIGC 六铁律 + 7 项质检清单 |
| 脚本变更后回归验证 | `python3 -m unittest discover -s tests -v` (`tests/test_visual_plan.py`) | 纯标准库回归测试，覆盖全风格透传与违规拦截 |

### 9 套独立风格档案卡（选定 1 套后只读对应 1 张）
| 风格 ID | 档案卡路径 | 一句话定位 |
| :--- | :--- | :--- |
| `01` | `references/styles/01-warm-doodle-infographic.md` | 暖白涂鸦扁平信息图（4:3，JSON Style-Ref 标杆） |
| `02` | `references/styles/02-paper-dark-terminal-pixel.md` | 暖纸左栏×暗黑终端·像素 IP 卡片（16:9 爆款科普） |
| `03` | `references/styles/03-crayon-vertical-sketchnote.md` | 极净白底炭笔蜡笔竖版笔记流（4:5 工业巅峰 + 双栏镜像） |
| `04` | `references/styles/04-warm-watercolor-flowchart.md` | 暖米纸彩铅/水彩手绘架构与流程图（含逆向证据徽章） |
| `05` | `references/styles/05-cleanline-isometric-metaphor.md` | 纯白清线等轴测生活隐喻图（16:9 物理空间降维） |
| `06` | `references/styles/06-monochrome-mermaid-whiteboard.md` | 极简黑白/浅冰蓝 Mermaid 工程白板（时序/并发/状态机） |
| `07` | `references/styles/07-frosted-glass-3d-stack.md` | 3D 柔光磨砂玻璃分层架构母图（系列旗舰总地图） |
| `08` | `references/styles/08-vintage-editorial-plate.md` | 奶油纸复古技术书刊编辑插画风（思想综论物理隐喻） |
| `09` | `references/styles/09-cinematic-and-hero-banners.md` | 纪实电影宽幅 / 赛博 IP 封面 / 3D 粘土系列横幅（L1 隔离） |
