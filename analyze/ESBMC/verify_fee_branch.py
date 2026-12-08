"""从原项目和植入副本提取配送费分段表达式，生成 ESBMC 输入。"""

import ast
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SOURCES = {
    "original": ROOT / "software-requirements-lab1/code/app/map_points.py",
    "seeded": HERE.parent / "seeded/project/app/map_points.py",
}

for label, source in SOURCES.items():
    module = ast.parse(source.read_text(encoding="utf-8"))
    function = next(node for node in module.body if isinstance(node, ast.FunctionDef)
                    and node.name == "delivery_fee")
    return_statement = next(node for node in function.body if isinstance(node, ast.Return))
    fee_branch = return_statement.value.elts[1]
    fee_expression = (f"{ast.unparse(fee_branch.body)} if "
                      f"{ast.unparse(fee_branch.test)} else "
                      f"{ast.unparse(fee_branch.orelse.body)}")
    output = HERE / f"fee_branch_{label}.py"
    output.write_text(
        "distance: int = nondet_int()\n"
        "__ESBMC_assume(0 <= distance <= 5)\n"
        f"fee = {fee_expression}\n"
        "if distance <= 2:\n    assert fee == 300\n"
        "else:\n    assert fee == 500\n",
        encoding="utf-8",
    )
    print(label, source, fee_expression, output)
