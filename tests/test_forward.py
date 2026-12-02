"""正向推理机单元测试（含教材例 5.6 精确复现及 7 种动物识别）。"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from forward import deduce, explain, recall, remember, step_forward, test_if, try_rule, use_then
from knowledge_base import KnowledgeBase, Rule
from working_memory import WorkingMemory


class TestForwardInference(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.kb = KnowledgeBase(Path(self.tmpdir.name) / "test_kb.db")
        self.kb.init_if_needed()
        self.rules = self.kb.load_rules()

    def tearDown(self) -> None:
        self.tmpdir.cleanup()

    def test_example_5_6_exact_reproduction(self) -> None:
        """例 5.6：依次 remember F1, F3, F12, F13 -> 顺序触发 R1, R5, R9，最终 facts 与书完全一致。"""
        wm = WorkingMemory()
        for code in ("F1", "F3", "F12", "F13"):
            remember(code, wm)

        self.assertEqual(wm.facts, ["F13", "F12", "F3", "F1"])

        logs: list[str] = []
        progressed = deduce(self.rules, wm, out=logs.append, kb=self.kb)

        self.assertTrue(progressed)
        self.assertEqual([r for r, _ in wm.trace], ["R1", "R5", "R9"])
        self.assertEqual(wm.facts, ["H1", "M2", "M1", "F13", "F12", "F3", "F1"])
        self.assertEqual(wm.facts[0], "H1")
        self.assertIn("R9", logs)
        self.assertIn("豹", explain(wm, self.kb))

    def test_all_seven_animals(self) -> None:
        """例 2.7 的 7 种动物在最少证据集合下均能正确识别。"""
        cases = [
            ("H1", "豹", ["F1", "F3", "F12", "F13"]),
            ("H2", "虎", ["F1", "F3", "F12", "F15"]),
            ("H3", "长颈鹿", ["F1", "F7", "F16", "F14", "F13"]),
            ("H4", "斑马", ["F1", "F7", "F15"]),
            ("H5", "鸵鸟", ["F9", "F17", "F16", "F14", "F18"]),
            ("H6", "企鹅", ["F9", "F17", "F19", "F18"]),
            ("H7", "信天翁", ["F9", "F20"]),
        ]
        for expected_code, expected_name, inputs in cases:
            with self.subTest(animal=expected_name):
                wm = WorkingMemory()
                for code in inputs:
                    remember(code, wm)
                self.assertTrue(deduce(self.rules, wm, out=lambda _: None, kb=self.kb))
                self.assertEqual(wm.facts[0], expected_code)
                self.assertIn(expected_name, explain(wm, self.kb))

    def test_partial_classification_only_mammal(self) -> None:
        """只提供 F1 时，仅推出中间分类 M1，不推出 H 类结论。"""
        wm = WorkingMemory()
        remember("F1", wm)
        self.assertTrue(deduce(self.rules, wm, out=lambda _: None, kb=self.kb))
        self.assertEqual(wm.facts, ["M1", "F1"])
        msg = explain(wm, self.kb)
        self.assertIn("哺乳动物", msg)
        self.assertIn("分类结果", msg)

    def test_no_applicable_rule(self) -> None:
        """仅提供 F7 时无可用规则，deduce 返回 False 且 facts 不变。"""
        wm = WorkingMemory()
        remember("F7", wm)
        self.assertFalse(deduce(self.rules, wm, out=lambda _: None, kb=self.kb))
        self.assertEqual(wm.facts, ["F7"])

    def test_core_primitives_semantics(self) -> None:
        """验证 recall/test_if/remember/use_then/try_rule/step_forward 返回值语义与教材一致。"""
        wm = WorkingMemory()
        self.assertIsNone(recall("F1", wm))
        self.assertEqual(remember("F1", wm), "F1")
        self.assertIsNone(remember("F1", wm))  # 重复添加返回 None
        self.assertEqual(recall("F1", wm), "F1")

        r1 = Rule(name="R1", ifs=["F1"], thens=["M1"], seq=1)
        self.assertTrue(test_if(r1, wm))
        self.assertTrue(use_then(r1, wm, out=lambda _: None, kb=self.kb))
        self.assertFalse(use_then(r1, wm, out=lambda _: None, kb=self.kb))  # 结论已在 facts 中
        self.assertFalse(try_rule(r1, wm, out=lambda _: None, kb=self.kb))

        # 冲突消解应选顺序靠前的可用规则
        wm2 = WorkingMemory()
        remember("F1", wm2)
        remember("F3", wm2)
        logs: list[str] = []
        self.assertTrue(step_forward(self.rules, wm2, out=logs.append, kb=self.kb))
        self.assertEqual(wm2.trace, [("R1", "M1")])


if __name__ == "__main__":
    unittest.main()
