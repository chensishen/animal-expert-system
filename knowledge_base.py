"""规则库管理模块：基于 SQLite 的知识库存储、加载、增删改与合法性校验。"""

from __future__ import annotations

import re
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

from seed_data import FACTS, RULES

_CODE_NUM_RE = re.compile(r"^([A-Za-z]+)(\d+)$")


@dataclass
class Rule:
    """产生式规则的逻辑数据结构。

    对应教材 LISP 表示 `(规则名 (if 条件1 ... 条件n) (then 结论1 ... 结论m))`：
    - `name` 对应 `(car rule)`
    - `ifs` 对应 `(cdadr rule)`，条件间为合取（AND）关系
    - `thens` 对应 `(cdddr rule)`
    - `seq` 为规则在规则库表 `rules` 中的先后次序，决定冲突消解优先级
    """

    name: str
    ifs: list[str]
    thens: list[str]
    seq: int


@dataclass
class FactEntry:
    """事实字典条目。"""

    code: str
    name: str
    english: str
    kind: str


class KnowledgeBase:
    """使用文件型数据库 SQLite 管理的动物识别知识库。"""

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)

    @contextmanager
    def _tx(self) -> Iterator[sqlite3.Connection]:
        """打开启用外键约束的数据库连接并在事务中执行，异常时自动回滚。"""
        if self.db_path.parent and not self.db_path.parent.exists():
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("PRAGMA foreign_keys = ON;")
            with conn:
                yield conn
        finally:
            conn.close()

    @staticmethod
    def _create_tables(conn: sqlite3.Connection) -> None:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS fact_dict (
                code    TEXT PRIMARY KEY,
                name    TEXT NOT NULL UNIQUE,
                english TEXT,
                kind    TEXT NOT NULL CHECK(kind IN ('F', 'M', 'H'))
            );

            CREATE TABLE IF NOT EXISTS rule (
                id   INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                seq  INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS rule_premise (
                rule_id   INTEGER NOT NULL REFERENCES rule(id) ON DELETE CASCADE,
                pos       INTEGER NOT NULL,
                fact_code TEXT NOT NULL REFERENCES fact_dict(code),
                PRIMARY KEY (rule_id, pos)
            );

            CREATE TABLE IF NOT EXISTS rule_conclusion (
                rule_id   INTEGER NOT NULL REFERENCES rule(id) ON DELETE CASCADE,
                pos       INTEGER NOT NULL,
                fact_code TEXT NOT NULL REFERENCES fact_dict(code),
                PRIMARY KEY (rule_id, pos)
            );
            """
        )

    @staticmethod
    def _insert_seed_data(conn: sqlite3.Connection) -> None:
        conn.executemany(
            "INSERT INTO fact_dict (code, name, english, kind) VALUES (?, ?, ?, ?)",
            FACTS,
        )
        for seq, (name, ifs, thens) in enumerate(RULES, start=1):
            cur = conn.execute(
                "INSERT INTO rule (name, seq) VALUES (?, ?)",
                (name, seq),
            )
            rule_id = cur.lastrowid
            conn.executemany(
                "INSERT INTO rule_premise (rule_id, pos, fact_code) VALUES (?, ?, ?)",
                [(rule_id, pos, code) for pos, code in enumerate(ifs, start=1)],
            )
            conn.executemany(
                "INSERT INTO rule_conclusion (rule_id, pos, fact_code) VALUES (?, ?, ?)",
                [(rule_id, pos, code) for pos, code in enumerate(thens, start=1)],
            )

    def init_if_needed(self) -> None:
        """建表；若事实字典为空，则写入例 2.7 初始知识库。"""
        with self._tx() as conn:
            self._create_tables(conn)
            count = conn.execute("SELECT COUNT(*) FROM fact_dict").fetchone()[0]
            if count == 0:
                self._insert_seed_data(conn)

    def reset_to_default(self) -> None:
        """清空并恢复为例 2.7 的原始 15 条规则与 31 个事实。"""
        with self._tx() as conn:
            self._create_tables(conn)
            conn.execute("DELETE FROM rule_premise")
            conn.execute("DELETE FROM rule_conclusion")
            conn.execute("DELETE FROM rule")
            conn.execute("DELETE FROM fact_dict")
            self._insert_seed_data(conn)

    @staticmethod
    def _code_sort_key(code: str) -> tuple[int, int, str]:
        kind_order = {"F": 0, "M": 1, "H": 2}
        m = _CODE_NUM_RE.match(code)
        if m:
            prefix, num = m.group(1).upper(), int(m.group(2))
            return (kind_order.get(prefix, 9), num, code)
        return (9, 0, code)

    def list_facts(self, kind: str | None = None) -> list[FactEntry]:
        """列出事实字典条目，可选按类别 F/M/H 过滤。"""
        with self._tx() as conn:
            if kind is None:
                rows = conn.execute(
                    "SELECT code, name, COALESCE(english, '') AS english, kind FROM fact_dict"
                ).fetchall()
            else:
                kind_u = kind.strip().upper()
                if kind_u not in ("F", "M", "H"):
                    raise ValueError(f"无效的事实类别：{kind}（仅支持 F/M/H）")
                rows = conn.execute(
                    "SELECT code, name, COALESCE(english, '') AS english, kind "
                    "FROM fact_dict WHERE kind = ?",
                    (kind_u,),
                ).fetchall()
        entries = [
            FactEntry(r["code"], r["name"], r["english"], r["kind"]) for r in rows
        ]
        entries.sort(key=lambda e: self._code_sort_key(e.code))
        return entries

    def get_fact(self, code: str) -> FactEntry:
        """按编码查询事实条目。"""
        norm = code.strip().upper()
        with self._tx() as conn:
            row = conn.execute(
                "SELECT code, name, COALESCE(english, '') AS english, kind "
                "FROM fact_dict WHERE code = ?",
                (norm,),
            ).fetchone()
        if row is None:
            raise ValueError(f"未找到事实编码：{code}")
        return FactEntry(row["code"], row["name"], row["english"], row["kind"])

    def fact_name(self, code: str) -> str:
        """返回事实编码对应的中文名称。"""
        return self.get_fact(code).name

    def format_fact_clause(self, code: str) -> str:
        """将事实格式化为规则展示语句，例如 `动物是哺乳动物(M1)` 或 `有毛发(F1)`。"""
        entry = self.get_fact(code)
        if entry.kind in ("M", "H"):
            return f"动物是{entry.name}({entry.code})"
        return f"{entry.name}({entry.code})"

    def parse_fact(self, token: str) -> str:
        """将用户输入的编码或中文描述解析为标准事实编码。"""
        raw = token.strip()
        if not raw:
            raise ValueError("事实输入不能为空")
        facts = self.list_facts()
        upper = raw.upper()
        for f in facts:
            if f.code.upper() == upper:
                return f.code

        candidates = [raw]
        for prefix in ("动物是", "动物有", "动物", "是"):
            if raw.startswith(prefix) and len(raw) > len(prefix):
                candidates.append(raw[len(prefix) :])

        for cand in candidates:
            for f in facts:
                if f.name == cand:
                    return f.code
        raise ValueError(f"无法识别的事实：{token}")

    def _load_rules_with_conn(self, conn: sqlite3.Connection) -> list[Rule]:
        rule_rows = conn.execute(
            "SELECT id, name, seq FROM rule ORDER BY seq ASC, id ASC"
        ).fetchall()
        prem_rows = conn.execute(
            "SELECT rule_id, fact_code FROM rule_premise ORDER BY rule_id, pos ASC"
        ).fetchall()
        conc_rows = conn.execute(
            "SELECT rule_id, fact_code FROM rule_conclusion ORDER BY rule_id, pos ASC"
        ).fetchall()

        prem_map: dict[int, list[str]] = {}
        for r in prem_rows:
            prem_map.setdefault(r["rule_id"], []).append(r["fact_code"])

        conc_map: dict[int, list[str]] = {}
        for r in conc_rows:
            conc_map.setdefault(r["rule_id"], []).append(r["fact_code"])

        return [
            Rule(
                name=r["name"],
                ifs=prem_map.get(r["id"], []),
                thens=conc_map.get(r["id"], []),
                seq=r["seq"],
            )
            for r in rule_rows
        ]

    def load_rules(self) -> list[Rule]:
        """按 seq 顺序加载规则库中的所有规则。"""
        with self._tx() as conn:
            return self._load_rules_with_conn(conn)

    def get_rule(self, name: str) -> Rule:
        """按规则名查找规则（忽略大小写）。"""
        norm = name.strip().upper()
        for r in self.load_rules():
            if r.name.upper() == norm:
                return r
        raise ValueError(f"未找到规则：{name}")

    def _validate_rule(
        self,
        conn: sqlite3.Connection,
        ifs: list[str],
        thens: list[str],
        exclude_rule_name: str | None = None,
    ) -> tuple[list[str], list[str]]:
        if not ifs:
            raise ValueError("规则前件（IF 条件）不能为空")
        if not thens:
            raise ValueError("规则后件（THEN 结论）不能为空")

        norm_ifs = [c.strip().upper() for c in ifs]
        norm_thens = [c.strip().upper() for c in thens]

        rows = conn.execute("SELECT code, kind FROM fact_dict").fetchall()
        kind_map = {r["code"]: r["kind"] for r in rows}

        for code in norm_ifs + norm_thens:
            if code not in kind_map:
                raise ValueError(f"事实编码不存在：{code}")

        if len(set(norm_ifs)) != len(norm_ifs):
            raise ValueError("规则前件中存在重复的事实编码")
        if len(set(norm_thens)) != len(norm_thens):
            raise ValueError("规则后件中存在重复的事实编码")

        overlap = set(norm_ifs) & set(norm_thens)
        if overlap:
            raise ValueError(
                f"结论不能同时出现在前件中：{', '.join(sorted(overlap))}"
            )

        bad_concs = [c for c in norm_thens if kind_map[c] == "F"]
        if bad_concs:
            raise ValueError(
                f"后件不允许为初始证据（F 类）事实：{', '.join(bad_concs)}"
            )

        existing = self._load_rules_with_conn(conn)
        cand_key = (frozenset(norm_ifs), frozenset(norm_thens))
        for r in existing:
            if exclude_rule_name and r.name.upper() == exclude_rule_name.upper():
                continue
            if (frozenset(r.ifs), frozenset(r.thens)) == cand_key:
                raise ValueError(f"与已有规则 {r.name} 的条件和结论完全相同")

        # 环路检测：构建“前件 -> 后件”有向图并执行 DFS
        graph: dict[str, set[str]] = {}
        for r in existing:
            if exclude_rule_name and r.name.upper() == exclude_rule_name.upper():
                continue
            for u in r.ifs:
                graph.setdefault(u, set()).update(r.thens)
        for u in norm_ifs:
            graph.setdefault(u, set()).update(norm_thens)

        state: dict[str, int] = {}  # 0/absent=未访问, 1=访问中, 2=已完成

        def dfs(node: str) -> bool:
            state[node] = 1
            for nxt in graph.get(node, ()):
                st = state.get(nxt, 0)
                if st == 1:
                    return True
                if st == 0 and dfs(nxt):
                    return True
            state[node] = 2
            return False

        for start in list(graph.keys()):
            if state.get(start, 0) == 0 and dfs(start):
                raise ValueError("规则将导致推理图出现环路，已拒绝写入")

        return norm_ifs, norm_thens

    def _next_rule_name(self, conn: sqlite3.Connection) -> str:
        rows = conn.execute("SELECT name FROM rule").fetchall()
        max_num = 0
        for r in rows:
            m = re.match(r"^R(\d+)$", r["name"].upper())
            if m:
                max_num = max(max_num, int(m.group(1)))
        return f"R{max_num + 1}"

    def add_rule(
        self,
        ifs: list[str],
        thens: list[str],
        position: int | None = None,
    ) -> str:
        """新增一条规则并返回系统分配的规则名（如 R16）。"""
        with self._tx() as conn:
            norm_ifs, norm_thens = self._validate_rule(conn, ifs, thens)
            count = conn.execute("SELECT COUNT(*) FROM rule").fetchone()[0]
            if position is None:
                seq = count + 1
            else:
                if position < 1 or position > count + 1:
                    raise ValueError(
                        f"插入位置超出范围：{position}（有效范围为 1~{count + 1}）"
                    )
                seq = position
                conn.execute(
                    "UPDATE rule SET seq = seq + 1 WHERE seq >= ?",
                    (seq,),
                )

            name = self._next_rule_name(conn)
            cur = conn.execute(
                "INSERT INTO rule (name, seq) VALUES (?, ?)",
                (name, seq),
            )
            rule_id = cur.lastrowid
            conn.executemany(
                "INSERT INTO rule_premise (rule_id, pos, fact_code) VALUES (?, ?, ?)",
                [(rule_id, pos, code) for pos, code in enumerate(norm_ifs, start=1)],
            )
            conn.executemany(
                "INSERT INTO rule_conclusion (rule_id, pos, fact_code) VALUES (?, ?, ?)",
                [(rule_id, pos, code) for pos, code in enumerate(norm_thens, start=1)],
            )
            return name

    def update_rule(
        self,
        name: str,
        ifs: list[str],
        thens: list[str],
        position: int | None = None,
    ) -> None:
        """修改指定规则的前件、后件及可选优先级位置。"""
        norm_name = name.strip().upper()
        with self._tx() as conn:
            row = conn.execute(
                "SELECT id, name, seq FROM rule WHERE UPPER(name) = ?",
                (norm_name,),
            ).fetchone()
            if row is None:
                raise ValueError(f"未找到规则：{name}")

            rule_id = row["id"]
            actual_name = row["name"]
            old_seq = row["seq"]

            norm_ifs, norm_thens = self._validate_rule(
                conn, ifs, thens, exclude_rule_name=actual_name
            )

            if position is not None:
                count = conn.execute("SELECT COUNT(*) FROM rule").fetchone()[0]
                if position < 1 or position > count:
                    raise ValueError(
                        f"优先级位置超出范围：{position}（有效范围为 1~{count}）"
                    )
                if position < old_seq:
                    conn.execute(
                        "UPDATE rule SET seq = seq + 1 WHERE seq >= ? AND seq < ?",
                        (position, old_seq),
                    )
                elif position > old_seq:
                    conn.execute(
                        "UPDATE rule SET seq = seq - 1 WHERE seq > ? AND seq <= ?",
                        (old_seq, position),
                    )
                conn.execute(
                    "UPDATE rule SET seq = ? WHERE id = ?",
                    (position, rule_id),
                )

            conn.execute("DELETE FROM rule_premise WHERE rule_id = ?", (rule_id,))
            conn.execute("DELETE FROM rule_conclusion WHERE rule_id = ?", (rule_id,))
            conn.executemany(
                "INSERT INTO rule_premise (rule_id, pos, fact_code) VALUES (?, ?, ?)",
                [(rule_id, pos, code) for pos, code in enumerate(norm_ifs, start=1)],
            )
            conn.executemany(
                "INSERT INTO rule_conclusion (rule_id, pos, fact_code) VALUES (?, ?, ?)",
                [(rule_id, pos, code) for pos, code in enumerate(norm_thens, start=1)],
            )

    def delete_rule(self, name: str) -> None:
        """删除指定规则，并将剩余规则的 seq 重新连续编号为 1..n。"""
        norm_name = name.strip().upper()
        with self._tx() as conn:
            row = conn.execute(
                "SELECT id FROM rule WHERE UPPER(name) = ?",
                (norm_name,),
            ).fetchone()
            if row is None:
                raise ValueError(f"未找到规则：{name}")
            conn.execute("DELETE FROM rule WHERE id = ?", (row["id"],))
            remaining = conn.execute(
                "SELECT id FROM rule ORDER BY seq ASC, id ASC"
            ).fetchall()
            for new_seq, r in enumerate(remaining, start=1):
                conn.execute(
                    "UPDATE rule SET seq = ? WHERE id = ?",
                    (new_seq, r["id"]),
                )

    def add_fact(self, name: str, kind: str, english: str = "") -> str:
        """新增事实条目并自动分配编码（如 F21 / M5 / H8）。"""
        clean_name = name.strip()
        if not clean_name:
            raise ValueError("事实中文名称不能为空")
        kind_u = kind.strip().upper()
        if kind_u not in ("F", "M", "H"):
            raise ValueError(f"无效的事实类别：{kind}（仅支持 F/M/H）")

        with self._tx() as conn:
            dup = conn.execute(
                "SELECT code FROM fact_dict WHERE name = ?",
                (clean_name,),
            ).fetchone()
            if dup is not None:
                raise ValueError(f"事实名称“{clean_name}”已存在（编码 {dup['code']}）")

            rows = conn.execute(
                "SELECT code FROM fact_dict WHERE kind = ?",
                (kind_u,),
            ).fetchall()
            max_num = 0
            for r in rows:
                m = re.match(rf"^{kind_u}(\d+)$", r["code"].upper())
                if m:
                    max_num = max(max_num, int(m.group(1)))
            new_code = f"{kind_u}{max_num + 1}"

            conn.execute(
                "INSERT INTO fact_dict (code, name, english, kind) VALUES (?, ?, ?, ?)",
                (new_code, clean_name, english.strip(), kind_u),
            )
            return new_code

    def delete_fact(self, code: str) -> None:
        """删除未被任何规则引用的事实；若仍有规则引用则拒绝删除。"""
        norm = code.strip().upper()
        with self._tx() as conn:
            exists = conn.execute(
                "SELECT code FROM fact_dict WHERE code = ?",
                (norm,),
            ).fetchone()
            if exists is None:
                raise ValueError(f"未找到事实编码：{code}")

            refs = conn.execute(
                """
                SELECT DISTINCT r.name
                FROM rule r
                LEFT JOIN rule_premise p ON p.rule_id = r.id
                LEFT JOIN rule_conclusion c ON c.rule_id = r.id
                WHERE p.fact_code = ? OR c.fact_code = ?
                ORDER BY r.seq ASC
                """,
                (norm, norm),
            ).fetchall()
            if refs:
                names = ", ".join(r["name"] for r in refs)
                raise ValueError(f"事实 {norm} 仍被规则 {names} 引用，不能删除")

            conn.execute("DELETE FROM fact_dict WHERE code = ?", (norm,))
