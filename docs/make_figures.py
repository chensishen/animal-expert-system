"""生成课程论文所需配图：
1. figures/and_or_graph.png：从教材 P111 截图中裁剪图 5.4 与/或图（不含原图题）；
2. figures/forward_flow.png：5.3.2 正向推理机流程图；
3. figures/backward_flow.png：5.3.3 反向推理机 verify 流程图。
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.patches as patches
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from PIL import Image

FONT_PATH = "/System/Library/Fonts/STHeiti Medium.ttc"
BASE_DIR = Path(__file__).resolve().parent
FIG_DIR = BASE_DIR / "figures"
TEXTBOOK_IMG = BASE_DIR.parent.parent / "教材截图" / "P111_5.3.2_正向推理机_1.png"


def crop_and_or_graph() -> None:
    """从教材 P111 截图中裁剪与/或图主体，题注由 Word 文档图题统一排版。"""
    img = Image.open(TEXTBOOK_IMG)
    w, h = img.size
    crop_box = (int(w * 0.25), int(h * 0.115), int(w * 0.79), int(h * 0.452))
    cropped = img.crop(crop_box)
    out_path = FIG_DIR / "and_or_graph.png"
    cropped.save(out_path)
    print(f"已生成 {out_path} ({cropped.size[0]}x{cropped.size[1]})")


def _draw_box(
    ax,
    cx: float,
    cy: float,
    w: float,
    h: float,
    text: str,
    fp: FontProperties,
    kind: str = "process",
) -> None:
    if kind == "terminal":
        box = patches.FancyBboxPatch(
            (cx - w / 2, cy - h / 2),
            w,
            h,
            boxstyle="round,pad=0.02,rounding_size=0.18",
            linewidth=1.5,
            edgecolor="#1f4e79",
            facecolor="#e8f1fa",
        )
        ax.add_patch(box)
    elif kind == "decision":
        pts = [
            (cx, cy + h / 2),
            (cx + w / 2, cy),
            (cx, cy - h / 2),
            (cx - w / 2, cy),
        ]
        poly = patches.Polygon(
            pts,
            closed=True,
            linewidth=1.5,
            edgecolor="#7f6000",
            facecolor="#fff8e1",
        )
        ax.add_patch(poly)
    else:
        box = patches.FancyBboxPatch(
            (cx - w / 2, cy - h / 2),
            w,
            h,
            boxstyle="round,pad=0.02,rounding_size=0.04",
            linewidth=1.4,
            edgecolor="#2e5945",
            facecolor="#eef7f2",
        )
        ax.add_patch(box)

    ax.text(
        cx,
        cy,
        text,
        fontproperties=fp,
        fontsize=10.0,
        ha="center",
        va="center",
        color="#111111",
    )


def _draw_arrow(
    ax,
    p1: tuple[float, float],
    p2: tuple[float, float],
    fp: FontProperties,
    label: str = "",
    label_offset: tuple[float, float] = (0.0, 0.0),
) -> None:
    ax.annotate(
        "",
        xy=p2,
        xytext=p1,
        arrowprops=dict(arrowstyle="-|>", color="#333333", lw=1.4, shrinkA=0, shrinkB=0),
    )
    if label:
        mx = (p1[0] + p2[0]) / 2 + label_offset[0]
        my = (p1[1] + p2[1]) / 2 + label_offset[1]
        ax.text(
            mx,
            my,
            label,
            fontproperties=fp,
            fontsize=9.5,
            ha="center",
            va="center",
            color="#990000" if label == "否" else "#005500",
            bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.9),
        )


def _draw_polyline(ax, pts: list[tuple[float, float]]) -> None:
    xs = [p[0] for p in pts[:-1]]
    ys = [p[1] for p in pts[:-1]]
    ax.plot(xs, ys, color="#333333", lw=1.4)
    ax.annotate(
        "",
        xy=pts[-1],
        xytext=pts[-2],
        arrowprops=dict(arrowstyle="-|>", color="#333333", lw=1.4, shrinkA=0, shrinkB=0),
    )


def draw_forward_flow(fp: FontProperties) -> None:
    """绘制 5.3.2 正向推理机 deduce 流程图（图题由文档图题统一排版）。"""
    fig, ax = plt.subplots(figsize=(9.2, 9.0), dpi=200)
    ax.set_xlim(-0.3, 11.2)
    ax.set_ylim(2.1, 11.6)
    ax.axis("off")

    _draw_box(ax, 4.4, 10.9, 6.0, 0.72, "开始：输入初始事实，调用 remember 加入 facts", fp, "terminal")
    _draw_box(ax, 4.4, 9.6, 4.4, 0.7, "初始化 progress = False", fp)
    _draw_box(ax, 4.4, 8.3, 5.4, 0.72, "step_forward：从 rules 表头按 seq 取规则", fp)
    _draw_box(ax, 4.4, 6.7, 4.8, 1.25, "test_if：前件所有条件\n是否都在 facts 中？", fp, "decision")
    _draw_box(ax, 4.4, 4.8, 4.8, 1.25, "use_then：后件是否存在\n尚未在 facts 中的结论？", fp, "decision")
    _draw_box(ax, 4.4, 2.9, 5.6, 0.88, "将新结论头插至 facts，输出 Rk DEDUCES\n设置 progress = True", fp)

    _draw_box(ax, 9.2, 6.7, 3.0, 1.2, "rules 中还有\n下一条规则？", fp, "decision")
    _draw_box(ax, 9.2, 2.9, 2.8, 0.85, "返回 progress\n调用 explain() 解释", fp, "terminal")

    _draw_arrow(ax, (4.4, 10.54), (4.4, 9.95), fp)
    _draw_arrow(ax, (4.4, 9.25), (4.4, 8.66), fp)
    _draw_arrow(ax, (4.4, 7.94), (4.4, 7.33), fp)
    _draw_arrow(ax, (4.4, 6.07), (4.4, 5.43), fp, "是", (0.28, 0.0))
    _draw_arrow(ax, (4.4, 4.17), (4.4, 3.34), fp, "是", (0.28, 0.0))

    _draw_arrow(ax, (6.8, 6.7), (7.7, 6.7), fp, "否", (0.0, 0.25))
    _draw_polyline(ax, [(6.8, 4.8), (8.2, 4.8), (8.2, 6.38)])
    ax.text(7.5, 5.02, "否", fontproperties=fp, fontsize=9.5, color="#990000")

    _draw_polyline(ax, [(9.2, 7.3), (9.2, 8.3), (7.1, 8.3)])
    ax.text(9.45, 7.85, "是", fontproperties=fp, fontsize=9.5, color="#005500")

    _draw_arrow(ax, (9.2, 6.1), (9.2, 3.33), fp, "否", (0.28, 0.2))

    _draw_polyline(ax, [(1.6, 2.9), (0.6, 2.9), (0.6, 8.3), (1.7, 8.3)])
    ax.text(
        0.6,
        5.75,
        "继续下一轮\nstep_forward",
        fontproperties=fp,
        fontsize=9.0,
        ha="center",
        va="center",
        color="#1f4e79",
        bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="#c5d7ea", lw=0.8),
    )

    out_path = FIG_DIR / "forward_flow.png"
    fig.savefig(out_path, bbox_inches="tight", pad_inches=0.12)
    plt.close(fig)
    print(f"已生成 {out_path}")


def draw_backward_flow(fp: FontProperties) -> None:
    """绘制 5.3.3 反向推理机 verify() 流程图（图题由文档图题统一排版）。"""
    fig, ax = plt.subplots(figsize=(9.0, 10.0), dpi=200)
    ax.set_xlim(0.2, 10.8)
    ax.set_ylim(0.8, 11.9)
    ax.axis("off")

    _draw_box(ax, 3.9, 11.3, 4.2, 0.68, "开始：verify(fact)", fp, "terminal")
    _draw_box(ax, 3.9, 9.95, 4.5, 1.15, "① recall(fact)：\nfact 是否已在 facts 中？", fp, "decision")
    _draw_box(ax, 8.6, 9.95, 2.8, 0.72, "返回 True", fp, "terminal")

    _draw_box(ax, 3.9, 8.35, 4.8, 0.72, "② relevant1 = inthen(fact)\n筛选后件含 fact 的规则", fp)
    _draw_box(ax, 3.9, 6.9, 4.5, 1.15, "relevant1 是否为空？\n（无规则可推该事实）", fp, "decision")

    _draw_box(ax, 8.6, 6.9, 3.3, 1.15, "未在 asked 中则询问用户\n是→入 facts 返 True\n否→入 asked 返 False", fp)

    _draw_box(ax, 3.9, 5.05, 5.3, 1.32, "③ loop1：逐条对 relevant1\n调用 try_rule 直接验证\n有任一条成功？", fp, "decision")
    _draw_box(ax, 8.6, 5.05, 2.8, 0.72, "返回 True", fp, "terminal")

    _draw_box(ax, 3.9, 3.1, 5.3, 1.35, "④ loop2：逐条对 relevant1\n调用 try_rule_plus 递归 verify\n有任一条成功？", fp, "decision")
    _draw_box(ax, 8.6, 3.1, 2.8, 0.72, "返回 True", fp, "terminal")
    _draw_box(ax, 3.9, 1.35, 3.6, 0.72, "返回 False（假设不成立）", fp, "terminal")

    _draw_arrow(ax, (3.9, 10.96), (3.9, 10.53), fp)
    _draw_arrow(ax, (6.15, 9.95), (7.2, 9.95), fp, "是", (0.0, 0.25))
    _draw_arrow(ax, (3.9, 9.37), (3.9, 8.71), fp, "否", (0.25, 0.0))
    _draw_arrow(ax, (3.9, 7.99), (3.9, 7.48), fp)
    _draw_arrow(ax, (6.15, 6.9), (6.95, 6.9), fp, "是", (0.0, 0.25))
    _draw_arrow(ax, (3.9, 6.32), (3.9, 5.71), fp, "否", (0.25, 0.0))
    _draw_arrow(ax, (6.55, 5.05), (7.2, 5.05), fp, "是", (0.0, 0.25))
    _draw_arrow(ax, (3.9, 4.39), (3.9, 3.78), fp, "否", (0.25, 0.0))
    _draw_arrow(ax, (6.55, 3.1), (7.2, 3.1), fp, "是", (0.0, 0.25))
    _draw_arrow(ax, (3.9, 2.42), (3.9, 1.71), fp, "否", (0.25, 0.0))

    out_path = FIG_DIR / "backward_flow.png"
    fig.savefig(out_path, bbox_inches="tight", pad_inches=0.12)
    plt.close(fig)
    print(f"已生成 {out_path}")


def main() -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fp = FontProperties(fname=FONT_PATH)
    crop_and_or_graph()
    draw_forward_flow(fp)
    draw_backward_flow(fp)


if __name__ == "__main__":
    main()
