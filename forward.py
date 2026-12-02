"""正向推理机模块：按教材 5.3.2 节的 7 个 LISP 函数语义一一对应实现。"""

from __future__ import annotations

from typing import Callable

from knowledge_base import KnowledgeBase, Rule
from working_memory import WorkingMemory

OutputFn = Callable[[str], None]


def recall(fact: str, wm: WorkingMemory) -> str | None:
    """对应 `(recall fact)`：判断事实是否在 `facts` 中，若是则返回该事实，否则返回 `None`。"""
    return fact if fact in wm.facts else None


def test_if(rule: Rule, wm: WorkingMemory) -> bool:
    """对应 `(test-if rule)`：判断规则前件的全部条件是否都在 `facts` 中。"""
    for cond in rule.ifs:
        if recall(cond, wm) is None:
            return False
    return True


def remember(new: str, wm: WorkingMemory) -> str | None:
    """对应 `(remember new)`：若 `new` 已在 `facts` 中则返回 `None`；否则插入表头并返回 `new`。"""
    if new in wm.facts:
        return None
    wm.facts.insert(0, new)
    return new


def use_then(
    rule: Rule,
    wm: WorkingMemory,
    out: OutputFn = print,
    kb: KnowledgeBase | None = None,
) -> bool:
    """对应 `(use-then rule)`：将不在 `facts` 中的后件结论逐一加入表头并输出。"""
    success = False
    for conc in rule.thens:
        if remember(conc, wm) is not None:
            wm.trace.append((rule.name, conc))
            label = f"{conc}({kb.fact_name(conc)})" if kb else conc
            out(rule.name)
            out(f"DEDUCES {label}")
            success = True
    return success


def try_rule(
    rule: Rule,
    wm: WorkingMemory,
    out: OutputFn = print,
    kb: KnowledgeBase | None = None,
) -> bool:
    """对应 `(try-rule rule)`：检查前件全满足且后件能扩充 `facts` 时触发规则。

    注：教材 P113 原文将此处误印为 `(and (tesr-if rule) (use-then rule))`，本实现已更正为 `test_if`。
    """
    return test_if(rule, wm) and use_then(rule, wm, out=out, kb=kb)


def step_forward(
    rules: list[Rule],
    wm: WorkingMemory,
    out: OutputFn = print,
    kb: KnowledgeBase | None = None,
) -> bool:
    """对应 `(step-forward rules)`：按规则库顺序冲突消解，执行第一条可用规则。"""
    for rule in rules:
        if try_rule(rule, wm, out=out, kb=kb):
            out(f"facts = {wm.format()}")
            return True
    return False


def deduce(
    rules: list[Rule],
    wm: WorkingMemory,
    out: OutputFn = print,
    kb: KnowledgeBase | None = None,
) -> bool:
    """对应 `(deduce facts)`：循环执行 `step_forward` 直到无可用规则，返回是否发生过推进。

    注：教材 P114 原文将 `(setq progress t)` 误印为 `(steq progress t)`，本实现已更正。
    """
    progress = False
    while step_forward(rules, wm, out=out, kb=kb):
        progress = True
    return progress


def explain(wm: WorkingMemory, kb: KnowledgeBase) -> str:
    """解释推理结果：优先取 `facts` 最前面的 H 类最终结论，其次输出 M 类分类结论。"""
    kind_map = {f.code: f.kind for f in kb.list_facts()}
    h_facts = [c for c in wm.facts if kind_map.get(c) == "H"]
    m_facts = [c for c in wm.facts if kind_map.get(c) == "M"]

    lines: list[str] = []
    if wm.trace:
        steps = [
            f"{rule_name} -> {code}({kb.fact_name(code)})"
            for rule_name, code in wm.trace
        ]
        lines.append("推理过程：" + "；".join(steps))

    if h_facts:
        top = h_facts[0]
        lines.append(f"识别结果：动物是{kb.fact_name(top)}（{top}）")
        if len(h_facts) > 1:
            others = "、".join(f"{kb.fact_name(c)}({c})" for c in h_facts[1:])
            lines.append(f"其他匹配结论：{others}")
    elif m_facts:
        cats = "、".join(f"{kb.fact_name(c)}({c})" for c in m_facts)
        lines.append(f"已知事实不完全，无法识别具体动物，分类结果为：{cats}")
    else:
        lines.append("无可用规则，未能推出任何分类或识别结论。")

    return "\n".join(lines)
