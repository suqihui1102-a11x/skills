# 跨 9 大风格 Prompt 配方与 Mermaid 源码样板库（Gallery）

> 本样板库覆盖全部 9 套内置视觉风格的典型可执行 JSON Prompt 与 Mermaid 白板源码，供 Step 4 精细微调时直接参照。

---

## 01. 暖白涂鸦扁平信息图（JSON Style-Reference 示范）

### 示范 A：Pipeline 编排回路（传入首张能力地图作 Style Reference）
```json
{
  "use_case": "infographic-diagram",
  "asset_type": "中文技术博客横版配图，4:3",
  "reference_image": "只参考版式、配色与手绘质感，不复制原图内容",
  "title": "Pipeline 编排",
  "subtitle": "用脚本串起批量执行",
  "left_illustration": "工程师坐在终端前，转动连接青绿色齿轮的黄色手柄；不要使用放大镜人物",
  "workflow": ["Request", "dispatch_job", "worker_exec", "Result", "继续重试？", "Final Output"],
  "annotation": "中间产物留在本地执行沙箱",
  "style": "暖白背景，黑色粗体无衬线字，青绿、亮黄、珊瑚红、少量薰衣草紫，细黑描边，手绘圈注，大量留白",
  "language": "中文为主；Request、Pipeline、Result、Final Output 等术语保留英文，不做中英对照",
  "constraints": ["所有文字必须准确", "不增加额外标签", "无 Logo", "无水印", "无渐变", "非 3D"]
}
```

### 示范 B：多 Worker 协同（注意累积排除前图道具！）
```json
{
  "use_case": "infographic-diagram",
  "asset_type": "中文技术博客横版配图，4:3",
  "reference_image": "只参考版式、配色与手绘质感，不复制原图内容",
  "title": "多 Worker 协同",
  "subtitle": "拆分 · 执行 · 复用",
  "left_illustration": "协调者站立并握住三条彩色连线，连线通往三个 Worker 节点；不要复用终端、齿轮或放大镜人物",
  "workflow": ["主调度器", "抓取", "计算", "校验", "Fan-in", "统一交付"],
  "annotation": "从 Fan-in 返回分支的 assign_job 复用回路",
  "style": "暖白背景，黑色粗体无衬线字，青绿、亮黄、珊瑚红、少量薰衣草紫，细黑描边，手绘圈注，大量留白",
  "language": "中文为主；Worker、Fan-in、assign_job 保留英文，不做中英对照",
  "constraints": ["三条分支必须清楚", "所有文字必须准确", "不增加额外标签", "无 Logo", "无水印", "无渐变", "非 3D"]
}
```

---

## 02. 暖纸左栏 × 暗黑终端·像素 IP 卡片（双栏对剖示范）

```json
{
  "use_case": "terminal-split-card",
  "asset_type": "16:9 暖纸左栏×暗黑终端双栏对比信息卡",
  "reference_image": "以第1张终端卡为母图：100% 锁定左32%暖米纸栏(#FAF8F4)+右68%深黑macOS终端窗(#111214)、左上橙色✳徽章与四色节点语义，不复制原图内容",
  "series_badge": "✳ SYSTEMS 101",
  "title": "Open / Closed Loop",
  "subtitle": "预算花在哪里",
  "mascot_action": "左下角8-bit像素橘色方头小人微笑站立、单手高举一枚像素金色 $ 硬币；不要复用救生圈、海浪或扳手",
  "quote": "“多数场景先从有界闭环开始，跑顺后再放开探索边界。”",
  "terminal_command": "> /run",
  "terminal_split_comparison": {
    "left_column": {
      "heading": "Open Loop（无界探索）",
      "flow": ["宽泛目标", "扫描现状", "分支 A / B / C（橙色虚线发散）", "执行", "继续扩查剩余项"],
      "meter": "橙色满格资源进度条：资源消耗：难预估"
    },
    "right_column": {
      "heading": "Closed Loop（有界收敛）",
      "flow": ["有界目标", "锁定路径", "执行", "验收达标？（是→绿Ship / 否→橙回环）"],
      "meter": "绿色可控资源进度条：资源消耗：可预估"
    },
    "bottom_pill": "天平图标：差别不在谁更复杂，而在于预算花在哪里、何时收敛"
  },
  "style": "左暖米微纸底(#FAF8F4)+右深炭黑macOS终端窗(#111214带红黄绿三点)；常规步米白卡(#F6F4EF)、判断淡黄菱形(#FCEAC4)、成功青柠绿(#A7DA8B)、发散/回环/预警珊瑚橙(#EA6825)，简洁扁平线性图标",
  "language": "中文短语为主，英文仅保留 Open Loop / Closed Loop / Ship；全图严格控制字数与清晰度",
  "constraints": ["所有汉字100%精准零乱码", "禁止增加多余解释段落", "无水印", "非 3D"]
}
```

---

## 03. 极净白底炭笔蜡笔竖版笔记流（50/50 镜像双图示范）

### 左图：`Serial Pipeline`（Style Anchor 母图，4:5 `1122×1402`）
```json
{
  "use_case": "vertical-crayon-flowcard",
  "asset_type": "4:5 竖版炭笔蜡笔技术流程卡 (1122x1402)",
  "title": "Serial Pipeline",
  "layout_pattern": "single-column-loop",
  "nodes_top_to_bottom": [
    {"label": "Client request", "fill": "sky-blue-pencil-hatch (#CBE7FF)"},
    {"label": "Router plans", "fill": "mint-green-pencil-hatch (#CFF5C8)"},
    {"label": "RPC call", "fill": "lavender-pencil-hatch (#E6D6FF)"},
    {"label": "Raw response", "fill": "warm-apricot-pencil-hatch (#FFD9A8)"},
    {"label": "State buffer", "fill": "sky-blue-pencil-hatch (#CBE7FF)"},
    {"label": "Final reply", "fill": "mint-green-pencil-hatch (#CFF5C8)"}
  ],
  "arrows": {
    "vertical": "短深炭黑单向向下蜡笔箭头",
    "loop": "左侧一条饱满饱和宝蓝色(#1565D8)大回环弧线，从 State buffer 左侧回到 Router plans 左侧"
  },
  "style": "极净纯白底(#FEFEFE)，顶部居中深炭藏青(#151E34)手写粗标题配一条天蓝色(#5BA4F5)宽蜡笔下划线；所有节点为统一粗细深炭藏青(#1E293B)手绘蜡笔圆角胶囊，内部45度斜向彩铅排线；无人物、无冗余装饰、高留白",
  "language": "纯英文极简短词（每框1-2词），零中文",
  "constraints": ["严格 4:5 竖幅", "单向箭头清晰无误画双向", "拼写100%准确", "无水印", "无阴影"]
}
```

### 右图：`Batch Pipeline`（传入左图作镜像 Style Reference，完全对齐上下高度与左边回环！）
```json
{
  "use_case": "vertical-crayon-flowcard",
  "asset_type": "4:5 竖版炭笔蜡笔技术流程卡 (1122x1402)",
  "reference_image": "100% 镜像锁定母图 Serial Pipeline 的 4:5 画幅、标题高度、纯白底色、粗深炭藏青胶囊框、45度四色彩铅排线、顶置天蓝下划线与左侧宝蓝大回环弧线位置，以便 50/50 并排对比",
  "title": "Batch Pipeline",
  "layout_pattern": "parallel-fanout-fanin",
  "nodes_top_to_bottom": [
    {"label": "Client request", "fill": "sky-blue (#CBE7FF)"},
    {"label": "Planner compiles", "fill": "mint-green (#CFF5C8)"},
    {"label": "Isolated Sandbox", "fill": "lavender (#E6D6FF)"},
    {"parallel_row": [
      {"label": "Worker A", "fill": "warm-apricot (#FFD9A8)"},
      {"label": "Worker B", "fill": "warm-apricot (#FFD9A8)"},
      {"label": "Worker C", "fill": "warm-apricot (#FFD9A8)"}
    ]},
    {"label": "Local reducer", "fill": "mint-green (#CFF5C8)"},
    {"label": "Verifier checks", "fill": "lavender (#E6D6FF)"},
    {"label": "Final reply", "fill": "sky-blue (#CBE7FF)"}
  ],
  "arrows": {
    "parallel_branches": "Isolated Sandbox 向 Worker A/B/C 扇出并汇聚到 Local reducer：左路宝蓝、中路森林绿、右路暖橙三色曲线箭头",
    "loop": "左侧饱和宝蓝色(#1565D8)大回环弧线，从 Verifier checks 左侧回指 Planner compiles 左侧"
  },
  "style": "与 Serial Pipeline 母图完全一致的纯白底炭笔蜡笔4色彩铅竖卡风格",
  "language": "纯英文极简短词（每框1-3词），零中文",
  "constraints": ["严格 4:5 竖幅并与左图顶底对齐", "拼写100%准确", "所有箭头单向明确", "无水印"]
}
```

---

## 04. 暖米纸彩铅/水彩手绘全景总架构图（带证据分级徽章示范）

```json
{
  "use_case": "warm-paper-system-architecture",
  "asset_type": "3:2 暖纸手绘蜡笔全景逆向架构母图 (1536x1024)",
  "title": "How CloudRunner Keeps Working",
  "zones": [
    {"name": "Clients & Channels", "position": "far-left", "border_color": "sky-blue", "items": ["CLI / Web / Webhook"]},
    {"name": "Event Gateway", "position": "left", "border_color": "coral-orange", "badge": "Logical layer", "items": ["Inbox", "Outbox"]},
    {"name": "Control Plane", "position": "top-left", "border_color": "lavender", "badge": "Logical layer", "items": ["Routing / Scheduling / Quotas"]},
    {"name": "Inference & Rule API", "position": "top-right", "border_color": "royal-blue", "badge": "Outside VM"},
    {"name": "Secret Vault", "position": "far-top-right", "border_color": "teal", "badge": "Outside VM"},
    {"name": "Dedicated Worker VM", "position": "center-container", "bg": "#FEFCE8", "border_color": "warm-yellow", "children": [
      {"name": "Background Cron", "placement": "straddling-top-left-border", "border_color": "green", "badge": "Cross-boundary"},
      {"name": "Execution Runtime", "border_color": "gold-orange", "badge": "Driver in VM — inferred"},
      {"name": "Local Sandbox & CLI", "border_color": "orange"},
      {"name": "Connectors & Proxy", "border_color": "rose-pink"},
      {"name": "Workspace & State", "border_color": "fresh-green", "items": ["WAL / Checkpoints / Files"]}
    ]},
    {"name": "External Services", "position": "far-right", "border_color": "neutral-gray", "items": ["Third-party APIs"]}
  ],
  "bottom_legend_bar": "Solid blue arrow: calls | Dashed blue arrow: events | Dotted dark-blue arrow: data | Logical layers are not verified deployment units.",
  "style": "近纯白轻暖纸底(#FFFEFC)，彩铅蜡笔手绘圆角模块框与淡粉彩填色，浅粉彩圆角语义徽章(Logical layer / Outside VM / Cross-boundary / inferred)，手绘简洁功能图标，顶部深藏青手写大标题配暖黄笔刷底纹，底部贯穿全宽圆角灰色图例条",
  "language": "全英文圆润手写技术体，零拼写错误",
  "constraints": ["Background Cron 必须骑在 Dedicated Worker VM 左上边界线上表达跨边界", "三种线型(实/虚/点)必须与底部图例严格一致", "无水印", "非 3D"]
}
```

---

## 05. 纯白清线等轴测生活隐喻图（按需懒加载餐厅示范）

```json
{
  "use_case": "isometric-metaphor-infographic",
  "asset_type": "纯白底清线等轴测生活隐喻图，16:9",
  "metaphor_scene": "等轴测剖面现代小餐厅：左前方木桌坐着思考的男顾客手持淡蓝色折页薄菜单，身旁服务员正按下柜台上的铜质点单铃；右半部隔着透明玻璃墙是整洁后厨，厨师在台面翻开厚厚的菜谱精装书，后厨墙面装满双层木质食材货架",
  "mapped_callouts": [
    {"object": "顾客手中薄菜单", "label": "薄菜单：轻量路由索引 metadata"},
    {"object": "服务员按点单铃", "label": "点单铃 / 服务员：按需拉取调用"},
    {"object": "厨师翻开的厚书", "label": "后厨的菜谱书：完整规则正文 payload"},
    {"object": "后厨双层食材货架", "label": "厨房食材架：持久化全量数据仓库"}
  ],
  "style": "100%纯白无边框背景(#FFFFFF)，四周保留15-20%纯白留白；欧美科普漫画清线风(Ligne Claire)，统一1.5px黑色均匀轮廓线，哑光暖木色(#D9A773)与浅冷灰墙体(#E5E8EC)莫兰迪平涂，四处简洁弯曲黑色实线箭头连接外围无衬线中文+英文术语标注",
  "language": "外围清晰大号无衬线中英混排短语；书页、菜单和瓶罐表面用抽象极简短线替代微字",
  "constraints": ["严格只有4处标注，不可重复生成", "无阴影光晕", "无水印", "非 3D 渲染"]
}
```

---

## 06. 极简黑白/浅冰蓝 Mermaid 工程白板源码样板（可直接渲染）

### 样板 A：两阶段带折角便签时序图（按需懒加载时序）
```mermaid
%%{init: {"theme":"base","themeVariables":{"background":"#FFFFFF","primaryColor":"#F2F5FC","primaryTextColor":"#1F2329","primaryBorderColor":"#1F2329","lineColor":"#1F2329","noteBkgColor":"#FFF6D6","noteBorderColor":"#1F2329","actorBkg":"#F2F5FC","actorBorderColor":"#1F2329"}}}%%
sequenceDiagram
    participant FS as 配置存储
    participant R as Runtime Host
    participant E as Core Engine
    participant C as Client

    Note over FS,R: 启动阶段
    R->>FS: 扫描扩展目录
    FS-->>R: 返回模块清单路径
    R->>FS: 只读轻量摘要头
    FS-->>R: name + trigger
    R->>R: 构建内存路由表
    R->>E: 注入目录索引

    Note over FS,C: 运行阶段
    C->>E: 发起业务请求
    E->>E: 匹配路由索引
    E->>E: 判断是否按需加载
    E->>R: fetch_spec(module_id)
    R->>FS: 读取完整规则正文
    FS-->>R: spec body
    R-->>E: payload
    E->>E: 按完整规则执行任务
```

### 样板 B：带反模式告警色的流程图
```mermaid
%%{init: {"theme":"base","themeVariables":{"background":"#FFFFFF","primaryColor":"#EEF1F5","primaryTextColor":"#1F2329","primaryBorderColor":"#1F2329","lineColor":"#1F2329"}}}%%
flowchart TD
    A[收到请求] --> B[命中扩展模块]
    B --> C[读取本地规格]
    C --> D[同步检查远端版本]
    D --> E{有新版?}
    E -->|无| G[进入正常执行]
    E -->|有| F[阻塞等待人工确认更新]
    F --> G

    style D fill:#FFF2CC,stroke:#D6B656,color:#1F2329
    style E fill:#FFF2CC,stroke:#1F2329,color:#1F2329
    style F fill:#F8CECC,stroke:#B85450,color:#1F2329
```

### 样板 C：无销毁终态的池化状态机
```mermaid
%%{init: {"theme":"base","themeVariables":{"background":"#FFFFFF","primaryColor":"#F2F5FC","primaryTextColor":"#1F2329","primaryBorderColor":"#1F2329","lineColor":"#1F2329"}}}%%
stateDiagram-v2
    [*] --> 运行中: spawn_worker
    运行中 --> 运行中: send_signal
    运行中 --> 空闲: 完成当前批次 / drain_worker
    空闲 --> 空闲: send_signal（不唤醒）
    空闲 --> 运行中: assign_job
```

---

## 07. 3D 柔光磨砂玻璃分层母图（系列全景总图配方）

```json
{
  "use_case": "frosted-glass-architecture-stack",
  "asset_type": "4:3 柔光磨砂玻璃分层全景母图",
  "title": "System Architecture: Overview",
  "layers_top_to_bottom": [
    {"name": "Extension Layer", "tint": "pastel-lavender (#DDD5F3)", "modules": ["Hooks", "Policies", "Plugins"]},
    {"name": "Session Layer", "tint": "pastel-mint (#D4ECE2)", "modules": ["Session Manager", "Session Store"]},
    {"name": "Orchestrator Layer", "tint": "pastel-cyan (#CBEAF0)", "modules": ["Scheduler", "Worker Pool", "Workflow"]},
    {"split_row": [
      {"name": "Execution Layer", "tint": "pastel-sky-blue (#C5DDF5)", "modules": ["Local CLI", "Remote RPC"]},
      {"name": "State Layer", "tint": "pastel-apricot (#F2D8C4)", "modules": ["Routing", "Compaction", "Cold Storage", "Hot Cache"]}
    ]},
    {"name": "Core Runtime", "tint": "highlighted-caramel-amber (#E8A776)", "is_hero": true},
    {"name": "Observability & Evals Layer", "tint": "cool-silver-gray (#D9DCE2)", "modules": ["Tracing", "Metrics", "Benchmarks"]}
  ],
  "style": "柔和水平渐变底(左浅暖蜜桃粉#FCEAE0至右淡雾冰蓝#E2ECF7)；Apple VisionOS 磨砂透明亚克力水晶板立体堆叠，边缘精致高光斜切面与柔和弥散阴影，无黑色描边、无连线箭头、无图标，仅 Core Runtime 一层用焦糖琥珀橙实感高亮",
  "language": "全英文几何无衬线体，拼写100%精准",
  "constraints": ["零箭头连线", "零图标", "无任何角落水印或四角星"]
}
```

---

## 08. 奶油纸复古技术书刊编辑插画（主板物理隐喻配方）

```json
{
  "use_case": "vintage-editorial-plate",
  "asset_type": "16:9 奶油纸复古技术书刊编辑插画",
  "physical_metaphor": "对称放射式计算机主板：中央一枚莫兰迪灰青色带散热鳍片的 CORE (evaluates -> routes) 芯片，四周通过陶土橘色 PCB 铜线连接五大硬件模块（上：内存条；左：继电器/示波器/风扇；左下：LED 指示灯；右：网口/总线/接口；右下：固态硬盘），外罩双层虚线框（内芥末金 RUNTIME、外深海军蓝 SYSTEM）",
  "callouts": [
    {"heading_upper": "STATE & CACHE", "subtext": "indexes, buffers, hot snapshots"},
    {"heading_upper": "CONTROL", "subtext": "quotas, retries, backpressure"},
    {"heading_upper": "OBSERVE & VERIFY", "subtext": "traces, metrics, assertions"},
    {"heading_upper": "ACTION", "subtext": "workers, rpc, connectors"},
    {"heading_upper": "PERSIST", "subtext": "wal, storage, checkpoints"}
  ],
  "bottom_serif_italic_thesis": "The kernel is one chip on the board. The surrounding runtime is everything that makes it reliable.",
  "style": "O'Reilly 与《纽约客》复古技术书刊编辑插画风；哑光奶油纸底(#FAF6EE)，均匀2px深海军蓝钢笔墨线(#172A45)，克制四色莫兰迪平涂(灰青#6C9496、陶土橘#D47D56、芥末金#C59D5F)，水平无衬线大写标签配圆点末端引线，底部居中一行斜体衬线总结句",
  "constraints": ["严控 4 色以内", "零 3D 光泽与渐变", "禁止弧形文字", "拼写100%精准", "无水印"]
}
```

---

## 09. 纪实电影宽幅 / 赛博 IP 主题横幅 / 3D 毛绒系列头图（L1 封面层配方）

### 配方 A：纪实电影职场叙事题图
```json
{
  "use_case": "cinematic-editorial-photo",
  "asset_type": "16:9 电影纪实摄影叙事题图（大圆角外框）",
  "era_and_color_grade": "现代研发团队玻璃会议室微冷中性胶片调，原木长桌与玻璃冷灰反光",
  "subject_and_action": "右侧抱臂端坐、桌摆深色保温杯与摊开纸质笔记本的中年技术负责人（穿深色外套、戴眼镜、专注倾听）；左侧三位年轻工程师站立围绕架构白板手势讨论",
  "story_props": ["背后暗黑显示器清晰呈现简洁青蓝色甘特进度条与阶段标签（调研→原型→压测→灰度）"],
  "avoid_from_previous": ["避免与上一张相同的正对看屏幕机位，改为斜侧面会议桌讨论视角"],
  "style": "35mm 纪实抓拍摄影，自然办公环境光，轻胶片颗粒，真实浅景深，人物情绪克制真实绝不假笑摆拍",
  "constraints": ["画面外零叠字", "大屏中文零错字", "禁止发光全息蓝色大脑等廉价科幻元素", "无水印"]
}
```

### 配方 B：3:1 系列 3D 毛绒公仔导航横幅
```json
{
  "use_case": "plush-series-banner",
  "asset_type": "3:1 超宽系列连载导航横幅 (2172x724)",
  "title": "Distributed Systems",
  "subtitle": "现代工程架构连载专栏",
  "plush_lineup": ["戴护目镜小红狐", "蓝机身发光眼小机器人", "抱齿轮棕小熊", "居中大号奶油毛绒公仔(C位主角)", "简约云朵球", "三连节点球"],
  "top_right_checklist": ["高可用容错 (Fault Tolerance)", "状态持久化 (Durable State)", "隔离沙箱 (Isolation)", "可观测闭环 (Observability)"],
  "style": "浅梦幻薰衣草紫白渐变云雾底(#F8F6FF到#E8E3FF)配淡紫磨砂圆角舞台；角色为细腻羊毛毡毛绒玩偶与柔和哑光粘土3D质感，脚下倾斜奶油椭圆名牌；上层混搭2D手绘彩色马克笔涂鸦（深藏青手写主标配珊瑚红/明黄下划线与放射高光线、右上虚线云朵红勾清单、底部半透明磨砂胶囊4大支柱条）",
  "constraints": ["严格 3:1 超宽横幅", "文字精准零乱码", "无杂乱深色背景", "无平台水印"]
}
```
