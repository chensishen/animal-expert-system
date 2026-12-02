"""教材《人工智能与专家系统（第二版）》例 2.7 / 例 5.5 动物识别原始知识库数据。"""

# 事实字典：(编码, 中文名称, 教材 LISP 英文原文, 类别)
# 类别说明：F=初始事实/证据，M=中间结论，H=最终结论
# 注：教材 P109 rule9 原文印刷为 "dark sports"，此处更正为 "dark spots"。
FACTS: list[tuple[str, str, str, str]] = [
    ("F1", "有毛发", "animal has hair", "F"),
    ("F2", "有奶", "animal gives milk", "F"),
    ("F3", "吃肉", "animal eats meat", "F"),
    ("F4", "有锋利牙齿", "animal has pointed teeth", "F"),
    ("F5", "有爪", "animal has claws", "F"),
    ("F6", "眼向前方", "animal has forward eyes", "F"),
    ("F7", "有蹄", "animal has hoofs", "F"),
    ("F8", "反刍", "animal chews cud", "F"),
    ("F9", "有羽毛", "animal has feathers", "F"),
    ("F10", "会飞", "animal flies", "F"),
    ("F11", "会生蛋", "animal lays eggs", "F"),
    ("F12", "有黄褐色皮毛", "animal has tawny color", "F"),
    ("F13", "有暗斑点", "animal has dark spots", "F"),
    ("F14", "有长腿", "animal has long legs", "F"),
    ("F15", "有黑色条纹", "animal has black stripes", "F"),
    ("F16", "有长脖子", "animal has long neck", "F"),
    ("F17", "不会飞", "animal does not fly", "F"),
    ("F18", "有黑白二色", "animal is black and white", "F"),
    ("F19", "会游泳", "animal swims", "F"),
    ("F20", "善飞", "animal flies well", "F"),
    ("M1", "哺乳动物", "animal is mammal", "M"),
    ("M2", "食肉动物", "animal is carnivore", "M"),
    ("M3", "有蹄类动物", "animal is ungulate", "M"),
    ("M4", "鸟", "animal is bird", "M"),
    ("H1", "豹", "animal is cheetah", "H"),
    ("H2", "虎", "animal is tiger", "H"),
    ("H3", "长颈鹿", "animal is giraffe", "H"),
    ("H4", "斑马", "animal is zebra", "H"),
    ("H5", "鸵鸟", "animal is ostrich", "H"),
    ("H6", "企鹅", "animal is penguin", "H"),
    ("H7", "信天翁", "animal is albatross", "H"),
]

# 例 2.7 的 15 条产生式规则：(规则名, 前件编码列表, 后件编码列表)
# 前件各条件之间为“与”关系，顺序按例 2.7 原文书写顺序；列表先后即 rules 表中的冲突消解优先级顺序。
RULES: list[tuple[str, list[str], list[str]]] = [
    ("R1", ["F1"], ["M1"]),
    ("R2", ["F2"], ["M1"]),
    ("R3", ["F9"], ["M4"]),
    ("R4", ["F10", "F11"], ["M4"]),
    ("R5", ["F3"], ["M2"]),
    ("R6", ["F4", "F5", "F6"], ["M2"]),
    ("R7", ["M1", "F7"], ["M3"]),
    ("R8", ["M1", "F8"], ["M3"]),
    ("R9", ["M1", "M2", "F12", "F13"], ["H1"]),
    ("R10", ["M1", "M2", "F12", "F15"], ["H2"]),
    ("R11", ["M3", "F16", "F14", "F13"], ["H3"]),
    ("R12", ["M3", "F15"], ["H4"]),
    ("R13", ["M4", "F17", "F16", "F14", "F18"], ["H5"]),
    ("R14", ["M4", "F17", "F19", "F18"], ["H6"]),
    ("R15", ["M4", "F20"], ["H7"]),
]
