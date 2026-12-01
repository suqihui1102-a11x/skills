#!/usr/bin/env python3
"""article-visual-system 确定性配图分镜校验与 Prompt/Mermaid 编译 CLI。

纯 Python 标准库实现，零第三方依赖，支持递进式 --help：
  - list-styles : 输出 9 大内置风格速览（支持 --json）
  - validate    : 校验整篇文章配图计划 JSON 的全部硬性视觉纪律
  - compile     : 按 style_id / variant 注入视觉 DNA、色板、语言规范、全风格专属内容字段
                  与反道具复读约束，编译为可直接交付生图工具的结构化 JSON Prompt 或 Mermaid 源码
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


# ---------------------------------------------------------------------------
# Style 09 三子类严格隔离注册表（9A 纪实电影 / 9B 赛博 IP / 9C 3D 毛绒系列横幅）
# ---------------------------------------------------------------------------

STYLE_09_VARIANTS: Dict[str, Dict[str, Any]] = {
    "cinematic_editorial": {
        "label": "子类 9A：大圆角纪实电影叙事宽幅摄影",
        "use_case": "cinematic-editorial-photo",
        "asset_type_template": "{aspect_ratio} 纪实电影摄影叙事题图（大圆角外框）",
        "aspect_ratios": ["16:9", "21:9"],
        "default_aspect": "16:9",
        "palette": {
            "cinema_warm_gold": "#E8CFA6",
            "vintage_brown": "#3A2E26",
            "modern_office_wood": "#B9A289",
            "dark_iron": "#141619",
            "morning_light": "#FFF3D9",
        },
        "style_prompt": (
            "35mm 电影纪实抓拍摄影，自然光与环境光混合，轻胶片颗粒，真实浅景深，"
            "16:9/21:9 大圆角外框，按时代与章节情绪调度影调（如 2000s 暖金 #E8CFA6 / 大厂玻璃会议室微冷灰 / 晨光暖金），"
            "人物动作与情绪克制真实，绝无商业库存照假笑摆拍感"
        ),
        "language_rule": "画面外零叠字；画面内屏幕或书封若含文字必须与正文 100% 准确一致",
        "default_constraints": [
            "画面外严禁叠加宣传大字",
            "禁止廉价发光蓝色大脑、悬浮全息代码或商务假笑握手库存照",
            "无不可控变形品牌商标文字（无官方真图时改用视觉特征词绕开）",
            "无平台水印",
        ],
        "reference_policy": "延续同篇纪实胶片影调与固定职场角色符号，更换机位、景别与故事道具",
        "enforce_zh_limit": False,
    },
    "cyber_ip_theme": {
        "label": "子类 9B：自定义品牌 IP 赛博主题/封面横幅",
        "use_case": "cyber-ip-hero-banner",
        "asset_type_template": "{aspect_ratio} 品牌 IP 赛博主题封面横幅（大圆角外框）",
        "aspect_ratios": ["21:9", "9:16", "16:9"],
        "default_aspect": "21:9",
        "palette": {
            "cyber_dark": "#070D19",
            "cyber_accent_crimson": "#E81C24",
            "cyber_purple_suit": "#3B2D7A",
            "cyber_cyan": "#00D9FF",
            "neon_magenta": "#FF006E",
            "highlight_yellow": "#FFD600",
        },
        "style_prompt": (
            "高精细日漫赛博朋克厚涂主题插画，超宽 21:9 大圆角横幅（或 9:16 侧栏竖幅），"
            "极深暗夜蓝黑基底(#070D19)配电光青(#00D9FF)与霓虹洋红(#FF006E)光效，"
            "自定义专栏品牌极客主角穿靛紫机能工装，动作与背景合法真实代码屏/架构投影紧扣本文主题"
        ),
        "language_rule": "画面外零广告叠字；背景屏代码与袖章/便签英文标签必须合法、真实且拼写 100% 准确",
        "default_constraints": [
            "严格隔离在 L1 运营/封面层，绝不侵入正文逻辑推演区",
            "画面外不叠加廉价大广告字",
            "背景屏幕代码与袖章英文拼写 100% 精准（严防伪字）",
            "无平台水印",
        ],
        "reference_policy": "锁定专栏自定义品牌 IP 主角外貌与机能制服特征，按新文章主题彻底更换工坊/场景动作与道具",
        "enforce_zh_limit": False,
    },
    "plush_series_banner": {
        "label": "子类 9C：3D 毛绒/粘土公仔 × 2D 马克笔贴纸系列横幅",
        "use_case": "plush-series-banner",
        "asset_type_template": "{aspect_ratio} 超宽系列连载 3D 毛绒公仔导航横幅",
        "aspect_ratios": ["3:1"],
        "default_aspect": "3:1",
        "palette": {
            "lavender_bg_top": "#F8F6FF",
            "lavender_bg_bottom": "#E8E3FF",
            "frosted_stage": "#EAE8FF",
            "coral_red": "#F05A3C",
            "cream_hero_plush": "#FBEBD8",
            "navy_ink": "#13224A",
        },
        "style_prompt": (
            "3:1 超宽系列连载导航横幅；浅梦幻薰衣草紫白渐变云雾底(#F8F6FF→#E8E3FF)配淡紫磨砂圆角舞台(#EAE8FF)；"
            "一字排开 4-6 个细腻 3D 羊毛毡毛绒玩偶与哑光粘土拟人公仔（当前主角居 C 位），脚下倾斜奶油椭圆名牌；"
            "上层混搭 2D 手绘彩色马克笔涂鸦（深藏青手写主副标题配珊瑚红/明黄下划线与放射高光线、"
            "右上虚线云朵红勾清单、底部半透明磨砂胶囊 4 大支柱条）"
        ),
        "language_rule": "中英简短手写标签（系列名、副标、公仔名牌与 4 项支柱清单），文字 100% 准确无乱码",
        "default_constraints": [
            "严格 3:1 超宽横幅且供全系列跨篇复用",
            "严格隔离在 L1 系列顶部导航层",
            "无杂乱深色背景",
            "无平台水印",
        ],
        "reference_policy": "单套连载系列仅精制 1 张共享横幅跨篇复用，不重复重画",
        "enforce_zh_limit": True,
    },
}


# ---------------------------------------------------------------------------
# 9 大内置风格注册表（严格对齐 references/styles/01..09*.md 视觉规范）
# ---------------------------------------------------------------------------

STYLES: Dict[str, Dict[str, Any]] = {
    "01-warm-doodle-infographic": {
        "short_id": "01",
        "name": "暖白涂鸦扁平信息图",
        "card": "references/styles/01-warm-doodle-infographic.md",
        "aspect_ratios": ["4:3", "3:2"],
        "default_aspect": "4:3",
        "max_nodes": 8,
        "max_zh_chars_warn": 50,
        "max_zh_chars_err": 75,
        "max_edge_label_chars": 10,
        "has_props_by_default": True,
        "recommended_for": "产品范式解剖、新模型评测、架构概念科普（配 06 白板双轨）",
        "text_ceiling_desc": "≤8 节点；中文为主+术语保留英文不做对照；边标 ≤8 字；旁注 ≤1 处",
        "use_case": "infographic-diagram",
        "asset_type_template": "中文技术博客横版配图，{aspect_ratio}",
        "primary_scene_field": "left_illustration",
        "palette": {
            "background": "#FAF9F5",
            "ink": "#111111",
            "entry_exit_yellow": "#FFE02E",
            "step_teal": "#4CC9B8",
            "decision_hero_coral": "#FF5E6C",
            "annotation_lavender": "#B79CED",
        },
        "style_prompt": (
            "暖白背景(#FAF9F5)，左35%超大粗黑标题与简笔人物、右65%清晰流程图，"
            "2px均匀细黑描边，纯平涂亮黄(#FFE02E)、青绿(#4CC9B8)、珊瑚红(#FF5E6C，判断六边形/核心高亮)、"
            "少量淡薰衣草紫(#B79CED)手绘圈注与星芒，大量留白"
        ),
        "default_constraints": [
            "所有文字必须准确",
            "不增加额外标签",
            "无 Logo",
            "无水印",
            "无渐变",
            "非 3D",
            "无阴影",
        ],
        "reference_policy": "只参考版式、配色与手绘质感，不复制原图内容",
    },
    "02-paper-dark-terminal-pixel": {
        "short_id": "02",
        "name": "暖纸左栏×暗黑终端·像素 IP 卡片",
        "card": "references/styles/02-paper-dark-terminal-pixel.md",
        "aspect_ratios": ["16:9"],
        "default_aspect": "16:9",
        "max_nodes": 8,
        "max_zh_chars_warn": 35,
        "max_zh_chars_err": 55,
        "max_edge_label_chars": 8,
        "has_props_by_default": True,
        "recommended_for": "公众号/小红书爆款科普、零代码新手前传、方法论全景卡片",
        "text_ceiling_desc": "≤8 节点；单卡总汉字严格 ≤35 字（超 40 字高危崩坏）",
        "use_case": "terminal-split-card",
        "asset_type_template": "{aspect_ratio} 暖纸左栏×暗黑终端信息卡片",
        "primary_scene_field": "mascot_action",
        "palette": {
            "left_paper": "#FAF8F4",
            "right_terminal": "#111214",
            "accent_orange": "#EA6825",
            "card_white": "#F6F4EF",
            "decision_cream": "#FCEAC4",
            "memory_ship_mint": "#A7DA8B",
        },
        "style_prompt": (
            "16:9圆角卡片；左32%暖米纸底(#FAF8F4)+橙色✳系列徽章+粗黑大标题+珊瑚橙短杠+8-bit像素橘色方头小人，"
            "右68%深炭黑macOS终端窗(#111214带红黄绿三点与彩色>/run命令行)；暗窗内仅用米白圆角卡(#F6F4EF)、"
            "淡黄菱形(#FCEAC4)、薄荷绿圆柱与交付(#A7DA8B)、珊瑚橙反馈闭环箭头(#EA6825)，简洁扁平线性图标"
        ),
        "default_constraints": [
            "所有汉字与英文必须100%准确无错字",
            "单卡总汉字严格精简防小字畸变",
            "不增加额外小字说明",
            "无水印",
            "非 3D",
        ],
        "reference_policy": "100% 锁定左32%暖纸栏×右68%深黑终端窗、徽章字号与四色节点语义，不复制原图内容与小人道具",
    },
    "03-crayon-vertical-sketchnote": {
        "short_id": "03",
        "name": "极净白底炭笔蜡笔竖版笔记流",
        "card": "references/styles/03-crayon-vertical-sketchnote.md",
        "aspect_ratios": ["4:5", "2:3", "3:4"],
        "default_aspect": "4:5",
        "max_nodes": 9,
        "max_zh_chars_warn": 1,
        "max_zh_chars_err": 200,
        "max_en_words_per_node": 4,
        "max_edge_label_chars": 18,
        "has_props_by_default": False,
        "recommended_for": "系统范式演进、连载架构长文、50/50 双栏镜像对比、移动端高完读教程",
        "text_ceiling_desc": "4:5 模式纯英文 1–4 词/框（零畸变）；2:3 / 3:4 实战流可中英混排+底栏声明",
        "use_case": "vertical-crayon-flowcard",
        "asset_type_template": "极净纯白底 {aspect_ratio} 竖版炭笔蜡笔技术流程卡",
        "primary_scene_field": "scene_and_subject",
        "palette": {
            "background": "#FEFEFE",
            "charcoal_outline": "#1E293B",
            "title_underline_blue": "#5BA4F5",
            "sky_blue": "#CBE7FF",
            "mint_green": "#CFF5C8",
            "lavender": "#E6D6FF",
            "warm_apricot": "#FFD9A8",
            "loop_royal_blue": "#1565D8",
            "hero_sandbox_orange": "#E8751A",
        },
        "style_prompt": (
            "极净纯白纸底(#FEFEFE)，顶置深炭藏青(#151E34)手写粗标题配一条天蓝色(#5BA4F5)宽蜡笔下划线；"
            "节点采用统一粗细深炭藏青(#1E293B)手绘蜡笔圆角胶囊，内部45度斜向彩铅排线四色循环"
            "(天蓝#CBE7FF/薄荷绿#CFF5C8/薰衣草紫#E6D6FF/暖杏橙#FFD9A8)；"
            "左侧回环统一宝蓝(#1565D8)大弧线，三路并行统一左蓝/中绿/右橙三色曲线箭头，极简出版级图鉴质感"
        ),
        "default_constraints": [
            "严格锁定竖幅画幅",
            "所有文字100%拼写准确无重复介词",
            "每条有向边单向清晰无漏连",
            "无水印",
            "无渐变",
            "无阴影",
            "非 3D",
        ],
        "reference_policy": "100% 锁定母图的画幅比例、纯白底色、粗炭笔胶囊框、45度四色彩铅排线与顶置蓝下划线样式，仅替换拓扑与文字",
    },
    "04-warm-watercolor-flowchart": {
        "short_id": "04",
        "name": "暖米纸彩铅/水彩手绘架构与流程图",
        "card": "references/styles/04-warm-watercolor-flowchart.md",
        "aspect_ratios": ["3:2", "16:9", "21:9", "1:2", "3:5"],
        "default_aspect": "3:2",
        "max_nodes": 9,
        "max_zh_chars_warn": 55,
        "max_zh_chars_err": 95,
        "max_edge_label_chars": 10,
        "has_props_by_default": False,
        "recommended_for": "系统蓝图总纲、竞品深度逆向总图（配 06 白板）、Workflow 架构白皮书",
        "text_ceiling_desc": "流程图每盒 ≤4 汉字；高密度 3:2 全景总图用纯英文术语+证据徽章",
        "use_case": "warm-paper-flowchart",
        "asset_type_template": "暖米纸彩铅水彩手绘架构/流程图，{aspect_ratio}",
        "primary_scene_field": "scene_and_subject",
        "palette": {
            "paper_bg": "#FAF8F2",
            "ink_navy": "#13224A",
            "arrow_royal_blue": "#1E5FD9",
            "gateway_orange": "#FFE8D1",
            "runtime_cyan": "#CFF7FC",
            "compute_lavender": "#EFE4FF",
            "storage_mint": "#DCF9CD",
            "base_yellow": "#FFF6D6",
            "retry_brick_red": "#C83E32",
            "pass_grass_green": "#499358",
        },
        "style_prompt": (
            "浅暖米白微纸纹底(#FAF8F2)，微抖2.5px黑色手绘签字笔/蜡笔圆角框，内部柔和彩铅斜向排线或淡彩水彩填充，"
            "全篇锁死功能马卡龙色码(橙/青蓝/薰衣草紫/草绿/奶油黄/樱花粉)，宝蓝(#1E5FD9)或墨黑手绘箭头，"
            "失败回炉用砖红(#C83E32)通过用草绿(#499358)，重点框角可点缀2-3笔短放射线(///)，高留白"
        ),
        "default_constraints": [
            "逐条核对有向箭头单向箭尖，禁止误画双向箭或漏画入边",
            "无机械直尺线与冰冷系统黑体",
            "跨图语义色码严格一致",
            "无水印",
            "非 3D 霓虹",
        ],
        "reference_policy": "锁定暖米纸底、手绘描边粗细、功能语义色码与手写字体风格，不复制原图拓扑与道具",
    },
    "05-cleanline-isometric-metaphor": {
        "short_id": "05",
        "name": "纯白清线等轴测生活隐喻图",
        "card": "references/styles/05-cleanline-isometric-metaphor.md",
        "aspect_ratios": ["16:9"],
        "default_aspect": "16:9",
        "max_nodes": 8,
        "max_zh_chars_warn": 75,
        "max_zh_chars_err": 130,
        "max_edge_label_chars": 24,
        "has_props_by_default": True,
        "recommended_for": "底层结构逆向、抽象工程哲学降维、物理/生活空间隐喻深度剖析",
        "text_ceiling_desc": "≤8 外围标注气泡；物体微表面禁止微缩可读英文（防畸变）",
        "use_case": "isometric-metaphor-infographic",
        "asset_type_template": "纯白底清线等轴测生活隐喻图，{aspect_ratio}",
        "primary_scene_field": "metaphor_scene",
        "palette": {
            "background": "#FFFFFF",
            "clean_ink": "#1E1E1E",
            "warm_wood": "#D9A773",
            "cool_gray": "#E5E8EC",
            "func_red": "#D93B32",
            "func_blue": "#2E7BBF",
            "func_yellow": "#F7D249",
            "func_green": "#2FA353",
            "func_purple": "#8B5CB0",
        },
        "style_prompt": (
            "100%纯白无边框背景(#FFFFFF)，四周保留15-20%纯白留白；欧美科普漫画清线风(Ligne Claire)，"
            "统一1.5-2px清晰均匀黑色轮廓线(#1E1E1E)，哑光莫兰迪平涂+适度功能色点缀，"
            "等轴测俯视剖面物理场景，外围用黑色弯曲箭头或15%浅色圆角气泡精准标注；物体微表面用抽象线条代替微字"
        ),
        "default_constraints": [
            "标注气泡与清单严格一一对应，绝不重复生成相同气泡",
            "禁止在书脊/微型卡片/瓶罐表面渲染易畸变微缩英文",
            "无阴影光晕",
            "无水印",
            "非 3D 写实渲染",
        ],
        "reference_policy": "严格继承纯白底、1.5-2px均匀黑线清线风与哑光平涂质感，绝不复用上一张物理场景建筑或器物",
    },
    "06-monochrome-mermaid-whiteboard": {
        "short_id": "06",
        "name": "极简黑白/浅冰蓝 Mermaid 工程白板风",
        "card": "references/styles/06-monochrome-mermaid-whiteboard.md",
        "aspect_ratios": ["auto"],
        "default_aspect": "auto",
        "max_nodes": 12,
        "max_zh_chars_warn": 180,
        "max_zh_chars_err": 300,
        "max_edge_label_chars": 24,
        "has_props_by_default": False,
        "recommended_for": "3+ 角色精确时序、并发 par、状态机、运维分层 RFC、工具契约（双轨精确轨）",
        "text_ceiling_desc": "≤12 节点；2–8 字精确短词或协议名；长路径做语义缩写防折行",
        "use_case": "mermaid-whiteboard",
        "asset_type_template": "飞书原生 Mermaid 工程白板图",
        "primary_scene_field": "scene_and_subject",
        "palette": {
            "background": "#FFFFFF",
            "node_ice_blue": "#F2F5FC",
            "border_ink": "#1F2329",
            "decision_note_cream": "#FFF2CC",
            "subgraph_lemon": "#F6F8D5",
            "antipattern_pink": "#F8CECC",
        },
        "mermaid_init": (
            '%%{init: {"theme":"base","themeVariables":{'
            '"background":"#FFFFFF","primaryColor":"#F2F5FC","primaryTextColor":"#1F2329",'
            '"primaryBorderColor":"#1F2329","lineColor":"#1F2329","secondaryColor":"#FFF2CC",'
            '"tertiaryColor":"#F6F8D5","noteBkgColor":"#FFF6D6","noteBorderColor":"#1F2329",'
            '"actorBkg":"#F2F5FC","actorBorderColor":"#1F2329","actorTextColor":"#1F2329"'
            '}}}%%'
        ),
    },
    "07-frosted-glass-3d-stack": {
        "short_id": "07",
        "name": "3D 柔光磨砂玻璃分层架构母图",
        "card": "references/styles/07-frosted-glass-3d-stack.md",
        "aspect_ratios": ["4:3"],
        "default_aspect": "4:3",
        "max_nodes": 7,
        "max_zh_chars_warn": 1,
        "max_zh_chars_err": 15,
        "max_en_words_per_node": 5,
        "max_edge_label_chars": 0,
        "has_props_by_default": False,
        "recommended_for": "大型系列教程唯一「镇馆全景坐标母图」（全系列反复复用）",
        "text_ceiling_desc": "≤7 水平分层；纯英文极简层名+子模块名（≤3 词/块），零连线零图标",
        "use_case": "frosted-glass-architecture-stack",
        "asset_type_template": "{aspect_ratio} 柔光磨砂玻璃分层架构全景母图",
        "primary_scene_field": "scene_and_subject",
        "palette": {
            "bg_peach": "#FCEAE0",
            "bg_ice_blue": "#E2ECF7",
            "layer_lavender": "#DDD5F3",
            "layer_mint": "#D4ECE2",
            "layer_cyan": "#CBEAF0",
            "layer_sky": "#C5DDF5",
            "layer_apricot": "#F2D8C4",
            "hero_caramel_amber": "#E8A776",
            "base_silver": "#D9DCE2",
        },
        "style_prompt": (
            "柔和水平双色氛围渐变底(左浅暖蜜桃粉#FCEAE0渐变为右淡雾冰蓝#E2ECF7)；"
            "Apple VisionOS 3D磨砂透明亚克力水晶板水平堆叠，带精致高光斜切面与柔和弥散投影，"
            "辅助层统一低饱和通透粉彩，唯独主角核心层用焦糖琥珀橙(#E8A776)实感板突出；"
            "零黑色描边、零连线箭头、零卡通图标"
        ),
        "default_constraints": [
            "严控 5-7 个水平分层",
            "零连接箭头",
            "零黑色描边",
            "零图标贴纸",
            "仅 1 个焦糖橙主角高亮层",
            "无任何角落水印或四角星",
        ],
        "reference_policy": "单套系列仅维护 1 张母图跨篇复用，无需派生第二张",
    },
    "08-vintage-editorial-plate": {
        "short_id": "08",
        "name": "奶油纸复古技术书刊编辑插画风",
        "card": "references/styles/08-vintage-editorial-plate.md",
        "aspect_ratios": ["16:9"],
        "default_aspect": "16:9",
        "max_nodes": 8,
        "max_zh_chars_warn": 1,
        "max_zh_chars_err": 20,
        "max_en_words_per_node": 6,
        "max_edge_label_chars": 24,
        "has_props_by_default": True,
        "recommended_for": "行业思想综论、工程哲学总纲、外文经典深度二次解读（配 06 白板）",
        "text_ceiling_desc": "≤8 物理部件；全英文大写水平标+底栏 1 行斜体衬线金句，禁用弧形密字",
        "use_case": "vintage-editorial-plate",
        "asset_type_template": "{aspect_ratio} 奶油纸复古技术书刊编辑插画",
        "primary_scene_field": "physical_metaphor",
        "palette": {
            "cream_paper": "#FAF6EE",
            "navy_ink": "#172A45",
            "muted_teal": "#6C9496",
            "terracotta": "#D47D56",
            "mustard_gold": "#C59D5F",
        },
        "style_prompt": (
            "O'Reilly与《纽约客》复古技术书刊编辑插画风；哑光奶油纸底(#FAF6EE)配充足书页白边，"
            "均匀2px深海军蓝钢笔墨线(#172A45)，严格4色莫兰迪平涂(灰青#6C9496、陶土橘#D47D56、芥末金#C59D5F)，"
            "经典物理工程隐喻，水平大写无衬线标签配末端圆点引线，底端居中一行经典斜体衬线总论金句"
        ),
        "default_constraints": [
            "严控 4 色以内",
            "零 3D 光泽与渐变",
            "零荧光霓虹",
            "所有英文标签水平直排，禁止弧形弯曲密字",
            "所有英文拼写100%准确无重复",
            "无水印",
        ],
        "reference_policy": "锁定哑光奶油纸底、深海军蓝墨线与四色莫兰迪平涂，绝不复用前图物理隐喻物",
    },
    "09-cinematic-and-hero-banners": {
        "short_id": "09",
        "name": "纪实电影宽幅 / 赛博 IP 封面 / 3D 粘土系列横幅",
        "card": "references/styles/09-cinematic-and-hero-banners.md",
        "aspect_ratios": ["16:9", "21:9", "3:1", "9:16"],
        "default_aspect": "21:9",
        "max_nodes": 6,
        "max_zh_chars_warn": 30,
        "max_zh_chars_err": 60,
        "max_edge_label_chars": 15,
        "has_props_by_default": True,
        "recommended_for": "L1 运营封面、连载系列导航头图；子类 9A 亦用于组织/人文随笔章节题图",
        "text_ceiling_desc": "按 variant 严格隔离：9A/9B 画面外零叠字；9C 系列横幅 ≤6 公仔+简短支柱词",
        "use_case": "hero-banner-or-cinematic",
        "asset_type_template": "{aspect_ratio} 大圆角宽幅封面/纪实叙事图",
        "primary_scene_field": "subject_and_action",
        "variants": STYLE_09_VARIANTS,
        "palette": STYLE_09_VARIANTS["cyber_ip_theme"]["palette"],
        "style_prompt": STYLE_09_VARIANTS["cyber_ip_theme"]["style_prompt"],
        "default_constraints": STYLE_09_VARIANTS["cyber_ip_theme"]["default_constraints"],
        "reference_policy": STYLE_09_VARIANTS["cyber_ip_theme"]["reference_policy"],
    },
}

# 各风格专属内容字段有序白名单（编译时全部完整透传至 .prompt.json，绝不静默丢弃）
STYLE_PASSTHROUGH_FIELDS: List[str] = [
    # 通用 / 01
    "subtitle",
    "left_illustration",
    "workflow",
    "edges",
    "annotation",
    # 02 暗黑终端像素卡片
    "series_badge",
    "summary_chain",
    "mascot_action",
    "quote",
    "terminal_command",
    "terminal_diagram",
    "terminal_split_comparison",
    # 03 竖版炭笔笔记流
    "layout_pattern",
    "nodes_top_to_bottom",
    "arrows",
    "stages",
    "bottom_disclaimer",
    # 04 暖米纸架构总图
    "zones",
    "epistemic_badges",
    "bottom_legend_bar",
    # 05 纯白清线等轴测
    "metaphor_scene",
    "mapped_callouts",
    # 07 3D 磨砂玻璃堆叠
    "layers",
    "layers_top_to_bottom",
    # 08 复古技术书刊插画
    "physical_metaphor",
    "callouts",
    "bottom_serif_italic_thesis",
    # 09 纪实电影 / 赛博 IP / 3D 毛绒系列横幅
    "variant",
    "era_and_color_grade",
    "subject_and_action",
    "story_props",
    "plush_lineup",
    "top_right_checklist",
]

STRICT_MERMAID_DIAGRAM_TYPES = {
    "sequence",
    "concurrent_sequence",
    "state_machine",
    "protocol_handoff",
    "multi_actor_sequence",
    "strict_decision_tree",
}

ZH_RE = re.compile(r"[\u4e00-\u9fff]")


def count_zh(text: str) -> int:
    return len(ZH_RE.findall(text or ""))


def count_en_words(text: str) -> int:
    cleaned = ZH_RE.sub(" ", text or "")
    tokens = re.findall(r"[A-Za-z0-9_./:-]+", cleaned)
    return len(tokens)


def is_style03_bilingual(fig: Dict[str, Any]) -> bool:
    """统一 Style 03 对 2:3 与 3:4 双语模式的校验与编译口径（4:5 默认纯英文巅峰模式）。"""
    variant = str(fig.get("variant") or "")
    aspect = str(fig.get("aspect_ratio") or STYLES["03-crayon-vertical-sketchnote"]["default_aspect"])
    return variant == "bilingual_2x3" or aspect in ("2:3", "3:4")


def resolve_style_09_variant(fig: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    variant = str(fig.get("variant") or "").strip()
    if variant in STYLE_09_VARIANTS:
        return STYLE_09_VARIANTS[variant]
    return None


def _flatten_strings(obj: Any, skip_keys: Optional[set] = None) -> List[str]:
    """递归提取嵌套 JSON 结构中用于画面渲染的可读文字，跳过视觉导演描述键。"""
    skip = skip_keys or set()
    out: List[str] = []
    if isinstance(obj, str):
        if obj.strip():
            out.append(obj.strip())
    elif isinstance(obj, list):
        for item in obj:
            out.extend(_flatten_strings(item, skip))
    elif isinstance(obj, dict):
        for k, v in obj.items():
            if k in skip:
                continue
            out.extend(_flatten_strings(v, skip))
    return out


@dataclass
class Issue:
    level: str  # ERROR | WARNING | INFO
    rule: str
    figure_id: str
    message: str


@dataclass
class ValidationResult:
    issues: List[Issue] = field(default_factory=list)

    @property
    def errors(self) -> List[Issue]:
        return [i for i in self.issues if i.level == "ERROR"]

    @property
    def warnings(self) -> List[Issue]:
        return [i for i in self.issues if i.level == "WARNING"]

    @property
    def ok(self) -> bool:
        return len(self.errors) == 0


def collect_figure_text_stats(fig: Dict[str, Any]) -> Tuple[int, List[str], List[str]]:
    """提取单图所有渲染文本的汉字总数、节点标签清单与边标签清单（覆盖全部 9 套风格专属字段）。"""
    node_labels: List[str] = []
    rendered_texts: List[str] = []

    # 1. 标准 nodes / workflow
    for key in ("nodes", "workflow"):
        for n in fig.get(key) or []:
            if isinstance(n, str):
                node_labels.append(n)
            elif isinstance(n, dict):
                lbl = n.get("label") or n.get("name") or ""
                if lbl:
                    node_labels.append(str(lbl))

    # 2. Style 03: nodes_top_to_bottom（含 parallel_row）
    for item in fig.get("nodes_top_to_bottom") or []:
        if isinstance(item, str):
            node_labels.append(item)
        elif isinstance(item, dict):
            if "parallel_row" in item and isinstance(item["parallel_row"], list):
                for sub in item["parallel_row"]:
                    lbl = sub.get("label", "") if isinstance(sub, dict) else str(sub)
                    if lbl:
                        node_labels.append(str(lbl))
            elif item.get("label"):
                node_labels.append(str(item["label"]))

    # 3. Style 02: terminal_diagram / terminal_split_comparison
    td = fig.get("terminal_diagram")
    if isinstance(td, dict):
        for n in td.get("nodes") or []:
            node_labels.append(str(n.get("label", n) if isinstance(n, dict) else n))
        rendered_texts.extend(_flatten_strings(td, skip_keys={"icon", "style", "color"}))
    tsc = fig.get("terminal_split_comparison")
    if isinstance(tsc, dict):
        for col_key in ("left_column", "right_column"):
            col = tsc.get(col_key)
            if isinstance(col, dict):
                for step in col.get("flow") or []:
                    node_labels.append(str(step))
        rendered_texts.extend(_flatten_strings(tsc, skip_keys={"icon", "style", "color"}))

    # 4. Style 04: zones（全景总架构图）
    for z in fig.get("zones") or []:
        if isinstance(z, dict):
            if z.get("name"):
                node_labels.append(str(z["name"]))
            for child in z.get("children") or []:
                if isinstance(child, dict) and child.get("name"):
                    node_labels.append(str(child["name"]))
            rendered_texts.extend(
                _flatten_strings(z, skip_keys={"position", "border_color", "bg", "placement", "icon"})
            )
        elif isinstance(z, str):
            node_labels.append(z)

    # 5. Style 05 & 08: callouts / mapped_callouts
    for c in (fig.get("callouts") or []) + (fig.get("mapped_callouts") or []):
        if isinstance(c, dict):
            parts = [str(c.get(k, "")).strip() for k in ("heading_upper", "label") if c.get(k)]
            if parts:
                node_labels.append(" ".join(parts))
            for k in ("heading_upper", "subtext", "label"):
                if c.get(k):
                    rendered_texts.append(str(c[k]))
        elif isinstance(c, str):
            node_labels.append(c)

    # 6. Style 07: layers / layers_top_to_bottom（水平分层计数，split_row 计为 1 行）
    for layer_key in ("layers", "layers_top_to_bottom"):
        for layer_item in fig.get(layer_key) or []:
            if isinstance(layer_item, str):
                node_labels.append(layer_item)
            elif isinstance(layer_item, dict):
                if "split_row" in layer_item and isinstance(layer_item["split_row"], list):
                    names = [str(x.get("name", "")) for x in layer_item["split_row"] if isinstance(x, dict)]
                    node_labels.append(" / ".join(filter(None, names)) or "split_row")
                elif layer_item.get("name"):
                    node_labels.append(str(layer_item["name"]))
                rendered_texts.extend(
                    _flatten_strings(layer_item, skip_keys={"tint", "is_hero", "color"})
                )

    # 7. Style 09 (9C plush_series_banner): plush_lineup & top_right_checklist
    if fig.get("plush_lineup"):
        for p in fig["plush_lineup"]:
            node_labels.append(str(p))
            rendered_texts.append(str(p))
    if fig.get("top_right_checklist"):
        rendered_texts.extend(str(x) for x in fig["top_right_checklist"])

    # 8. 边标签
    edge_labels: List[str] = []
    for e in fig.get("edges") or []:
        if isinstance(e, dict) and e.get("label"):
            edge_labels.append(str(e["label"]))

    # 9. 其他画面内直接渲染的顶层文本字段（不包含仅给模型看的人物/场景描述 prose）
    direct_rendered_keys = (
        "title",
        "subtitle",
        "annotation",
        "quote",
        "series_badge",
        "summary_chain",
        "bottom_serif_italic_thesis",
        "bottom_legend_bar",
        "bottom_disclaimer",
        "terminal_command",
    )
    for k in direct_rendered_keys:
        if fig.get(k):
            rendered_texts.append(str(fig[k]))
    if fig.get("epistemic_badges"):
        rendered_texts.extend(str(x) for x in fig["epistemic_badges"])
    if fig.get("stages"):
        rendered_texts.extend(_flatten_strings(fig["stages"]))

    all_text = " ".join(node_labels + edge_labels + rendered_texts)
    return count_zh(all_text), node_labels, edge_labels


def validate_plan(plan: Any) -> ValidationResult:
    res = ValidationResult()

    if not isinstance(plan, dict):
        res.issues.append(
            Issue("ERROR", "R0-INVALID-ROOT", "plan", "顶层 JSON 必须为对象 (dict)，不能是数组或标量。")
        )
        return res

    primary_style = plan.get("primary_style_id", "")
    if primary_style not in STYLES:
        res.issues.append(
            Issue(
                "ERROR",
                "R0-INVALID-PRIMARY-STYLE",
                "plan",
                f"primary_style_id '{primary_style}' 不在 9 套内置风格中，请运行 list-styles 查看合法 ID。",
            )
        )

    figures = plan.get("figures")
    if not isinstance(figures, list) or not figures:
        res.issues.append(Issue("ERROR", "R0-EMPTY-FIGURES", "plan", "figures 必须为非空数组。"))
        return res

    seen_ids = set()
    body_ai_figures: List[Dict[str, Any]] = []
    anchor_ids: List[str] = []
    series_glass_reuse_count = 0
    prior_prop_figures: List[str] = []

    for idx, fig in enumerate(figures):
        if not isinstance(fig, dict):
            res.issues.append(
                Issue("ERROR", "R0-INVALID-FIGURE", f"fig_index_{idx}", "figures 数组中的每一项必须为 JSON 对象 (dict)。")
            )
            continue

        fid = str(fig.get("id") or f"fig_index_{idx}")
        if fid in seen_ids:
            res.issues.append(Issue("ERROR", "R0-DUPLICATE-ID", fid, f"图号 '{fid}' 重复。"))
        seen_ids.add(fid)

        layer = str(fig.get("layer") or "body_concept")
        track = str(fig.get("track") or "")
        style_id = str(fig.get("style_id") or "")
        diagram_type = str(fig.get("diagram_type") or "")
        variant = str(fig.get("variant") or "")

        # ------------------------------------------------------------------
        # 校验 0：track / layer / style_id 三者一致性（防止编译阶段错配崩溃）
        # ------------------------------------------------------------------
        if layer == "protocol_whiteboard" and style_id != "06-monochrome-mermaid-whiteboard":
            res.issues.append(
                Issue(
                    "ERROR",
                    "R1-LAYER-STYLE-MISMATCH",
                    fid,
                    f"layer='protocol_whiteboard' 必须使用 '06-monochrome-mermaid-whiteboard'，不能混用 '{style_id}'。",
                )
            )
        if track == "mermaid_whiteboard" and style_id != "06-monochrome-mermaid-whiteboard":
            res.issues.append(
                Issue(
                    "ERROR",
                    "R1-TRACK-STYLE-MISMATCH",
                    fid,
                    f"track='mermaid_whiteboard' 必须搭配 style_id='06-monochrome-mermaid-whiteboard'（当前为 '{style_id}'）。",
                )
            )
        if style_id == "06-monochrome-mermaid-whiteboard" and track and track != "mermaid_whiteboard":
            res.issues.append(
                Issue(
                    "ERROR",
                    "R1-TRACK-STYLE-MISMATCH",
                    fid,
                    f"style_id='06-monochrome-mermaid-whiteboard' 的 track 必须为 'mermaid_whiteboard'（当前为 '{track}'）。",
                )
            )
        if track == "empirical_screenshot" and style_id != "empirical-screenshot":
            res.issues.append(
                Issue(
                    "ERROR",
                    "R1-TRACK-STYLE-MISMATCH",
                    fid,
                    f"track='empirical_screenshot' 必须搭配 style_id='empirical-screenshot'（当前为 '{style_id}'）。",
                )
            )

        # is_style_anchor 归属红线：只允许标在 L2 body_concept 的非白板 AI 图上
        if fig.get("is_style_anchor"):
            if layer != "body_concept" or style_id in ("06-monochrome-mermaid-whiteboard", "empirical-screenshot"):
                res.issues.append(
                    Issue(
                        "ERROR",
                        "R4-INVALID-ANCHOR-LAYER",
                        fid,
                        f"is_style_anchor=true 仅允许标在 layer='body_concept' 的正文 AI 概念图上（禁止标在 '{layer}' / '{style_id}'）。",
                    )
                )
            else:
                anchor_ids.append(fid)

        # empirical-screenshot 单独分支
        if style_id == "empirical-screenshot":
            if layer != "empirical_proof":
                res.issues.append(
                    Issue("WARNING", "R1-LAYER-MISMATCH", fid, "empirical-screenshot 建议归类到 layer='empirical_proof'。")
                )
            if track and track != "empirical_screenshot":
                res.issues.append(
                    Issue("ERROR", "R1-TRACK-STYLE-MISMATCH", fid, f"empirical-screenshot 的 track 不应为 '{track}'。")
                )
            ann = fig.get("annotation_spec") or {}
            if isinstance(ann, dict) and ann.get("highlight_boxes", 0) > 1:
                res.issues.append(
                    Issue("WARNING", "R5-SCREENSHOT-CLUTTER", fid, "实证截图轻量标注最多保留 1 个天蓝细框，避免满屏红框涂鸦。")
                )
            continue

        if style_id not in STYLES:
            res.issues.append(Issue("ERROR", "R0-INVALID-STYLE", fid, f"未知 style_id '{style_id}'。"))
            continue

        spec = STYLES[style_id]

        # Style 09 variant 校验
        s09_variant_spec: Optional[Dict[str, Any]] = None
        if style_id == "09-cinematic-and-hero-banners":
            s09_variant_spec = resolve_style_09_variant(fig)
            if s09_variant_spec is None:
                res.issues.append(
                    Issue(
                        "ERROR",
                        "R0-INVALID-STYLE09-VARIANT",
                        fid,
                        f"Style 09 必须显式指定合法 variant（{', '.join(STYLE_09_VARIANTS.keys())}），防止 9A/9B/9C 三套互斥画风混灌同一 Prompt。",
                    )
                )

        # ------------------------------------------------------------------
        # 校验 ①：单篇锁风 + 视觉三层隔离
        # ------------------------------------------------------------------
        if layer == "body_concept" and style_id != "06-monochrome-mermaid-whiteboard":
            if style_id == "09-cinematic-and-hero-banners":
                if not (primary_style == "09-cinematic-and-hero-banners" and variant == "cinematic_editorial"):
                    res.issues.append(
                        Issue(
                            "ERROR",
                            "R1-L1-ISOLATION-VIOLATION",
                            fid,
                            "09 风格仅允许用于 L1 运营封面层(layer='hero_banner')，或人文随笔全文锁死 variant='cinematic_editorial'；严禁将赛博/粘土横幅混入正文概念区。",
                        )
                    )
            elif style_id == "07-frosted-glass-3d-stack" and fig.get("is_series_overview_reuse"):
                series_glass_reuse_count += 1
                if series_glass_reuse_count > 1:
                    res.issues.append(
                        Issue("ERROR", "R1-TOO-MANY-GLASS-STACKS", fid, "同篇最多复用 1 张 07 系列磨砂玻璃总览母图。")
                    )
                else:
                    res.issues.append(
                        Issue("INFO", "R1-SERIES-OVERVIEW-REUSE", fid, "允许复用 1 张 07 系列全景坐标母图。")
                    )
            else:
                body_ai_figures.append(fig)
                if primary_style in STYLES and style_id != primary_style:
                    res.issues.append(
                        Issue(
                            "ERROR",
                            "R1-SINGLE-STYLE-LOCK",
                            fid,
                            f"单篇锁风冲突：正文概念图使用了 '{style_id}'，与全篇锁定主力风格 '{primary_style}' 不一致。",
                        )
                    )

        # ------------------------------------------------------------------
        # 校验 ②：画幅合法性 + 单图节点数上限 + Style 07 禁连线
        # ------------------------------------------------------------------
        allowed_aspects = s09_variant_spec["aspect_ratios"] if s09_variant_spec else spec["aspect_ratios"]
        raw_aspect = fig.get("aspect_ratio")
        if raw_aspect is not None and str(raw_aspect).strip() != "":
            if str(raw_aspect) not in allowed_aspects:
                res.issues.append(
                    Issue(
                        "ERROR",
                        "R2-INVALID-ASPECT-RATIO",
                        fid,
                        f"画幅 '{raw_aspect}' 不符合风格 '{style_id}'"
                        + (f" ({variant})" if variant and style_id == "09-cinematic-and-hero-banners" else "")
                        + f" 规范，允许值：{', '.join(allowed_aspects)}。",
                    )
                )

        if style_id == "07-frosted-glass-3d-stack" and (fig.get("edges") or []):
            res.issues.append(
                Issue(
                    "ERROR",
                    "R2-STYLE07-FORBIDS-EDGES",
                    fid,
                    "Style 07（3D 柔光磨砂玻璃分层母图）严格禁止连接线与箭头（edges 必须为空），层级关系仅靠堆叠与焦糖橙高亮表达。",
                )
            )

        zh_total, node_labels, edge_labels = collect_figure_text_stats(fig)
        max_nodes = spec["max_nodes"]
        if style_id == "04-warm-watercolor-flowchart" and (variant == "system_overview_5zone" or fig.get("zones")):
            max_nodes = 14
        if len(node_labels) > max_nodes:
            res.issues.append(
                Issue(
                    "ERROR",
                    "R2-MAX-NODES-EXCEEDED",
                    fid,
                    f"节点数 {len(node_labels)} 超过风格 '{style_id}' 上限 ({max_nodes})，请拆分图表或改走表格/白板。",
                )
            )

        # ------------------------------------------------------------------
        # 校验 ③：精确多方时序 / 状态机强制走 06 Mermaid 白板轨
        # ------------------------------------------------------------------
        participants = fig.get("participants") or []
        needs_mermaid = (
            diagram_type in STRICT_MERMAID_DIAGRAM_TYPES
            or len(participants) >= 3
            or bool(fig.get("requires_exact_topology"))
        )
        if needs_mermaid and style_id != "06-monochrome-mermaid-whiteboard":
            res.issues.append(
                Issue(
                    "ERROR",
                    "R3-MUST-USE-MERMAID",
                    fid,
                    f"图型 '{diagram_type}'（参与者数={len(participants)}，精确拓扑={bool(fig.get('requires_exact_topology'))}）"
                    "属于精确协议/多方时序/状态机，禁止交给 AI 生图，必须切换为 '06-monochrome-mermaid-whiteboard'！",
                )
            )

        # 对 Mermaid 源码做常见翻车体检（防孤立悬空泳道 & 裸 and 空括号）
        if style_id == "06-monochrome-mermaid-whiteboard":
            m_type = str(fig.get("mermaid_type") or "")
            m_lines = [str(x).strip() for x in (fig.get("mermaid_body") or [])]
            if m_type == "sequenceDiagram" and m_lines:
                declared = []
                interactions = []
                for line in m_lines:
                    m_part = re.match(r"^(?:participant|actor)\s+(\S+)(?:\s+as\s+(.+))?$", line)
                    if m_part:
                        declared.append(m_part.group(1))
                    else:
                        interactions.append(line)
                    if line == "and":
                        res.issues.append(
                            Issue(
                                "WARNING",
                                "R3-MERMAID-EMPTY-AND",
                                fid,
                                "Mermaid sequenceDiagram 存在裸 `and`（未写标签），飞书白板会渲染为空方括号 `[]`，请补充简短标签。",
                            )
                        )
                joined = "\n".join(interactions)
                for alias in declared:
                    if not re.search(rf"(^|[^A-Za-z0-9_]){re.escape(alias)}([^A-Za-z0-9_]|$)", joined):
                        res.issues.append(
                            Issue(
                                "ERROR",
                                "R3-MERMAID-DANGLING-LANE",
                                fid,
                                f"Mermaid 时序图参与者 '{alias}' 全程未参与任何消息收发（悬空孤立泳道），请删除或接入交互。",
                            )
                        )

        # ------------------------------------------------------------------
        # 校验 ④：跨图防道具复读（avoid_from_previous）
        # ------------------------------------------------------------------
        if style_id != "06-monochrome-mermaid-whiteboard" and layer == "body_concept":
            has_props = fig.get("has_character_or_metaphor_props")
            if has_props is None:
                has_props = spec["has_props_by_default"]
            if has_props:
                if prior_prop_figures and not fig.get("is_style_anchor"):
                    avoid_list = fig.get("avoid_from_previous")
                    if not isinstance(avoid_list, list) or not [x for x in avoid_list if str(x).strip()]:
                        res.issues.append(
                            Issue(
                                "ERROR",
                                "R4-MISSING-AVOID-FROM-PREVIOUS",
                                fid,
                                f"同篇已有前序含人物/隐喻道具图 ({', '.join(prior_prop_figures)})，"
                                "本续图必须填写非空 `avoid_from_previous` 数组以阻断 Style-Reference 道具泄漏。",
                            )
                        )
                prior_prop_figures.append(fid)

            if len(body_ai_figures) >= 2 and not fig.get("is_style_anchor") and fig.get("uses_style_reference") is False:
                res.issues.append(
                    Issue(
                        "WARNING",
                        "R4-NO-STYLE-REF",
                        fid,
                        "正文续图未开启 `uses_style_reference: true`，可能导致同篇风格漂移。",
                    )
                )

        # ------------------------------------------------------------------
        # 校验 ⑤：高风险风格文字量与语言风险检查
        # ------------------------------------------------------------------
        if style_id == "03-crayon-vertical-sketchnote":
            if not is_style03_bilingual(fig):
                if zh_total > 0:
                    res.issues.append(
                        Issue(
                            "WARNING",
                            "R5-CRAYON-4X5-PREFER-EN",
                            fid,
                            f"03 风格 4:5 工业巅峰模式检测到 {zh_total} 个汉字；强烈建议保持纯英文 1–4 词/框以实现零畸变（或改为 2:3 / 3:4 双语模式）。",
                        )
                    )
                for lbl in node_labels:
                    if count_en_words(lbl) > spec["max_en_words_per_node"] and count_zh(lbl) == 0:
                        res.issues.append(
                            Issue(
                                "ERROR",
                                "R5-NODE-TEXT-OVERFLOW",
                                fid,
                                f"4:5 竖卡节点 '{lbl}' 超过 {spec['max_en_words_per_node']} 个英文词，易挤爆胶囊导致文字畸变。",
                            )
                        )
            else:
                if zh_total > 220:
                    res.issues.append(
                        Issue("ERROR", "R5-ZH-OVERFLOW", fid, f"2:3/3:4 双语竖图汉字数 ({zh_total}) 过高（>220），乱码风险极高，请拆图。")
                    )
                elif zh_total > 150:
                    res.issues.append(
                        Issue("WARNING", "R5-ZH-DENSE", fid, f"2:3/3:4 双语竖图汉字数达 {zh_total}，出图后务必逐字肉眼复核。")
                    )
        elif style_id in ("07-frosted-glass-3d-stack", "08-vintage-editorial-plate"):
            if zh_total > spec["max_zh_chars_err"]:
                res.issues.append(
                    Issue(
                        "ERROR",
                        "R5-ENGLISH-NATIVE-STYLE",
                        fid,
                        f"风格 '{style_id}' 原生为纯英文排版，当前画面渲染文本含 {zh_total} 个汉字将破坏质感并增加崩坏风险。",
                    )
                )
            elif zh_total > 0:
                res.issues.append(
                    Issue("WARNING", "R5-ENGLISH-NATIVE-STYLE", fid, f"风格 '{style_id}' 建议使用纯英文短词（当前渲染文本含 {zh_total} 个汉字）。")
                )
        elif style_id == "09-cinematic-and-hero-banners":
            if s09_variant_spec and s09_variant_spec.get("enforce_zh_limit"):
                if zh_total > spec["max_zh_chars_err"]:
                    res.issues.append(
                        Issue("ERROR", "R5-ZH-OVERFLOW", fid, f"3D 毛绒系列横幅汉字数 ({zh_total}) 超过安全上限 ({spec['max_zh_chars_err']})。")
                    )
                elif zh_total > spec["max_zh_chars_warn"]:
                    res.issues.append(
                        Issue("WARNING", "R5-ZH-DENSE", fid, f"3D 毛绒系列横幅汉字数达 {zh_total}，建议精简标签并逐字复核。")
                    )
        elif style_id != "06-monochrome-mermaid-whiteboard":
            if zh_total > spec["max_zh_chars_err"]:
                res.issues.append(
                    Issue(
                        "ERROR",
                        "R5-ZH-OVERFLOW",
                        fid,
                        f"图内总汉字数 ({zh_total}) 超过风格 '{style_id}' 安全上限 ({spec['max_zh_chars_err']})，极易触发密集中文乱码崩坏；请精简文案、拆图或改用 HTML/Mermaid。",
                    )
                )
            elif zh_total > spec["max_zh_chars_warn"]:
                res.issues.append(
                    Issue(
                        "WARNING",
                        "R5-ZH-DENSE",
                        fid,
                        f"图内总汉字数 ({zh_total}) 接近风格 '{style_id}' 警戒线 ({spec['max_zh_chars_warn']})，建议精简并加强肉眼逐字质检。",
                    )
                )

        max_edge = spec.get("max_edge_label_chars", 16)
        if max_edge > 0:
            for el in edge_labels:
                visual_units = count_zh(el) * 2 + (len(el) - count_zh(el))
                if visual_units > max_edge * 2:
                    res.issues.append(
                        Issue(
                            "WARNING",
                            "R5-EDGE-LABEL-LONG",
                            fid,
                            f"箭头边标签 '{el}' 视觉宽度过长（建议汉字 ≤{max_edge} 字或英文短标识符），可能导致折行或拥挤。",
                        )
                    )

    # 校验多张正文 AI 图是否存在唯一 Style Anchor 母图
    if len(body_ai_figures) >= 2:
        if len(anchor_ids) == 0:
            res.issues.append(
                Issue(
                    "ERROR",
                    "R4-MISSING-STYLE-ANCHOR",
                    "plan",
                    f"全篇有 {len(body_ai_figures)} 张正文 AI 概念图，但未指定 `is_style_anchor: true` 的第 1 张母图！",
                )
            )
        elif len(anchor_ids) > 1:
            res.issues.append(
                Issue(
                    "WARNING",
                    "R4-MULTIPLE-ANCHORS",
                    "plan",
                    f"检测到多个 Style Anchor ({', '.join(anchor_ids)})，建议全篇只保留第 1 张母图以保证最高一致性。",
                )
            )

    return res


def _safe_alias(prefix: str, idx: int) -> str:
    return f"{prefix}{idx}"


def build_mermaid_source(fig: Dict[str, Any]) -> str:
    """按 mermaid_type 生成 100% 合法对应语法（严禁向时序/状态图灌入 flowchart 语法）。"""
    spec = STYLES["06-monochrome-mermaid-whiteboard"]
    init_line = spec["mermaid_init"]
    m_type = str(fig.get("mermaid_type") or "").strip()
    body = fig.get("mermaid_body") or []

    if not m_type:
        d_type = str(fig.get("diagram_type") or "")
        if "sequence" in d_type:
            m_type = "sequenceDiagram"
        elif "state" in d_type:
            m_type = "stateDiagram-v2"
        elif "timeline" in d_type:
            m_type = "timeline"
        else:
            m_type = "flowchart LR"

    lines = [init_line, m_type]
    if body:
        for row in body:
            lines.append(f"    {row}")
        return "\n".join(lines) + "\n"

    # 无显式 mermaid_body 时，按具体 Mermaid 图种生成合法语法脚手架
    nodes = [
        (n["label"] if isinstance(n, dict) else str(n))
        for n in (fig.get("nodes") or [])
    ]
    edges = fig.get("edges") or []

    if m_type == "sequenceDiagram":
        actors = [str(p) for p in (fig.get("participants") or [])] or nodes
        if not actors and edges:
            seen_a: List[str] = []
            for e in edges:
                for end in (str(e.get("from", "")), str(e.get("to", ""))):
                    if end and end not in seen_a:
                        seen_a.append(end)
            actors = seen_a
        alias_map: Dict[str, str] = {}
        for idx, actor in enumerate(actors, start=1):
            alias = _safe_alias("P", idx)
            alias_map[actor] = alias
            lines.append(f"    participant {alias} as {actor}")
        if edges:
            for e in edges:
                src = alias_map.get(str(e.get("from", "")), str(e.get("from", "")))
                dst = alias_map.get(str(e.get("to", "")), str(e.get("to", "")))
                lbl = str(e.get("label", "")).strip() or "message"
                arrow = "-->>" if e.get("dashed") else "->>"
                lines.append(f"    {src}{arrow}{dst}: {lbl}")
        elif len(actors) >= 2:
            for i in range(len(actors) - 1):
                lines.append(f"    {alias_map[actors[i]]}->>{alias_map[actors[i + 1]]}: step {i + 1}")
        elif len(actors) == 1:
            lines.append(f"    {alias_map[actors[0]]}->>{alias_map[actors[0]]}: self check")
        return "\n".join(lines) + "\n"

    if m_type == "stateDiagram-v2":
        alias_map = {}
        for idx, st in enumerate(nodes, start=1):
            alias = _safe_alias("S", idx)
            alias_map[st] = alias
            lines.append(f'    state "{st}" as {alias}')
        if nodes:
            lines.append(f"    [*] --> {alias_map[nodes[0]]}")
        if edges:
            for e in edges:
                src = alias_map.get(str(e.get("from", "")), str(e.get("from", "")))
                dst = alias_map.get(str(e.get("to", "")), str(e.get("to", "")))
                lbl = str(e.get("label", "")).strip()
                if lbl:
                    lines.append(f"    {src} --> {dst}: {lbl}")
                else:
                    lines.append(f"    {src} --> {dst}")
        elif len(nodes) >= 2:
            for i in range(len(nodes) - 1):
                lines.append(f"    {alias_map[nodes[i]]} --> {alias_map[nodes[i + 1]]}")
        return "\n".join(lines) + "\n"

    if m_type == "timeline":
        if fig.get("title"):
            lines.append(f"    title {fig['title']}")
        events = fig.get("events") or nodes
        for idx, ev in enumerate(events, start=1):
            if isinstance(ev, dict):
                period = ev.get("period") or f"Stage {idx}"
                desc = ev.get("event") or ev.get("label") or ""
                lines.append(f"    {period} : {desc}")
            else:
                text = str(ev)
                if ":" in text:
                    lines.append(f"    {text}")
                else:
                    lines.append(f"    Stage {idx} : {text}")
        return "\n".join(lines) + "\n"

    # 默认 flowchart LR / TD
    alias_map = {}
    for idx, lbl in enumerate(nodes, start=1):
        alias = _safe_alias("N", idx)
        alias_map[lbl] = alias
        lines.append(f'    {alias}["{lbl}"]')
    for e in edges:
        src = alias_map.get(str(e.get("from", "")), str(e.get("from", "")))
        dst = alias_map.get(str(e.get("to", "")), str(e.get("to", "")))
        lbl = str(e.get("label", "")).strip()
        if lbl:
            lines.append(f"    {src} -->|{lbl}| {dst}")
        else:
            lines.append(f"    {src} --> {dst}")
    return "\n".join(lines) + "\n"


def compile_plan(plan: Any) -> Dict[str, Any]:
    if not isinstance(plan, dict):
        raise ValueError("顶层 JSON 必须为对象 (dict)。")

    lang_policy = plan.get("language_policy") or {}
    keep_terms = lang_policy.get("keep_english_terms") or []
    figures = plan.get("figures") or []

    # 仅在 L2 body_concept 的合法 AI 概念图中寻找 Style Anchor 母图
    anchor_id: Optional[str] = None
    for fig in figures:
        if not isinstance(fig, dict):
            continue
        if (
            fig.get("is_style_anchor")
            and str(fig.get("layer") or "body_concept") == "body_concept"
            and str(fig.get("style_id") or "") not in ("06-monochrome-mermaid-whiteboard", "empirical-screenshot")
        ):
            anchor_id = str(fig.get("id"))
            break

    compiled_items: List[Dict[str, Any]] = []
    for order, fig in enumerate(figures, start=1):
        if not isinstance(fig, dict):
            compiled_items.append(
                {
                    "order": order,
                    "id": f"fig_index_{order - 1}",
                    "layer": "unknown",
                    "track": "invalid",
                    "style_id": "",
                    "execution_mode": "skipped-invalid-style",
                    "reason": "figures 条目非 JSON 对象，已跳过。",
                }
            )
            continue

        fid = str(fig.get("id") or f"fig_{order:02d}")
        style_id = str(fig.get("style_id") or "")
        layer = str(fig.get("layer") or "body_concept")

        if style_id == "empirical-screenshot":
            compiled_items.append(
                {
                    "order": order,
                    "id": fid,
                    "layer": layer,
                    "track": "empirical_screenshot",
                    "style_id": style_id,
                    "section": fig.get("section", ""),
                    "title": fig.get("title", ""),
                    "execution_mode": "manual-capture",
                    "capture_guidelines": [
                        "使用真实运行界面原生截图，严禁 AI 伪造高仿真聊天/终端界面",
                        "裁掉无关浏览器书签栏、扩展图标与隐私信息",
                        "保留原生直角或 macOS 细投影窗口，不加厚重红框或花哨贴纸",
                    ],
                    "annotation_spec": fig.get("annotation_spec")
                    or {"highlight_boxes": 0, "box_color": "#00A2FF", "box_note": ""},
                    "caption": fig.get("caption", ""),
                }
            )
            continue

        if style_id == "06-monochrome-mermaid-whiteboard":
            mmd = build_mermaid_source(fig)
            compiled_items.append(
                {
                    "order": order,
                    "id": fid,
                    "layer": layer,
                    "track": "mermaid_whiteboard",
                    "style_id": style_id,
                    "section": fig.get("section", ""),
                    "title": fig.get("title", ""),
                    "execution_mode": "mermaid-whiteboard",
                    "target_tool": "lark-whiteboard / 飞书原生白板",
                    "mermaid_source": mmd,
                    "qa_checklist": [
                        "核对所有参与者均参与交互（无悬空泳道）",
                        "核对 par/and 块标签非空、长参数无难看断词",
                        "核对节点与角色命名与正文及主架构图 100% 字符一致",
                    ],
                    "caption": fig.get("caption", ""),
                }
            )
            continue

        # --force 下遇到未知 style_id，安全降级跳过而非抛 KeyError
        if style_id not in STYLES:
            compiled_items.append(
                {
                    "order": order,
                    "id": fid,
                    "layer": layer,
                    "track": str(fig.get("track") or "invalid"),
                    "style_id": style_id,
                    "section": fig.get("section", ""),
                    "title": fig.get("title", ""),
                    "execution_mode": "skipped-invalid-style",
                    "reason": f"未知 style_id '{style_id}'，已在 --force 模式下安全跳过。",
                }
            )
            continue

        spec = STYLES[style_id]
        s09_var = resolve_style_09_variant(fig) if style_id == "09-cinematic-and-hero-banners" else None
        active_use_case = s09_var["use_case"] if s09_var else spec["use_case"]
        active_asset_tpl = s09_var["asset_type_template"] if s09_var else spec["asset_type_template"]
        active_default_aspect = s09_var["default_aspect"] if s09_var else spec["default_aspect"]
        active_palette = s09_var["palette"] if s09_var else spec["palette"]
        active_style_prompt = s09_var["style_prompt"] if s09_var else spec["style_prompt"]
        active_ref_policy = s09_var["reference_policy"] if s09_var else spec["reference_policy"]
        active_constraints = list(s09_var["default_constraints"] if s09_var else spec["default_constraints"])

        aspect = str(fig.get("aspect_ratio") or active_default_aspect)
        is_anchor = bool(fig.get("is_style_anchor")) and layer == "body_concept"
        use_ref = bool(fig.get("uses_style_reference")) or (
            layer == "body_concept" and not is_anchor and anchor_id is not None
        )
        avoid_items = [str(x).strip() for x in (fig.get("avoid_from_previous") or []) if str(x).strip()]

        # 组装语言规范（Style 09 按 variant 隔离；Style 03 统一 2:3/3:4 vs 4:5 口径）
        if s09_var is not None:
            language_rule = s09_var["language_rule"]
        elif style_id in ("07-frosted-glass-3d-stack", "08-vintage-editorial-plate"):
            language_rule = "纯英文极简短词，零中文、零长句，所有术语拼写 100% 准确"
        elif style_id == "03-crayon-vertical-sketchnote" and not is_style03_bilingual(fig):
            language_rule = "纯英文极简短词（每框 1-4 词），零中文、零长句，所有术语拼写 100% 准确"
        else:
            terms_str = "、".join(keep_terms) if keep_terms else "核心技术术语"
            language_rule = f"中文为主；{terms_str} 等术语保留英文，不做中英对照"

        if avoid_items:
            active_constraints.append("严禁出现以下前序参考图道具：" + " / ".join(avoid_items))

        prompt_payload: Dict[str, Any] = {
            "use_case": active_use_case,
            "asset_type": active_asset_tpl.format(aspect_ratio=aspect),
            "aspect_ratio": aspect,
            "title": fig.get("title", ""),
        }
        if use_ref and anchor_id:
            prompt_payload["reference_image"] = f"[挂载已验收母图 {anchor_id}] {active_ref_policy}"

        # 透传全部风格专属内容字段（01–09 无一遗漏）
        for field_name in STYLE_PASSTHROUGH_FIELDS:
            val = fig.get(field_name)
            if val is not None and val != "" and val != []:
                prompt_payload[field_name] = val

        # 兼容 nodes → workflow 映射（当未显式提供 workflow 但有 nodes 时）
        if "workflow" not in prompt_payload and fig.get("nodes"):
            prompt_payload["workflow"] = fig["nodes"]
        # 兼容通用的 subject_and_props 别名
        if fig.get("subject_and_props"):
            target_scene_key = spec.get("primary_scene_field", "scene_and_subject")
            prompt_payload.setdefault(target_scene_key, fig["subject_and_props"])

        # 将 avoid_from_previous 同时注入主画面指令字段与显式数组字段
        if avoid_items:
            avoid_clause = "；不要复用" + "、".join(avoid_items)
            scene_key = spec.get("primary_scene_field", "scene_and_subject")
            if scene_key in prompt_payload and isinstance(prompt_payload[scene_key], str):
                if avoid_clause not in prompt_payload[scene_key]:
                    prompt_payload[scene_key] = prompt_payload[scene_key] + avoid_clause
            elif "left_illustration" in prompt_payload and isinstance(prompt_payload["left_illustration"], str):
                if avoid_clause not in prompt_payload["left_illustration"]:
                    prompt_payload["left_illustration"] = prompt_payload["left_illustration"] + avoid_clause
            prompt_payload["avoid_from_previous"] = avoid_items

        prompt_payload["palette"] = active_palette
        prompt_payload["style"] = active_style_prompt
        prompt_payload["language"] = language_rule
        prompt_payload["constraints"] = active_constraints

        if layer == "hero_banner":
            exec_mode = "hero-banner-isolated"
        elif is_anchor:
            exec_mode = "style-anchor-first-with-hitl"
        else:
            exec_mode = "sequential-one-by-one"

        compiled_items.append(
            {
                "order": order,
                "id": fid,
                "layer": layer,
                "track": fig.get("track") or ("ai_banner" if layer == "hero_banner" else "ai_concept"),
                "style_id": style_id,
                "style_card": spec["card"],
                "section": fig.get("section", ""),
                "is_style_anchor": is_anchor,
                "depends_on_anchor": anchor_id if (use_ref and anchor_id) else None,
                "execution_mode": exec_mode,
                "target_tool": "内置生图子代理（如 image-generator）或外部生图工具（GPT Images / Nano Banana / 即梦）",
                "prompt_json": prompt_payload,
                "qa_checklist": [
                    "QA-1/2 逐字核对汉字与英文拼写，无乱码、无重复介词",
                    "QA-3 核对未从母图泄漏前序道具，且图内无重复标注气泡",
                    "QA-4 逐节点核对有向边入度、出度与单向箭尖，无漏箭",
                    "QA-5 核对节点术语、数字、路径与正文最终稿 100% 一致",
                    "QA-6/7 核对无畸变商标、无平台水印、画幅与全篇母图一致",
                ],
                "caption": fig.get("caption", ""),
            }
        )

    return {
        "article_title": plan.get("article_title", ""),
        "primary_style_id": plan.get("primary_style_id", ""),
        "style_anchor_id": anchor_id,
        "total_figures": len(compiled_items),
        "items": compiled_items,
    }


# ---------------------------------------------------------------------------
# CLI 子命令实现
# ---------------------------------------------------------------------------


def _load_plan_json(plan_path: Path) -> Tuple[Optional[Any], Optional[str]]:
    if not plan_path.is_file():
        return None, f"找不到计划文件: {plan_path}"
    try:
        data = json.loads(plan_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return None, f"JSON 解析失败: {exc}"
    return data, None


def cmd_list_styles(args: argparse.Namespace) -> int:
    if args.json:
        out = [
            {
                "style_id": sid,
                "short_id": spec["short_id"],
                "name": spec["name"],
                "default_aspect": spec["default_aspect"],
                "aspect_ratios": spec["aspect_ratios"],
                "max_nodes": spec["max_nodes"],
                "recommended_for": spec["recommended_for"],
                "text_ceiling": spec["text_ceiling_desc"],
                "card": spec["card"],
            }
            for sid, spec in STYLES.items()
        ]
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0

    print("内置 9 大视觉风格体系（单篇正文概念图请仅锁定 1 套）：\n")
    for sid, spec in STYLES.items():
        print(f"[{spec['short_id']}] {sid}  ——  {spec['name']}")
        print(f"    画幅: {' / '.join(spec['aspect_ratios'])} (默认 {spec['default_aspect']}) | 节点上限: {spec['max_nodes']}")
        print(f"    适用: {spec['recommended_for']}")
        print(f"    文字: {spec['text_ceiling_desc']}")
        print(f"    档案: {spec['card']}\n")
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    plan_path = Path(args.plan_json)
    plan, err = _load_plan_json(plan_path)
    if err is not None:
        print(f"[ERROR] {err}", file=sys.stderr)
        return 2

    result = validate_plan(plan)
    if args.json:
        payload = {
            "ok": result.ok and (not args.strict or len(result.warnings) == 0),
            "error_count": len(result.errors),
            "warning_count": len(result.warnings),
            "issues": [i.__dict__ for i in result.issues],
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"校验目标: {plan_path}")
        if isinstance(plan, dict):
            print(
                f"文章: {plan.get('article_title', '(未命名)')} | "
                f"锁定主力风格: {plan.get('primary_style_id', '(未设置)')} | "
                f"配图总数: {len(plan.get('figures') or [])}"
            )
        if not result.issues:
            print("\n[PASS] 全部视觉纪律校验通过，0 错误、0 警告！")
        else:
            print("")
            for item in result.issues:
                print(f"[{item.level:7s}] ({item.rule}) [{item.figure_id}] {item.message}")
            status = "PASS (含警告)" if result.ok else "FAIL"
            print(f"\n结果: {status} — {len(result.errors)} 错误, {len(result.warnings)} 警告")

    if not result.ok:
        return 1
    if args.strict and result.warnings:
        return 1
    return 0


def cmd_compile(args: argparse.Namespace) -> int:
    plan_path = Path(args.plan_json)
    plan, err = _load_plan_json(plan_path)
    if err is not None:
        print(f"[ERROR] {err}", file=sys.stderr)
        return 2

    if not isinstance(plan, dict):
        print("[ERROR] 顶层 JSON 必须为对象 (dict)，不能是数组或标量。", file=sys.stderr)
        return 2

    validation = validate_plan(plan)
    if not validation.ok and not args.force:
        print("[ERROR] 分镜计划未通过校验，拒绝编译（修复后重试，或加 --force 跳过）：", file=sys.stderr)
        for v_err in validation.errors:
            print(f"  - [{v_err.rule}] [{v_err.figure_id}] {v_err.message}", file=sys.stderr)
        return 1

    compiled = compile_plan(plan)

    if args.out_dir:
        out_dir = Path(args.out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        manifest_path = out_dir / "compiled_manifest.json"
        manifest_path.write_text(json.dumps(compiled, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        exec_lines = [
            f"# 配图生产执行单：{compiled['article_title']}",
            "",
            f"- **锁定主力风格**：`{compiled['primary_style_id']}`",
            f"- **Style Anchor 母图**：`{compiled['style_anchor_id'] or '无'}`",
            f"- **总计素材**：{compiled['total_figures']} 项",
            "",
            "> **执行纪律**：先出 Style Anchor 母图并肉眼验收通过后，再按序**逐张生成**后续 AI 图（绝不批量齐发）；Mermaid 源码直接交付白板渲染。",
            "",
            "| 顺序 | 图号 | 视觉层 | 风格 ID | 执行模式 | 输出文件 |",
            "| :-: | :--- | :---: | :--- | :--- | :--- |",
        ]

        written_files = [str(manifest_path)]
        for item in compiled["items"]:
            fid = item["id"]
            mode = item["execution_mode"]
            if mode == "mermaid-whiteboard":
                mmd_path = out_dir / f"{item['order']:02d}_{fid}.mmd"
                mmd_path.write_text(item["mermaid_source"], encoding="utf-8")
                written_files.append(str(mmd_path))
                out_file = mmd_path.name
            elif mode == "manual-capture":
                spec_path = out_dir / f"{item['order']:02d}_{fid}.capture.json"
                spec_path.write_text(json.dumps(item, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                written_files.append(str(spec_path))
                out_file = spec_path.name
            elif mode == "skipped-invalid-style":
                skip_path = out_dir / f"{item['order']:02d}_{fid}.skipped.json"
                skip_path.write_text(json.dumps(item, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                written_files.append(str(skip_path))
                out_file = skip_path.name
            else:
                p_path = out_dir / f"{item['order']:02d}_{fid}.prompt.json"
                p_path.write_text(json.dumps(item["prompt_json"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                written_files.append(str(p_path))
                out_file = p_path.name
            exec_lines.append(
                f"| {item['order']:02d} | `{fid}` | `{item['layer']}` | `{item['style_id']}` | `{mode}` | `{out_file}` |"
            )

        order_path = out_dir / "README_execution_order.md"
        order_path.write_text("\n".join(exec_lines) + "\n", encoding="utf-8")
        written_files.append(str(order_path))

        print(f"[OK] 编译完成！共输出 {len(written_files)} 个文件至 {out_dir}:")
        for f in written_files:
            print(f"  - {f}")
        if validation.warnings:
            print(f"\n[NOTE] 存在 {len(validation.warnings)} 条警告，出图前请留意：")
            for w in validation.warnings:
                print(f"  - [{w.rule}] [{w.figure_id}] {w.message}")
        return 0

    print(json.dumps(compiled, ensure_ascii=False, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="visual_plan.py",
        description="article-visual-system 确定性配图校验与 Prompt/Mermaid 编译 CLI（运行 `<子命令> --help` 查看详细参数）。",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_list = sub.add_parser(
        "list-styles",
        help="列出 9 套内置风格 ID、画幅、推荐场景与文字上限",
        description="输出全部 9 套内置风格的选型参数与档案卡路径，供 Step 2 选型使用。",
    )
    p_list.add_argument("--json", action="store_true", help="以 JSON 格式输出风格目录")
    p_list.set_defaults(func=cmd_list_styles)

    p_val = sub.add_parser(
        "validate",
        help="确定性校验整篇文章配图计划 JSON 的全部硬性视觉纪律",
        description=(
            "执行确定性校验：① 单篇正文概念图锁定唯一主力风格且三层/轨道一致；② 画幅合法且单图节点不超上限；"
            "③ 多方时序/状态机强制走 06 Mermaid 轨；④ 续图必须填写 avoid_from_previous 反道具复读且母图归属 L2；"
            "⑤ 极简竖版/终端卡/等轴测/纯英文风格文字量与乱码风险检测。"
        ),
    )
    p_val.add_argument("plan_json", help="配图分镜计划 JSON 文件路径")
    p_val.add_argument("--strict", action="store_true", help="严格模式：将 WARNING 也视为失败退出码 1")
    p_val.add_argument("--json", action="store_true", help="以 JSON 格式输出校验报告")
    p_val.set_defaults(func=cmd_validate)

    p_comp = sub.add_parser(
        "compile",
        help="注入风格 DNA、色板、专属内容字段与反道具复读约束，编译结构化生图 Prompt 与 Mermaid 源码",
        description=(
            "先执行 validate 校验，再按 style_id / variant 为每张 AI 图注入精确色板、画幅、母图参考策略、"
            "专属内容字段与反道具复读负向词，为 06 白板图注入统一主题合法 Mermaid 源码。"
        ),
    )
    p_comp.add_argument("plan_json", help="配图分镜计划 JSON 文件路径")
    p_comp.add_argument("--out-dir", help="输出目录（写入逐图 .prompt.json / .mmd / 执行单；不填则输出完整 JSON 到 stdout）")
    p_comp.add_argument("--force", action="store_true", help="即使存在校验错误也强制编译（不推荐）")
    p_comp.set_defaults(func=cmd_compile)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
