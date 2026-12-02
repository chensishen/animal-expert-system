"""动物识别专家系统命令行入口与人机交互界面。"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

from backward import diagnose
from forward import deduce, explain, remember
from knowledge_base import KnowledgeBase, Rule
from working_memory import WorkingMemory

_SPLIT_RE = re.compile(r"[\s,，、;；]+")


def split_tokens(raw: str) -> list[str]:
    """按空格、中英文逗号等分隔符拆分用户输入。"""
    return [tok for tok in _SPLIT_RE.split(raw.strip()) if tok]


def format_rule(rule: Rule, kb: KnowledgeBase) -> str:
    """将规则格式化为可读文本，例如 `R9: IF 动物是哺乳动物(M1) AND ... THEN 动物是豹(H1)`。"""
    ifs_str = " AND ".join(kb.format_fact_clause(c) for c in rule.ifs)
    thens_str = " AND ".join(kb.format_fact_clause(c) for c in rule.thens)
    return f"{rule.name}: IF {ifs_str} THEN {thens_str}"


def parse_fact_list(raw: str, kb: KnowledgeBase) -> list[str]:
    """将用户输入的一组事实描述或编码解析为标准编码列表。"""
    tokens = split_tokens(raw)
    if not tokens:
        raise ValueError("未输入任何事实")
    return [kb.parse_fact(tok) for tok in tokens]


def show_rules(kb: KnowledgeBase) -> None:
    rules = kb.load_rules()
    print(f"\n当前规则库共 {len(rules)} 条规则（按冲突消解顺序排列）：")
    for r in rules:
        print(f"  [{r.seq:>2}] {format_rule(r, kb)}")


def show_facts(kb: KnowledgeBase, kind: str | None = None) -> None:
    facts = kb.list_facts(kind)
    title = f"事实字典（类别={kind}）" if kind else "事实字典（全部）"
    print(f"\n{title}，共 {len(facts)} 项：")
    kind_labels = {"F": "证据", "M": "中间", "H": "结论"}
    for f in facts:
        eng = f" | {f.english}" if f.english else ""
        print(f"  {f.code:<4} [{kind_labels.get(f.kind, f.kind)}] {f.name}{eng}")


def handle_add_rule(kb: KnowledgeBase) -> None:
    show_facts(kb)
    raw_ifs = input("\n请输入前件事实（编码或中文名，空格/逗号分隔）：")
    ifs = parse_fact_list(raw_ifs, kb)
    raw_thens = input("请输入后件结论（编码或中文名，空格/逗号分隔，不能为 F 类）：")
    thens = parse_fact_list(raw_thens, kb)
    raw_pos = input("请输入插入优先级序号（直接回车则追加到末尾）：").strip()
    pos = int(raw_pos) if raw_pos else None
    name = kb.add_rule(ifs, thens, position=pos)
    print(f"已新增规则：{format_rule(kb.get_rule(name), kb)}")


def handle_update_rule(kb: KnowledgeBase) -> None:
    show_rules(kb)
    name = input("\n请输入要修改的规则名（如 R12）：").strip()
    if not name:
        print("已取消。")
        return
    old = kb.get_rule(name)
    print(f"当前规则：[{old.seq}] {format_rule(old, kb)}")
    raw_ifs = input("请输入新的前件事实（空格/逗号分隔）：")
    ifs = parse_fact_list(raw_ifs, kb)
    raw_thens = input("请输入新的后件结论（空格/逗号分隔）：")
    thens = parse_fact_list(raw_thens, kb)
    raw_pos = input(f"请输入新的优先级序号（当前 {old.seq}，直接回车保持不变）：").strip()
    pos = int(raw_pos) if raw_pos else None
    kb.update_rule(old.name, ifs, thens, position=pos)
    print(f"已更新规则：{format_rule(kb.get_rule(old.name), kb)}")


def handle_delete_rule(kb: KnowledgeBase) -> None:
    show_rules(kb)
    name = input("\n请输入要删除的规则名（如 R16）：").strip()
    if not name:
        print("已取消。")
        return
    kb.delete_rule(name)
    print(f"已删除规则 {name.upper()}，并已重新整理规则序号。")


def handle_add_fact(kb: KnowledgeBase) -> None:
    name = input("\n请输入新事实中文名称（如 有角、牛）：").strip()
    kind = input("请输入事实类别（F=初始证据，M=中间结论，H=最终动物结论）：").strip()
    english = input("请输入英文描述（可选，直接回车跳过）：").strip()
    code = kb.add_fact(name, kind, english)
    print(f"已新增事实：{code}（{name}，类别 {kind.upper()}）")


def handle_forward(kb: KnowledgeBase) -> None:
    show_facts(kb, "F")
    while True:
        raw = input("\n请输入已知初始事实（编码或中文名，空格/逗号分隔，回车返回）：")
        if not raw.strip():
            print("已取消正向推理。")
            return
        try:
            codes = parse_fact_list(raw, kb)
            break
        except ValueError as exc:
            print(f"输入有误：{exc}，请重新输入。")

    wm = WorkingMemory()
    for c in codes:
        remember(c, wm)

    print(f"\n初始事实表 facts = {wm.format()}")
    rules = kb.load_rules()
    print("\n--- 开始正向推理（5.3.2）---")
    deduce(rules, wm, out=print, kb=kb)
    print("--- 推理结束 ---")
    print(f"最终 facts = {wm.format(kb)}")
    print(explain(wm, kb))


def _make_cli_ask(kb: KnowledgeBase):
    def ask(fact_code: str) -> bool:
        prompt = f"IS THIS TRUE: {kb.fact_name(fact_code)}({fact_code})? (y/n) "
        while True:
            try:
                ans = input(prompt).strip().lower()
            except EOFError:
                return False
            if ans in ("y", "yes", "t", "true", "1", "是"):
                return True
            if ans in ("n", "no", "nil", "f", "false", "0", "否"):
                return False
            print("请输入 y（是）或 n（否）。")

    return ask


def handle_backward(kb: KnowledgeBase) -> None:
    show_facts(kb, "H")
    raw = input("\n请输入待验证假设（编码或中文名，直接回车默认验证全部 H 类假设）：").strip()
    hypo: list[str] | None = None
    if raw:
        hypo = parse_fact_list(raw, kb)

    wm = WorkingMemory()
    rules = kb.load_rules()
    print("\n--- 开始反向推理（5.3.3）---")
    result = diagnose(hypo, rules, wm, ask=_make_cli_ask(kb), out=print, kb=kb)
    print("--- 推理结束 ---")
    if result is not None:
        print(f"最终确认结论：动物是{kb.fact_name(result)}（{result}）")
    print(f"当前 facts = {wm.format()}")


def handle_reset(kb: KnowledgeBase) -> None:
    confirm = input("确认恢复为例 2.7 默认的 15 条规则和 31 个事实？(y/n) ").strip().lower()
    if confirm in ("y", "yes", "是"):
        kb.reset_to_default()
        print("已恢复为教材例 2.7 默认知识库。")
    else:
        print("已取消恢复操作。")


def print_menu() -> None:
    print(
        "\n====== 动物识别专家系统 ======\n"
        " 1. 查看规则库          2. 查看事实字典\n"
        " 3. 新增规则            4. 修改规则\n"
        " 5. 删除规则            6. 新增事实\n"
        " 7. 正向推理（5.3.2）   8. 反向推理（5.3.3）\n"
        " 9. 恢复默认规则库（例2.7）  0. 退出"
    )


def run_cli(db_path: Path) -> None:
    kb = KnowledgeBase(db_path)
    kb.init_if_needed()

    handlers = {
        "1": lambda: show_rules(kb),
        "2": lambda: show_facts(kb),
        "3": lambda: handle_add_rule(kb),
        "4": lambda: handle_update_rule(kb),
        "5": lambda: handle_delete_rule(kb),
        "6": lambda: handle_add_fact(kb),
        "7": lambda: handle_forward(kb),
        "8": lambda: handle_backward(kb),
        "9": lambda: handle_reset(kb),
    }

    while True:
        print_menu()
        try:
            choice = input("请选择功能编号 (0-9)：").strip()
        except EOFError:
            print("\n检测到输入结束，退出系统。")
            break

        if choice == "0":
            print("再见！")
            break
        action = handlers.get(choice)
        if action is None:
            print("无效选项，请输入 0 到 9 之间的编号。")
            continue

        try:
            action()
        except EOFError:
            print("\n输入已结束，退出系统。")
            break
        except ValueError as exc:
            print(f"操作失败：{exc}")


def main() -> None:
    parser = argparse.ArgumentParser(description="产生式动物识别专家系统（例 2.7 / 5.3.2）")
    default_db = Path(__file__).resolve().parent / "animal_kb.db"
    parser.add_argument(
        "--db",
        type=Path,
        default=default_db,
        help="SQLite 规则库文件路径（默认为程序同目录下的 animal_kb.db）",
    )
    args = parser.parse_args()
    run_cli(args.db)


if __name__ == "__main__":
    main()
