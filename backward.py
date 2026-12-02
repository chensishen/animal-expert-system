"""反向推理机模块：按教材 5.3.3 节 `verify` / `diagnose` 算法实现。"""

from __future__ import annotations

from typing import Callable

from forward import OutputFn, recall, remember, try_rule, use_then
from knowledge_base import KnowledgeBase, Rule
from working_memory import WorkingMemory

AskFn = Callable[[str], bool]


def thenp(fact: str, rule: Rule) -> bool:
    """对应 `(thenp fact rule)`：判断 `fact` 是否出现在规则后件中。"""
    return fact in rule.thens


def inthen(fact: str, rules: list[Rule]) -> list[Rule]:
    """对应 `(inthen fact)`：从规则库中筛出所有后件包含 `fact` 的可用规则表。"""
    return [rule for rule in rules if thenp(fact, rule)]


def test_if_plus(
    rule: Rule,
    rules: list[Rule],
    wm: WorkingMemory,
    ask: AskFn,
    out: OutputFn = print,
    kb: KnowledgeBase | None = None,
) -> bool:
    """对应 `(test-if+ rule)`：通过递归调用 `verify` 间接确认前件所有条件是否为真。"""
    for cond in rule.ifs:
        if not verify(cond, rules, wm, ask, out=out, kb=kb):
            return False
    return True


def try_rule_plus(
    rule: Rule,
    rules: list[Rule],
    wm: WorkingMemory,
    ask: AskFn,
    out: OutputFn = print,
    kb: KnowledgeBase | None = None,
) -> bool:
    """对应 `(try-rule+ rule)`：若前件经反向推理全为真且后件有新结论，则写入 `facts`。"""
    return test_if_plus(rule, rules, wm, ask, out=out, kb=kb) and use_then(
        rule, wm, out=out, kb=kb
    )


def verify(
    fact: str,
    rules: list[Rule],
    wm: WorkingMemory,
    ask: AskFn,
    out: OutputFn = print,
    kb: KnowledgeBase | None = None,
) -> bool:
    """对应 `(verify fact)`：直接或间接地反向推理确认假设 `fact` 是否为真。

    按教材 4 个步骤执行：
    1. 若 `fact` 已在 `facts` 中，返回 `True`；
    2. 取 `relevant1 = inthen(fact)`；若为空，则直接询问用户（已否定且在 `asked` 中则不再问）；
    3. `loop1`：逐条调用 `try_rule` 尝试直接反向推理确认；
    4. `loop2`：逐条调用 `try_rule_plus` 尝试递归间接反向推理确认。
    """
    if recall(fact, wm) is not None:
        return True

    relevant1 = inthen(fact, rules)
    if not relevant1:
        if fact in wm.asked:
            return False
        if ask(fact):
            remember(fact, wm)
            return True
        wm.asked.insert(0, fact)
        return False

    for rule in relevant1:
        if try_rule(rule, wm, out=out, kb=kb):
            return True

    for rule in relevant1:
        if try_rule_plus(rule, rules, wm, ask, out=out, kb=kb):
            return True

    return False


def diagnose(
    hypo: list[str] | None,
    rules: list[Rule],
    wm: WorkingMemory,
    ask: AskFn,
    out: OutputFn = print,
    kb: KnowledgeBase | None = None,
) -> str | None:
    """对应 `(diagnose hypo)`：逐一验证假设表中的假设。

    注：教材 P118 的 `diagnose` 在确认某条假设为真后未写 `(return ...)`，导致循环结束时仍会打印
    `NO HYPOTHESES CAN BE CONFIRMED`；本实现参照 Winston 原版 LISP 写法，在确认第一个成立的
    假设后立即返回该假设编码，全部假设均被否定时才输出无法确认提示。
    """
    if hypo is None:
        if kb is None:
            raise ValueError("未指定假设表时必须提供知识库实例以读取 H 类假设")
        hypo = [f.code for f in kb.list_facts("H")]

    for h in hypo:
        if verify(h, rules, wm, ask, out=out, kb=kb):
            label = f"{h}({kb.fact_name(h)})" if kb else h
            out(f"HYPOTHESES {label} IS TRUE")
            return h

    out("NO HYPOTHESES CAN BE CONFIRMED")
    return None
