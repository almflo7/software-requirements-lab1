# 菜品搜索模糊测试

在已安装 Atheris 的 WSL Ubuntu 终端执行。以下命令从项目的 `code` 目录运行，不会改动 `code/lab3.sqlite3`；入口在系统临时目录新建数据库。

```bash
cd '/mnt/e/2026-1/软件工程/软件工程实验四/software-requirements-lab1/code'
source ~/atheris-venv/bin/activate
out="../test/results/fuzz-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$out"
cp -r ../test/fuzz_corpus "$out/corpus"
PYTHONPATH=. python ../test/fuzz_catalog.py "$out/corpus" \
  -max_total_time=60 -artifact_prefix="$out/" \
  > "$out/fuzz.stdout.txt" 2> "$out/fuzz.stderr.txt"
status=$?
printf '%s\n' "$status" > "$out/fuzz.exitcode.txt"
echo "结果目录：$out；退出码：$status"
```

根据实际 WSL 挂载位置调整第一行路径。`fuzz.stderr.txt` 保存模糊测试进度和异常堆栈；`fuzz.stdout.txt` 保存标准输出；`fuzz.exitcode.txt` 保存退出码。Atheris 找到异常时，最小化输入通常以 `crash-*` 等名称保存在 `$out`，初始与变异语料保存在 `$out/corpus`。若出现崩溃文件，在同一目录运行 `PYTHONPATH=. python ../test/fuzz_catalog.py "$out/crash-文件名"`，保存复现输出并将具体文件名写入报告。`-max_total_time=60` 是 60 秒的运行上限，可按实际实验要求调整并记录真实时长。

## 隔离植入缺陷的崩溃收集与复现

`test/seeded_catalog.py` 是从原项目 `code/app/catalog.py` 复制的副本，只增加 S4 分支：关键词为 `%` 且分类为 `饮品` 时，读取未定义变量 `filtered_rows`，预期产生 `NameError`。原项目源码未改动。下面的 `3200` 语料由模糊测试入口解析为这个组合；它是明确标注的植入缺陷触发样本，不得当作原项目自然发现的缺陷。

从 WSL Ubuntu 的项目 `code` 目录执行：

```bash
cd '/mnt/e/2026-1/软件工程/软件工程实验四/software-requirements-lab1/code'
source ~/atheris-venv/bin/activate
out="../test/results/fuzz-seeded-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$out"
cp -r ../test/fuzz_corpus "$out/corpus"
printf '3200' > "$out/corpus/seeded_trigger"
FUZZ_VARIANT=seeded PYTHONPATH=.:../test python ../test/fuzz_catalog.py "$out/corpus" \
  -max_total_time=60 -artifact_prefix="$out/" \
  > "$out/seeded.stdout.txt" 2> "$out/seeded.stderr.txt"
status=$?
printf '%s\n' "$status" > "$out/seeded.exitcode.txt"
artifact=$(find "$out" -maxdepth 1 -type f -name 'crash-*' -print -quit)
if [ -z "$artifact" ]; then artifact="$out/corpus/seeded_trigger"; fi
printf '%s\n' "$artifact" > "$out/reproduced-input.txt"
FUZZ_VARIANT=seeded PYTHONPATH=.:../test python ../test/fuzz_catalog.py "$artifact" \
  > "$out/reproduce.stdout.txt" 2> "$out/reproduce.stderr.txt"
printf '%s\n' "$?" > "$out/reproduce.exitcode.txt"
echo "结果目录：$out；崩溃输入：$artifact"
```

核对 `seeded.stderr.txt` 与 `reproduce.stderr.txt` 中的 `NameError: name 'filtered_rows' is not defined`，并保存非零退出码、`crash-*` 文件（如有）及原始语料 `corpus/seeded_trigger`。若 Atheris 未生成 `crash-*`，复现命令会使用原始触发样本；报告应据实写明样本来源。原项目的无崩溃记录与植入副本的崩溃记录分别陈述。
