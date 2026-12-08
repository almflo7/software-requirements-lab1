"""ESBMC 输入：复制 app.map_points.delivery_fee 并检查配送边界。"""

import math


# 以下函数与 code/app/map_points.py:40-43 保持一致。
def delivery_fee(store_point: dict, pickup_point: dict) -> tuple[float, int | None]:
    distance = math.hypot(store_point["x"] - pickup_point["x"],
                          store_point["y"] - pickup_point["y"])
    return distance, 300 if distance <= 2 else 500 if distance <= 5 else None


def verify() -> None:
    x: int = nondet_int()
    __ESBMC_assume(0 <= x <= 6)
    store_point = {"x": 0, "y": 0}
    pickup_point = {"x": x, "y": 0}
    distance, fee = delivery_fee(store_point, pickup_point)
    if x <= 2:
        assert fee == 300
    elif x <= 5:
        assert fee == 500
    else:
        assert fee is None
    assert distance >= 0


verify()
