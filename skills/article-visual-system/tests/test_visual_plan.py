#!/usr/bin/env python3
"""article-visual-system 纯标准库回归测试套件（零第三方依赖）。"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = SKILL_ROOT / "scripts"
CLI_PATH = SCRIPTS_DIR / "visual_plan.py"
TEMPLATE_PLAN = SKILL_ROOT / "templates" / "visual-plan-template.json"

sys.path.insert(0, str(SCRIPTS_DIR))
import visual_plan as vp  # noqa: E402


class TestVisualPlanCLI(unittest.TestCase):
    def _run_cli(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(CLI_PATH), *args],
            capture_output=True,
            text=True,
            check=False,
        )

    def test_list_styles_json_returns_all_9_styles(self) -> None:
        proc = self._run_cli("list-styles", "--json")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        styles = json.loads(proc.stdout)
        self.assertEqual(len(styles), 9)
        ids = [s["style_id"] for s in styles]
        self.assertEqual(ids[0], "01-warm-doodle-infographic")
        self.assertEqual(ids[-1], "09-cinematic-and-hero-banners")

    def test_official_template_passes_strict_validate_and_compiles(self) -> None:
        val = self._run_cli("validate", str(TEMPLATE_PLAN), "--strict", "--json")
        self.assertEqual(val.returncode, 0, val.stdout + val.stderr)
        report = json.loads(val.stdout)
        self.assertTrue(report["ok"])
        self.assertEqual(report["error_count"], 0)
        self.assertEqual(report["warning_count"], 0)

        with tempfile.TemporaryDirectory() as tmpdir:
            comp = self._run_cli("compile", str(TEMPLATE_PLAN), "--out-dir", tmpdir)
            self.assertEqual(comp.returncode, 0, comp.stdout + comp.stderr)
            out_dir = Path(tmpdir)
            manifest = json.loads((out_dir / "compiled_manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["style_anchor_id"], "fig_01_arch_map")
            self.assertEqual(manifest["total_figures"], 7)

            # 验证 01_fig_00_hero.prompt.json (9B cyber_ip_theme) 严格隔离，未混入 9A / 9C
            hero = json.loads((out_dir / "01_fig_00_hero.prompt.json").read_text(encoding="utf-8"))
            self.assertEqual(hero["use_case"], "cyber-ip-hero-banner")
            self.assertIn("#070D19", hero["palette"].values())
            self.assertNotIn("#F8F6FF", hero["palette"].values())
            self.assertNotIn("#E8CFA6", hero["palette"].values())
            self.assertNotIn("羊毛毡", hero["style"])
            self.assertNotIn("35mm", hero["style"])
            self.assertIn("画面外零广告叠字", hero["language"])

            # 验证续图自动挂载母图并注入反道具复读
            fig2 = json.loads((out_dir / "03_fig_02_pipeline_loop.prompt.json").read_text(encoding="utf-8"))
            self.assertIn("fig_01_arch_map", fig2["reference_image"])
            self.assertIn("不要复用放大镜人物、拼图块", fig2["left_illustration"])
            self.assertEqual(fig2["avoid_from_previous"], ["放大镜人物", "拼图块"])

            # 验证白板 .mmd 合法输出
            seq_mmd = (out_dir / "04_wb_03_exec_sequence.mmd").read_text(encoding="utf-8")
            self.assertIn("sequenceDiagram", seq_mmd)
            self.assertIn("participant H as TaskFlow Host", seq_mmd)

    def test_style_specific_fields_passthrough_all_styles(self) -> None:
        # 覆盖 Style 02 / 04 / 05 / 07 / 08 / 09 全部专属内容字段透传与文本/节点统计
        plan_08 = {
            "article_title": "Style 08 透传测试",
            "primary_style_id": "08-vintage-editorial-plate",
            "figures": [
                {
                    "id": "plate_01",
                    "layer": "body_concept",
                    "style_id": "08-vintage-editorial-plate",
                    "is_style_anchor": True,
                    "aspect_ratio": "16:9",
                    "diagram_type": "physical_metaphor",
                    "title": "Runtime Motherboard",
                    "physical_metaphor": "对称放射式计算机主板，中央灰青 CPU 芯片连向五大外设",
                    "callouts": [
                        {"heading_upper": "STATE & CACHE", "subtext": "indexes, buffers, snapshots"},
                        {"heading_upper": "CONTROL", "subtext": "quotas, retries, backpressure"},
                        {"heading_upper": "ACTION", "subtext": "workers, rpc, connectors"},
                    ],
                    "bottom_serif_italic_thesis": "The kernel is one chip on the board.",
                }
            ],
        }
        v_res = vp.validate_plan(plan_08)
        self.assertTrue(v_res.ok, v_res.issues)
        self.assertEqual(len(v_res.warnings), 0, v_res.issues)
        compiled_08 = vp.compile_plan(plan_08)["items"][0]["prompt_json"]
        self.assertEqual(compiled_08["physical_metaphor"], plan_08["figures"][0]["physical_metaphor"])
        self.assertEqual(len(compiled_08["callouts"]), 3)
        self.assertEqual(compiled_08["bottom_serif_italic_thesis"], "The kernel is one chip on the board.")

        # Style 02 / 04 / 05 / 07 分别验证专属字段透传
        for style_id, extra in [
            (
                "02-paper-dark-terminal-pixel",
                {
                    "series_badge": "✳ SYSTEMS 101",
                    "mascot_action": "像素橘色小人手举金色硬币",
                    "terminal_command": "> /run",
                    "terminal_diagram": {"nodes": ["目标", "执行", "验收?", "交付 Ship"]},
                },
            ),
            (
                "04-warm-watercolor-flowchart",
                {
                    "variant": "system_overview_5zone",
                    "zones": [{"name": "Gateway", "badge": "Logical layer", "items": ["Inbox", "Outbox"]}],
                    "bottom_legend_bar": "Solid: calls | Dashed: events | Dotted: data",
                },
            ),
            (
                "05-cleanline-isometric-metaphor",
                {
                    "metaphor_scene": "等轴测剖面小餐厅，前厅顾客看薄菜单、后厨翻厚菜谱",
                    "mapped_callouts": [{"object": "薄菜单", "label": "route metadata"}],
                },
            ),
            (
                "07-frosted-glass-3d-stack",
                {
                    "layers_top_to_bottom": [
                        {"name": "Extension Layer", "modules": ["Hooks", "Plugins"]},
                        {"name": "Core Runtime", "is_hero": True},
                    ],
                },
            ),
        ]:
            p = {
                "article_title": f"Test {style_id}",
                "primary_style_id": style_id,
                "figures": [
                    {
                        "id": "f1",
                        "layer": "body_concept",
                        "style_id": style_id,
                        "is_style_anchor": True,
                        "title": "Test Card",
                        **extra,
                    }
                ],
            }
            vr = vp.validate_plan(p)
            self.assertTrue(vr.ok, f"{style_id} failed: {vr.issues}")
            pj = vp.compile_plan(p)["items"][0]["prompt_json"]
            for k in extra:
                self.assertIn(k, pj, f"{style_id} dropped field '{k}'")

    def test_style_09_three_variants_isolated(self) -> None:
        variants_data = [
            (
                "cinematic_editorial",
                "16:9",
                "cinematic-editorial-photo",
                "#E8CFA6",
                "画面外零叠字",
                {"era_and_color_grade": "复古暖金胶片", "subject_and_action": "研发团队围桌讨论架构草图", "story_props": ["架构白板"]},
            ),
            (
                "cyber_ip_theme",
                "21:9",
                "cyber-ip-hero-banner",
                "#070D19",
                "画面外零广告叠字",
                {"subject_and_action": "赛博工程师调试分布式节点机柜"},
            ),
            (
                "plush_series_banner",
                "3:1",
                "plush-series-banner",
                "#F8F6FF",
                "中英简短手写标签",
                {"plush_lineup": ["QueueBot", "CacheBear", "MeshFox"], "top_right_checklist": ["高可用容错", "状态持久化"]},
            ),
        ]
        for variant, aspect, expected_uc, expected_hex, expected_lang, extra in variants_data:
            p = {
                "article_title": "Variant Test",
                "primary_style_id": "06-monochrome-mermaid-whiteboard",
                "figures": [
                    {
                        "id": f"hero_{variant}",
                        "layer": "hero_banner",
                        "style_id": "09-cinematic-and-hero-banners",
                        "variant": variant,
                        "aspect_ratio": aspect,
                        "title": "Hero",
                        **extra,
                    }
                ],
            }
            vr = vp.validate_plan(p)
            self.assertTrue(vr.ok, f"{variant}: {vr.issues}")
            pj = vp.compile_plan(p)["items"][0]["prompt_json"]
            self.assertEqual(pj["use_case"], expected_uc)
            self.assertIn(expected_hex, pj["palette"].values())
            self.assertIn(expected_lang, pj["language"])
            for k in extra:
                self.assertIn(k, pj)

    def test_mermaid_fallback_scaffolding_valid_syntax_for_all_types(self) -> None:
        # 1. sequenceDiagram without mermaid_body -> must emit participant & ->>, NOT flowchart N1[...]
        seq_mmd = vp.build_mermaid_source(
            {
                "mermaid_type": "sequenceDiagram",
                "participants": ["Client", "Gateway", "Engine"],
                "edges": [
                    {"from": "Client", "to": "Gateway", "label": "request"},
                    {"from": "Gateway", "to": "Engine", "label": "dispatch"},
                ],
            }
        )
        self.assertIn("sequenceDiagram", seq_mmd)
        self.assertIn("participant P1 as Client", seq_mmd)
        self.assertIn("P1->>P2: request", seq_mmd)
        self.assertNotIn('N1["', seq_mmd)
        self.assertNotIn("-->|", seq_mmd)

        # 2. stateDiagram-v2 without mermaid_body -> must emit state & -->, NOT flowchart N1[...]
        st_mmd = vp.build_mermaid_source(
            {
                "mermaid_type": "stateDiagram-v2",
                "nodes": ["Running", "Idle"],
                "edges": [{"from": "Running", "to": "Idle", "label": "finish"}],
            }
        )
        self.assertIn("stateDiagram-v2", st_mmd)
        self.assertIn('state "Running" as S1', st_mmd)
        self.assertIn("[*] --> S1", st_mmd)
        self.assertIn("S1 --> S2: finish", st_mmd)
        self.assertNotIn('N1["', st_mmd)

        # 3. timeline without mermaid_body
        tl_mmd = vp.build_mermaid_source(
            {
                "mermaid_type": "timeline",
                "title": "Evolution",
                "nodes": ["2022 : Monolith", "2026 : Modular Runtime"],
            }
        )
        self.assertIn("timeline", tl_mmd)
        self.assertIn("title Evolution", tl_mmd)
        self.assertIn("2022 : Monolith", tl_mmd)

        # 4. flowchart LR without mermaid_body
        fl_mmd = vp.build_mermaid_source(
            {
                "mermaid_type": "flowchart LR",
                "nodes": ["Input", "Output"],
                "edges": [{"from": "Input", "to": "Output", "label": "run"}],
            }
        )
        self.assertIn("flowchart LR", fl_mmd)
        self.assertIn('N1["Input"]', fl_mmd)
        self.assertIn("N1 -->|run| N2", fl_mmd)

    def test_root_json_array_and_force_invalid_style_do_not_crash(self) -> None:
        # 根数组防崩溃
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tf:
            tf.write("[]")
            arr_path = Path(tf.name)
        try:
            v_proc = self._run_cli("validate", str(arr_path), "--json")
            self.assertEqual(v_proc.returncode, 1)
            rep = json.loads(v_proc.stdout)
            self.assertEqual(rep["issues"][0]["rule"], "R0-INVALID-ROOT")

            c_proc = self._run_cli("compile", str(arr_path))
            self.assertEqual(c_proc.returncode, 2)
            self.assertIn("dict", c_proc.stderr)
        finally:
            arr_path.unlink(missing_ok=True)

        # --force 遇非法 style_id 与错配 track 不崩溃
        broken = {
            "article_title": "Force Test",
            "primary_style_id": "01-warm-doodle-infographic",
            "figures": [
                {"id": "bad1", "layer": "body_concept", "style_id": "99-nonexistent", "title": "Oops"},
                {
                    "id": "bad2",
                    "layer": "body_concept",
                    "track": "mermaid_whiteboard",
                    "style_id": "01-warm-doodle-infographic",
                    "title": "Track Mismatch",
                },
            ],
        }
        with tempfile.TemporaryDirectory() as tmpdir:
            bp = Path(tmpdir) / "broken.json"
            bp.write_text(json.dumps(broken, ensure_ascii=False), encoding="utf-8")
            out_dir = Path(tmpdir) / "out"
            c_proc = self._run_cli("compile", str(bp), "--force", "--out-dir", str(out_dir))
            self.assertEqual(c_proc.returncode, 0, c_proc.stdout + c_proc.stderr)
            self.assertTrue((out_dir / "01_bad1.skipped.json").is_file())
            self.assertTrue((out_dir / "02_bad2.prompt.json").is_file())

    def test_style03_3x4_bilingual_parity_and_validation_rules(self) -> None:
        # Style 03 3:4 双语模式 validate 与 compile 口径 100% 一致
        plan_3x4 = {
            "article_title": "3:4 双语一致性测试",
            "primary_style_id": "03-crayon-vertical-sketchnote",
            "figures": [
                {
                    "id": "v1",
                    "layer": "body_concept",
                    "style_id": "03-crayon-vertical-sketchnote",
                    "is_style_anchor": True,
                    "aspect_ratio": "3:4",
                    "title": "三件套合龙架构",
                    "nodes": ["Engine", "Store", "Panel"],
                }
            ],
        }
        vr = vp.validate_plan(plan_3x4)
        self.assertTrue(vr.ok, vr.issues)
        self.assertEqual(len(vr.warnings), 0, vr.issues)
        pj = vp.compile_plan(plan_3x4)["items"][0]["prompt_json"]
        self.assertIn("中文为主", pj["language"])

        # 全面拦截所有违规码
        bad_all = {
            "article_title": "全规则拦截测试",
            "primary_style_id": "01-warm-doodle-infographic",
            "figures": [
                {
                    "id": "hero_anchor_illegal",
                    "layer": "hero_banner",
                    "style_id": "09-cinematic-and-hero-banners",
                    "variant": "unknown_variant",
                    "is_style_anchor": True,
                    "aspect_ratio": "1:99",
                    "title": "Bad Hero",
                },
                {
                    "id": "f1",
                    "layer": "body_concept",
                    "style_id": "01-warm-doodle-infographic",
                    "is_style_anchor": True,
                    "aspect_ratio": "4:3",
                    "nodes": ["1", "2", "3", "4", "5", "6", "7", "8", "9"],
                },
                {
                    "id": "f2",
                    "layer": "body_concept",
                    "track": "mermaid_whiteboard",
                    "style_id": "05-cleanline-isometric-metaphor",
                    "diagram_type": "sequence",
                    "participants": ["A", "B", "C"],
                    "nodes": ["X", "Y"],
                },
                {
                    "id": "f3_glass_edges",
                    "layer": "body_concept",
                    "style_id": "07-frosted-glass-3d-stack",
                    "is_series_overview_reuse": True,
                    "layers_top_to_bottom": [{"name": "Layer 1"}],
                    "edges": [{"from": "A", "to": "B"}],
                },
                {
                    "id": "f4_proto_bad_style",
                    "layer": "protocol_whiteboard",
                    "style_id": "01-warm-doodle-infographic",
                    "title": "Wrong Layer Style",
                },
                {
                    "id": "wb_dangling",
                    "layer": "protocol_whiteboard",
                    "track": "mermaid_whiteboard",
                    "style_id": "06-monochrome-mermaid-whiteboard",
                    "diagram_type": "sequence",
                    "mermaid_type": "sequenceDiagram",
                    "mermaid_body": [
                        "participant Ghost as 悬空泳道",
                        "participant A as Client",
                        "participant B as Worker",
                        "A->>B: call",
                    ],
                },
            ],
        }
        vr_bad = vp.validate_plan(bad_all)
        self.assertFalse(vr_bad.ok)
        rules = {i.rule for i in vr_bad.issues}
        expected_rules = {
            "R0-INVALID-STYLE09-VARIANT",
            "R4-INVALID-ANCHOR-LAYER",
            "R2-INVALID-ASPECT-RATIO",
            "R2-MAX-NODES-EXCEEDED",
            "R1-SINGLE-STYLE-LOCK",
            "R1-TRACK-STYLE-MISMATCH",
            "R1-LAYER-STYLE-MISMATCH",
            "R3-MUST-USE-MERMAID",
            "R4-MISSING-AVOID-FROM-PREVIOUS",
            "R2-STYLE07-FORBIDS-EDGES",
            "R3-MERMAID-DANGLING-LANE",
        }
        self.assertTrue(expected_rules.issubset(rules), f"Missing rules: {expected_rules - rules}")


if __name__ == "__main__":
    unittest.main()
