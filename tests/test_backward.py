"""反向推理机单元测试（5.3.3 verify / diagnose）。"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from backward import diagnose
from knowledge_base import KnowledgeBase
from working_memory import WorkingMemory


class TestBackwardInference(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.kb = KnowledgeBase(Path(self.tmpdir.name) / "test_kb.db")
        self.kb.init_if_needed()
        self.rules = self.kb.load_rules()

    def tearDown(self) -> None:
        self.tmpdir.cleanup()

    def test_diagnose_tiger_and_no_duplicate_ask(self) -> None:
        """预设虎的证据集合 {F1, F3, F12, F15}，确认返回 H2 且同一事实最多询问一次。"""
        truths = {"F1", "F3", "F12", "F15"}
        ask_counts: dict[str, int] = {}

        def mock_ask(code: str) -> bool:
            ask_counts[code] = ask_counts.get(code, 0) + 1
            return code in truths

        wm = WorkingMemory()
        logs: list[str] = []
        result = diagnose(None, self.rules, wm, ask=mock_ask, out=logs.append, kb=self.kb)

        self.assertEqual(result, "H2")
        self.assertTrue(any("HYPOTHESES H2(虎) IS TRUE" in line for line in logs))
        for code, cnt in ask_counts.items():
            self.assertEqual(cnt, 1, msg=f"事实 {code} 被重复询问了 {cnt} 次")
        # 验证 H1 时被否定的 F13 应当留在 asked 表中，后续验证 H3 时不会再问
        self.assertIn("F13", wm.asked)

    def test_diagnose_all_false(self) -> None:
        """所有证据均回答否时返回 None，并输出 NO HYPOTHESES CAN BE CONFIRMED。"""
        wm = WorkingMemory()
        logs: list[str] = []
        result = diagnose(
            None, self.rules, wm, ask=lambda _: False, out=logs.append, kb=self.kb
        )

        self.assertIsNone(result)
        self.assertIn("NO HYPOTHESES CAN BE CONFIRMED", logs)


if __name__ == "__main__":
    unittest.main()
