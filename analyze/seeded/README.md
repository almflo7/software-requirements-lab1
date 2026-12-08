# 主动植入缺陷：共同输入与检测记录

基线提交：`fd8dee7e593e39143b552a1d60cd436b55ab1ada`。`create_copy.py` 将 `code/app`、`code/scripts` 复制到 `project/`，只修改三处源码；`manifest.json` 逐项记录原文、植入文本、触发输入和植入前后的 SHA-256。原项目源码未修改。

| 编号 | 类型与位置 | 原项目同一输入 | 植入副本同一输入 |
| --- | --- | --- | --- |
| S1 | `app/access.py:16`，脱敏返回值改为原号码 | `mask_phone('13812345678')` 返回 `138****5678` | 返回完整号码 `13812345678`；违反 REQ-016 的列表脱敏要求 |
| S2 | `app/map_points.py:43`，2 公里收费边界由 `<= 2` 改成 `< 2` | 恰好 2 公里，配送费 300 分 | 配送费 500 分；原需求 REQ-023 要求 300 分 |
| S3 | `app/after_sales.py:28`，将参数 `succeeded` 误写为未定义的 `success` | 有效退款结果处理返回 `succeeded` | 抛出 `NameError` |

`reproduce.py` 对原项目和副本使用相同输入，原始标准输出分别在 `original.stdout.txt` 和 `seeded.stdout.txt`；对应标准错误文件也保存于本目录。

## Pylint

同一 Python 虚拟环境分别对原项目和植入副本运行 `python -m pylint app scripts`。原项目 431 条、植入副本 432 条；唯一新增项为 `app/after_sales.py:28:28 E0602`。S1、S2 没有新增报告；S3 被准确报告。原项目输出在相邻的 `analyze/Pylint/pylint-original-app-scripts.stdout.txt`，植入版输出在本目录的 `pylint-seeded.stdout.txt`；对应标准错误也单独保存。

## ESBMC

ESBMC 8.8.0 的每次实际输入、参数、退出码、是否达到 30 秒上限及标准输出、标准错误路径见 `esbmc-runs.json`。

- S1：`S1_privacy.py` 复制当前植入函数，对 11 位电话断言必须显示为 `138****5678`。`--unwind 16` 报告第 10 行断言失败，`1 of 9 properties failed, 8 passed`；同输入在原项目返回脱敏号码。函数 AST 与植入副本一致。`--unwind 8` 的初次运行只触发字符串模型循环展开断言，原始输出单独保存；此前七位格式变化因未构成明确需求违例而撤销，其试验输入 `S1_mask_phone_length.py` 和输出仍保存在本目录，已在 `esbmc-runs.json` 标为 withdrawn。当前多长度输入另存为 `S1_mask_phone_length_current.py`，未运行。当前边界断言的原始输出为 `S1_privacy.esbmc.stdout.txt`、`S1_privacy.esbmc.stderr.txt`。
- S2：`S2_delivery_fee_boundaries.py` 在浮点编码阶段发生 `Unexpected type in typecast to fpbv`，退出码 `-1073740791`。原项目的相同函数体也在该阶段退出，因此该次运行没有 S2 的检测结论。
- S3：直接对植入副本的 `app/after_sales.py` 运行 ESBMC，30 秒内进入求解阶段，达到时间上限后停止，没有 S3 的检测结论。

## 大语言模型

`project_review_input.zip` 只包含需求、植入副本的 `app/` 与 `scripts/`，共 38 个文件，未包含植入清单。当前压缩包 SHA-256：`9e982f114b707e7b060718bc70d5b4f9c8fabe0ee9d477549032836e8da87161`。`llm_prompt.md` 是独立模型检查使用的完整 prompt，`llm_model_response.md` 保存模型回答。模型报告 S3、S2、S1 三条候选，均与植入点及同输入复现对应；另有两条证据不足的疑点。植入版的三条真阳性已并入工具主目录 `analyze/LLM/true_positive.json`；两条未核实疑点记录在同目录的 `unverified.json`。
