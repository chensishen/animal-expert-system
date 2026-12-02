"""综合数据库（Working Memory）数据结构定义。"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from knowledge_base import KnowledgeBase


class WorkingMemory:
    """产生式系统的综合数据库，在单次推理会话期间驻留内存。

    属性：
        facts: 对应教材 LISP 表 `facts`，新事实通过头插法插入索引 0 处。
        asked: 对应教材 LISP 表 `asked`，记录反向推理中被用户否定的事实，避免重复询问。
        trace: 记录推理过程 `[(规则名, 推出的事实编码), ...]`，供解释器使用。
    """

    def __init__(self) -> None:
        self.facts: list[str] = []
        self.asked: list[str] = []
        self.trace: list[tuple[str, str]] = []

    def clear(self) -> None:
        """清空综合数据库，用于开始新的推理会话。"""
        self.facts.clear()
        self.asked.clear()
        self.trace.clear()

    def format(self, kb: KnowledgeBase | None = None) -> str:
        """以教材 LISP 表格式返回当前 facts，例如 `(H1 M2 M1 F13 F12 F3 F1)`。"""
        if kb is None:
            return "(" + " ".join(self.facts) + ")"
        items = [f"{code}({kb.fact_name(code)})" for code in self.facts]
        return "(" + " ".join(items) + ")"
