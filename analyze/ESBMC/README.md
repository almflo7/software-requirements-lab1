# ESBMC 形式化验证记录

工具：ESBMC 8.8.0，Windows x86_64；发布包 `v8.8/esbmc-windows.zip`。下载后 SHA-256 为 `7c68ed218ec90c1c8e8faa6427efa8ca18c7043638d04bf21bcd5833b17136bd`，与官方发布页一致。验证命令均在仓库根目录运行。`runs.json` 逐次记录实际程序、参数、开始与结束时间、退出码以及原始输出文件。每次运行的 `*.stdout.txt` 和 `*.stderr.txt` 分别由进程的标准输出与标准错误直接重定向生成，未经过筛选或拼接。

## 验证对象与转换

最初选择 `code/app/map_points.py:40-43` 的 `delivery_fee`，检查 2 公里和 5 公里分段。`delivery_fee_harness.py` 保留原函数；`delivery_fee_boundaries.py` 保留原函数体，去除类型注解后检查五个固定距离。两次运行均在浮点类型编码阶段以 `ERROR: Unexpected type in typecast to fpbv` 退出，退出码均为 `-1073740791`，未得到配送费验证结论。原始输出分别在 `delivery_fee_harness.stdout.txt`、`delivery_fee_harness.stderr.txt`、`delivery_fee_boundaries.stdout.txt`、`delivery_fee_boundaries.stderr.txt`。

随后选择 `code/app/access.py:13-16` 的 `mask_phone`。`mask_phone_length.py` 复制原函数，使用 `nondet_int()` 生成 0 至 11 的长度，从固定字符串 `12345678901` 截取相应前缀，检查短于 7 位时返回 `****`，以及 7 至 11 位时返回 11 位结果并保留原前三位、后四位。Python AST 比较确认复制的函数与源码函数一致；CPython 对 12 个长度逐项检查通过。

## 成功运行

```powershell
& 'E:\2026-1\软件工程\软件工程实验四\tools\esbmc-v8.8\unpacked\release\bin\esbmc.exe' analyze\ESBMC\mask_phone_length.py --unwind 16 --quiet
```

原始输出：`mask_phone_length.stdout.txt` 与 `mask_phone_length.stderr.txt`；后者记录 `0 of 94 properties failed, 94 passed`、`VERIFICATION SUCCESSFUL`，退出码为 0。验证范围为长度 0 至 11、内容来自固定数字串前缀、循环展开上限 16；该结论仅覆盖这些输入约束。

`mask_phone_boundaries.py` 的三个固定样本也通过，原始输出在 `mask_phone_boundaries.stdout.txt` 与 `mask_phone_boundaries.stderr.txt`；ESBMC 将其断言归为常量求值。

## 其他尝试

`mask_phone_symbolic.py` 使用 `input()` 表示非确定字符串，`--unwind 8` 时报告字符串模型中的循环展开断言失败，另有长度断言失败，39 项属性未检查。原始输出在 `mask_phone_symbolic.stdout.txt` 与 `mask_phone_symbolic.stderr.txt`，未用于判定源码缺陷或误报。

原项目的 `mask_phone` 在限定输入下有 94 项属性通过。为验证配送费边界，`verify_fee_branch.py` 分别从原项目和植入副本的 `delivery_fee` 返回表达式提取 0～5 公里整数距离的收费分段。`fee_branch_original.py` 的 2 项断言通过；`fee_branch_seeded.py` 的反例为 `distance=2`、`fee=500`，违反应收 300 分的断言。完整函数仍在浮点编码阶段退出，因此分段验证不覆盖距离计算。两次新运行的输入及原始输出均在本目录。

植入副本的 S1 在 `analyze/seeded/S1_privacy.py` 触发第 10 行断言失败；S2 在 `fee_branch_seeded.py` 触发第 5 行断言失败。两条缺陷记入本目录的 `true_positive.json`。S3 的直接模块验证达到 30 秒上限，未得到工具判定结果。植入副本原先对完整配送费函数的失败尝试与 S3 运行记录见 `analyze/seeded/esbmc-runs.json`。
