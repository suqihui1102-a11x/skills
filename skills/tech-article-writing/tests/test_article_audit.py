#!/usr/bin/env python3
"""纯标准库回归测试：覆盖 scripts/article_audit.py 核心逻辑与边界用例。"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = SKILL_ROOT / "scripts" / "article_audit.py"
sys.path.insert(0, str(SKILL_ROOT / "scripts"))

import article_audit as aa  # noqa: E402


def run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT_PATH), *args],
        capture_output=True,
        text=True,
        check=False,
    )


class TestArticleAudit(unittest.TestCase):
    def test_empty_file_fails_p0_with_exit_code_1(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "empty.md"
            p.write_text("", encoding="utf-8")
            proc = run_cli("audit", str(p), "--json")
            self.assertEqual(proc.returncode, 1)
            data = json.loads(proc.stdout)
            self.assertEqual(data["summary"]["status"], "FAIL_P0")
            self.assertGreaterEqual(data["summary"]["p0"], 1)

    def test_missing_file_returns_exit_code_2(self) -> None:
        proc = run_cli("audit", "/tmp/definitely_nonexistent_article_audit_test.md")
        self.assertEqual(proc.returncode, 2)

    def test_leading_hr_without_closing_does_not_swallow_body(self) -> None:
        md = (
            "---\n"
            "# 标题一\n\n"
            "## 第一章\n\n"
            "这里是正常正文内容，包含**核心判断**，绝对不能被当成 YAML 吞掉。\n\n"
            "## 第二章\n\n"
            "第二章正文同样完整保留，包含**另一个结论**。\n\n"
            "## 第三章\n\n"
            "第三章收尾说明。\n"
        )
        res = aa.analyze_document(md, archetype_id="hands-on-manual")
        self.assertGreater(res["metrics"]["total_cn_chars"], 40)
        self.assertEqual(res["metrics"]["headings"]["h2"], 3)

    def test_leading_hr_as_section_divider_does_not_swallow_opening(self) -> None:
        md = (
            "---\n"
            "# 浅谈测试\n\n"
            "## 第一章\n\n"
            "随着云计算技术的飞速发展，本文写一段明显命中的宏大套话。\n\n"
            "---\n\n"
            "## 第二章\n\n"
            "这里是第二章内容，包含**加粗锚点**。\n\n"
            "## 第三章\n\n"
            "第三章收尾。\n"
        )
        res = aa.analyze_document(md, archetype_id="hands-on-manual")
        self.assertEqual(res["metrics"]["headings"]["h2"], 3)
        self.assertGreaterEqual(res["metrics"]["hygiene"]["hollow_opening_hits"], 1)
        self.assertEqual(res["summary"]["status"], "FAIL_P0")

    def test_valid_yaml_frontmatter_is_cleanly_skipped(self) -> None:
        md = (
            "---\n"
            "title: 测试文章\n"
            "tags:\n"
            "  - cache\n"
            "  - storage\n"
            "---\n\n"
            "# 正文标题\n\n"
            "## 前言\n\n"
            "笔者在 2026 年 11 月实测了一套缓存淘汰策略，发现**命中率没有明显下降**。\n\n"
            "## 机制\n\n"
            "它不是原地修改磁盘页，而是通过追加逻辑标记延迟回收空间。\n\n"
            "## 结语\n\n"
            "以上结论以当前实测版本为边界。\n"
        )
        res = aa.analyze_document(md, archetype_id="hands-on-manual")
        self.assertEqual(res["metrics"]["headings"]["h1"], 1)
        self.assertEqual(res["metrics"]["headings"]["h2"], 3)
        self.assertEqual(res["summary"]["p0"], 0)

    def test_default_without_archetype_still_checks_visual_pacing(self) -> None:
        para = "这是一段用于测试无配图占位检查的标准技术段落，包含**核心加粗论断**，保证每段字数克制且符合日常技术长文的阅读呼吸节奏与结构要求。"
        sections = [f"## 第 {i} 章\n\n" + "\n\n".join([para] * 10) for i in range(1, 5)]
        md = "# 长文无图测试\n\n" + "\n\n---\n\n".join(sections)
        res = aa.analyze_document(md, archetype_id=None)
        self.assertGreaterEqual(res["metrics"]["total_cn_chars"], 2000)
        cats = [it["category"] for it in res["issues"] if it["severity"] == "P0"]
        self.assertIn("配图节奏", cats)

    def test_placeholder_variants_recognized(self) -> None:
        md = (
            "# 占位语法兼容测试\n\n"
            "## 一\n\n正文一。\n\n[配图占位: 概念图 | 承载论点: 解释分层 | 建议轨道: 主力概念图]\n\n"
            "## 二\n\n正文二。\n\n[配图占位]\n\n"
            "## 三\n\n正文三。\n\n[白板占位: 时序图 | 承载论点: 拆清四方异步边界]\n\n"
            "## 四\n\n正文四。\n\n[白板占位]\n"
        )
        res = aa.analyze_document(md, archetype_id="101-ladder")
        self.assertEqual(res["metrics"]["components"]["visuals_and_placeholders"], 4)

    def test_spacing_catches_left_side_year_and_exempts_legit_compounds(self) -> None:
        # 必须抓出「在2026年」左侧粘连与「用Redis缓存」双侧粘连
        self.assertTrue(aa.find_spacing_glitches("笔者在2026年做了实测。"))
        self.assertTrue(aa.find_spacing_glitches("用Redis缓存高频请求数据"))
        # 必须豁免合法复合词、行内代码与 URL
        self.assertEqual(
            aa.find_spacing_glitches(
                "第1章讲 3D 渲染服务 B端 客户，耗时 20ms，引用 `read_file` 与 https://example.com/a1 。"
            ),
            [],
        )

    def test_ai_slop_cli_returns_exit_code_1(self) -> None:
        slop = (
            "# 浅谈分布式架构的未来发展\n\n"
            "## 引言\n\n"
            "随着云计算与微服务技术的飞速发展，分布式系统正深刻重塑软件工程与企业办公。本文将带您深入解析。\n\n"
            "总而言之，这是一个前所未有的机遇。不难发现，微服务是一把双刃剑，痛点与机遇并存。我们可以通过这套架构赋能业务团队，打造生态闭环，在当今云原生时代抢占先机。为了让读者更全面地理解这一点，我们需要从最基础的服务注册开始讲起，然后再一步步过渡到配置中心、链路追踪、流量治理、异步消息、多活容灾、安全沙箱隔离、权限控制以及线上可观测性体系，每一个环节都至关重要且相互关联，任何一个环节出现短板都会直接影响整个系统在真实生产环境下的稳定性、可靠性、可扩展性与最终交付质量，因此架构师在规划初期就必须统筹兼顾所有维度，绝不能顾此失彼，否则后期重构成本将极其高昂，这也是为什么业内专家普遍认为顶层设计决定系统上限的根本原因所在。\n\n"
            "## 总结与展望\n\n"
            "综上所述，值得关注的是分布式技术仍在快速演进，让我们拭目以待！\n"
        )
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "slop.md"
            p.write_text(slop, encoding="utf-8")
            proc = run_cli("audit", str(p), "--archetype", "product-forensics", "--json")
            self.assertEqual(proc.returncode, 1)
            data = json.loads(proc.stdout)
            self.assertEqual(data["summary"]["status"], "FAIL_P0")
            self.assertGreaterEqual(data["summary"]["p0"], 4)

    def test_mechanism_deep_dive_fixture_passes_with_exit_code_0(self) -> None:
        fixture = (
            "# LSM-Tree 的延迟删除与空间放大账本\n\n"
            "## 前言\n\n"
            "笔者在 2026 年 11 月排查一套线上 KV 存储集群的磁盘告警时，撞见一个反直觉现象：业务每分钟都在批量删除过期明细，但磁盘占用却纹丝不动。\n\n"
            "更棘手的是，随着删除请求持续涌入，读链路的 P99 延迟反而比删除前高出近一倍。**数据确实删掉了，空间却没有立刻回收，查询反而变得更慢。**\n\n"
            "本文以开源引擎 `v2.4.1` 的实测数据与源码为边界，拆解三个工程问题：为什么删记录反而要先写盘、空间究竟卡在哪一层、线上该如何压住读放大。\n\n"
            "---\n\n"
            "## 破错觉：单次写入很便宜，累积扫描才贵\n\n"
            "站在单次请求的视角看，顺序追加一条删除标记确实比原地改写磁盘页快得多。这也是 LSM-Tree 能在高并发写入场景下保持稳定吞吐的根本原因。\n\n"
            "可一旦把观察尺度拉长到连续 50 万次范围查询，账本就完全反转了。大量尚未合并的删除标记堆积在顶层，**迫使每次范围扫描反复越过无效键**，把写优化的红利悄悄转嫁成读放大。\n\n"
            "[配图占位: 概念架构图 | 承载论点: 对比单次写入与范围扫描的成本尺度反转 | 建议轨道: 主力概念图]\n\n"
            "---\n\n"
            "## 核心机制：Tombstone 不是删数据，而是追加声明\n\n"
            "很多排查卡壳源于一个直觉误判：以为调用 `DELETE` 就会立刻抹掉旧页。在 LSM-Tree 里，**删除动作不是原地擦除，而是往 MemTable 追加一条带版本号的 Tombstone 标记**。\n\n"
            "它就像图书馆在借阅索引卡上盖一枚“已注销”印章，原书架上的书当下并不搬走，直到夜间 Compaction 合并层级时才真正腾出空位。这不意味着所有存储引擎都如此，区别在于 B+Tree 会原地修改叶子页。\n\n"
            "```python\n"
            "def delete_key(memtable, key, seq_no):\n"
            "    # 追加逻辑删除标记，不触碰底层只读 SSTable\n"
            "    memtable.put(key, value=None, kind='TOMBSTONE', seq=seq_no)\n"
            "```\n\n"
            "> 🎁 **你知道吗——为什么落到最底层才敢真正丢弃 Tombstone？**\n"
            "> 只要更深层级的 SSTable 里还可能存在同一个键的旧版本，上层合并时就必须把删除标记继续往下传递；一旦提前丢弃，旧值就会在下次查询中“复活”。因此空间释放天然滞后于删除请求。\n\n"
            "[白板占位: 时序图 | 承载论点: 展示 MemTable、L0 与 L2 在 Compaction 时的标记下推边界 | 建议轨道: Mermaid白板]\n\n"
            "---\n\n"
            "## 实测边界与压测复盘\n\n"
            "我们在单机 4 核 8G 测试环境实测了三组不同 Compaction 阈值；计时包含客户端解码开销，其中 2 次磁盘抖动样本单独记录未计入均值。以下分层总结属于逻辑归纳，不代表所有发行版实现完全一致。\n\n"
            "| 策略档位 | 删除后 10 分钟磁盘回收率 | 范围扫描 P99 延迟 | 后台写放大 |\n"
            "| :--- | :---: | :---: | :---: |\n"
            "| 默认保守档 | 12% | 84ms | 4.1x |\n"
            "| 定时触发档 | 68% | 31ms | 5.4x |\n"
            "| 范围删除档 | 89% | 19ms | 4.6x |\n\n"
            "---\n\n"
            "## 结语\n\n"
            "回到磁盘告警本身，治理这类问题的核心口诀只有六个字：**少碎片、早合并、控范围**。本文未覆盖跨机房多副本复制延迟，相关边界留待后续实测补充。\n"
        )
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "good_mechanism.md"
            p.write_text(fixture, encoding="utf-8")
            proc = run_cli("audit", str(p), "--archetype", "mechanism-deep-dive", "--json")
            self.assertEqual(proc.returncode, 0, msg=proc.stdout + proc.stderr)
            data = json.loads(proc.stdout)
            self.assertEqual(data["summary"]["status"], "PASS", msg=json.dumps(data, ensure_ascii=False))
            self.assertEqual(data["summary"]["p0"], 0)

    def test_archetypes_subcommand(self) -> None:
        proc = run_cli("archetypes", "--json")
        self.assertEqual(proc.returncode, 0)
        data = json.loads(proc.stdout)
        self.assertEqual(len(data), 6)
        self.assertIn("product-forensics", data)


if __name__ == "__main__":
    unittest.main()
