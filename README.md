# 动物识别专家系统（产生式系统）

基于《人工智能与专家系统（第二版）》（尹朝庆 主编）P19 例 2.7 动物识别规则库、P108 例 5.5 事实编码及 P111–P118 第 5.3.2–5.3.3 节推理机设计实现的产生式专家系统。

## 运行环境

- Python 3.10+（仅使用标准库 `sqlite3`、`unittest`、`dataclasses`、`argparse`，无需安装第三方运行时依赖）

## 快速运行

```bash
cd animal_expert_system
python3 main.py
```

首次运行时会在程序同目录下自动生成 `animal_kb.db` 并写入例 2.7 的 15 条规则和 31 个事实；也可通过 `--db` 指定自定义数据库路径：

```bash
python3 main.py --db /path/to/custom.db
```

## 运行单元测试

```bash
cd animal_expert_system
python3 -m unittest discover -s tests -v
```

## 重新生成设计说明文档与配图

```bash
cd animal_expert_system/docs
python3 make_figures.py && python3 build_docx.py
```

> 说明：仅生成文档与配图时需要 `matplotlib`、`Pillow`、`python-docx`，专家系统主程序运行仅依赖 Python 标准库。

