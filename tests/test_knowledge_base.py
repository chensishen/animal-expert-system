"""知识库管理单元测试：SQLite 初始化、增删改、合法性校验、恢复默认。"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from forward import deduce, remember
from knowledge_base import KnowledgeBase
from seed_data import RULES
from working_memory import WorkingMemory


class TestKnowledgeBase(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.kb = KnowledgeBase(Path(self.tmpdir.name) / "test_kb.db")
        self.kb.init_if_needed()

    def tearDown(self) -> None:
        self.tmpdir.cleanup()

    def test_initial_seed_matches_example_2_7(self) -> None:
        rules = self.kb.load_rules()
        self.assertEqual(len(rules), 15)
        self.assertEqual([(r.name, r.ifs, r.thens) for r in rules], RULES)
        self.assertEqual(len(self.kb.list_facts()), 31)

    def test_add_update_delete_rule_and_add_fact(self) -> None:
        # 扩充识别“牛”：新增 F21(有角) 与 H8(牛)，并添加规则 R16: M3 & F21 -> H8
        f21 = self.kb.add_fact("有角", "F", "animal has horns")
        h8 = self.kb.add_fact("牛", "H", "animal is cow")
        self.assertEqual(f21, "F21")
        self.assertEqual(h8, "H8")

        r16 = self.kb.add_rule(["M3", f21], [h8])
        self.assertEqual(r16, "R16")
        self.assertEqual(len(self.kb.load_rules()), 16)

        # 用新规则完成正向推理
        wm = WorkingMemory()
        for code in ("F1", "F7", f21):
            remember(code, wm)
        self.assertTrue(deduce(self.kb.load_rules(), wm, out=lambda _: None, kb=self.kb))
        self.assertEqual(wm.facts[0], h8)

        # 修改 R16 优先级到第 1 位并更换前件为 M3 & F8
        self.kb.update_rule(r16, ["M3", "F8"], [h8], position=1)
        rules_after_update = self.kb.load_rules()
        self.assertEqual(rules_after_update[0].name, r16)
        self.assertEqual(rules_after_update[0].ifs, ["M3", "F8"])

        # 删除中间规则后 seq 保持 1..n 连续
        self.kb.delete_rule("R5")
        seqs = [r.seq for r in self.kb.load_rules()]
        self.assertEqual(seqs, list(range(1, len(seqs) + 1)))

        # 被规则引用的事实不允许删除
        with self.assertRaises(ValueError):
            self.kb.delete_fact(h8)

        # 删除 R16 后可删除 H8 和 F21
        self.kb.delete_rule(r16)
        self.kb.delete_fact(h8)
        self.kb.delete_fact(f21)

    def test_validation_rejections(self) -> None:
        with self.assertRaises(ValueError):
            self.kb.add_rule([], ["M1"])  # 空前件
        with self.assertRaises(ValueError):
            self.kb.add_rule(["F1"], [])  # 空后件
        with self.assertRaises(ValueError):
            self.kb.add_rule(["F999"], ["M1"])  # 未知编码
        with self.assertRaises(ValueError):
            self.kb.add_rule(["F1", "F1"], ["M1"])  # 重复编码
        with self.assertRaises(ValueError):
            self.kb.add_rule(["M1"], ["M1"])  # 自环/结论出现在前件
        with self.assertRaises(ValueError):
            self.kb.add_rule(["M1"], ["F2"])  # F 类事实作为后件
        with self.assertRaises(ValueError):
            self.kb.add_rule(["F1"], ["M1"])  # 与 R1 完全重复

        # 形成环路：已有 R7(M1, F7 -> M3)，尝试添加 M3 -> M1 应被拒绝
        with self.assertRaises(ValueError):
            self.kb.add_rule(["M3"], ["M1"])

    def test_reset_to_default(self) -> None:
        self.kb.delete_rule("R1")
        self.kb.add_fact("有角", "F")
        self.kb.reset_to_default()
        rules = self.kb.load_rules()
        self.assertEqual(len(rules), 15)
        self.assertEqual([(r.name, r.ifs, r.thens) for r in rules], RULES)
        self.assertEqual(len(self.kb.list_facts()), 31)


if __name__ == "__main__":
    unittest.main()
