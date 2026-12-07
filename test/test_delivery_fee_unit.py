"""配送费距离边界的独立单元测试（12 条用例）。"""

import math
import unittest

from app.map_points import delivery_fee


class DeliveryFeeTests(unittest.TestCase):
    def check_fee(self, x, y, expected_distance, expected_fee):
        distance, fee = delivery_fee({"x": 0, "y": 0}, {"x": x, "y": y})
        self.assertTrue(math.isclose(distance, expected_distance, abs_tol=1e-12))
        self.assertEqual(fee, expected_fee)

    def test_zero_distance(self):
        self.check_fee(0, 0, 0, 300)

    def test_one_kilometre(self):
        self.check_fee(1, 0, 1, 300)

    def test_below_two(self):
        self.check_fee(1.999, 0, 1.999, 300)

    def test_exactly_two(self):
        self.check_fee(2, 0, 2, 300)

    def test_above_two(self):
        self.check_fee(2.001, 0, 2.001, 500)

    def test_three_four_triangle(self):
        self.check_fee(3, 4, 5, 500)

    def test_below_five(self):
        self.check_fee(4.999, 0, 4.999, 500)

    def test_exactly_five(self):
        self.check_fee(5, 0, 5, 500)

    def test_above_five(self):
        self.check_fee(5.001, 0, 5.001, None)

    def test_negative_coordinates(self):
        self.check_fee(-3, -4, 5, 500)

    def test_store_pickup_symmetry(self):
        forward = delivery_fee({"x": 1, "y": 2}, {"x": 4, "y": 6})
        reverse = delivery_fee({"x": 4, "y": 6}, {"x": 1, "y": 2})
        self.assertEqual(forward, reverse)

    def test_large_distance(self):
        self.check_fee(6, 8, 10, None)


if __name__ == "__main__":
    unittest.main()
