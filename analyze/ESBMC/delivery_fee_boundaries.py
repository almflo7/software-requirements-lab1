"""ESBMC 输入：保留配送费函数体，逐一检查固定边界值。"""

import math


def delivery_fee(store_point, pickup_point):
    distance = math.hypot(store_point["x"] - pickup_point["x"],
                          store_point["y"] - pickup_point["y"])
    return distance, 300 if distance <= 2 else 500 if distance <= 5 else None


store = {"x": 0, "y": 0}
assert delivery_fee(store, {"x": 0, "y": 0})[1] == 300
assert delivery_fee(store, {"x": 2, "y": 0})[1] == 300
assert delivery_fee(store, {"x": 3, "y": 0})[1] == 500
assert delivery_fee(store, {"x": 5, "y": 0})[1] == 500
assert delivery_fee(store, {"x": 6, "y": 0})[1] is None
