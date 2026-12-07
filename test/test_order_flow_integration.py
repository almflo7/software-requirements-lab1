"""临时 SQLite 上的完整下单付款集成测试。"""

import tempfile
import unittest
from pathlib import Path

from app.catalog import change_cart_quantity, create_cart
from app.checkout import confirm_checkout, create_order
from app.cli import seed_demo
from app.db import connect
from app.identity import save_address
from app.payment import apply_payment_result, start_payment


class OrderFlowIntegrationTests(unittest.TestCase):
    def test_cart_address_checkout_order_and_payment(self):
        # 涉及 cli、db、catalog、identity、map_points（由 checkout 调用）、
        # checkout、payment；每次创建全新数据库，绝不使用项目演示数据库。
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "order-flow.sqlite3"
            seed_demo(database)
            cart_id = create_cart(database, "customer-demo", "store-demo")
            self.assertEqual(cart_id, "cart-demo")
            change_cart_quantity(database, "customer-demo", cart_id, "item-demo", 1)
            address_id = save_address(
                database, "customer-demo", "测试顾客", "13800000001",
                "学则路取件点", "campus", pickup_point_id="pickup-xueze",
            )
            quote = confirm_checkout(database, "customer-demo", cart_id, address_id)
            self.assertEqual(quote.food_amount_cents, 2000)
            self.assertEqual(quote.delivery_fee_cents, 300)  # 取餐点 x=3，取件点 x=1
            self.assertEqual(quote.total_amount_cents, 2300)
            self.assertIsNotNone(quote.confirmation_id)

            created = create_order(database, "customer-demo", quote.confirmation_id)
            self.assertEqual(created.status, "pending_payment")
            self.assertEqual(created.total_amount_cents, 2300)
            self.assertFalse(created.reused)
            repeated = create_order(database, "customer-demo", quote.confirmation_id)
            self.assertEqual(repeated.order_id, created.order_id)
            self.assertTrue(repeated.reused)

            pending = start_payment(database, "customer-demo", created.order_id, "request-test")
            self.assertEqual(pending.payment_result, "pending")
            paid = apply_payment_result(database, "request-test", True)
            self.assertEqual(paid.payment_result, "succeeded")
            self.assertEqual(paid.order_status, "awaiting_merchant")
            self.assertFalse(paid.refund_pending)

            with connect(database) as connection:
                order = connection.execute(
                    "SELECT status, total_amount_cents, distance_km_snapshot "
                    "FROM orders WHERE id = ?", (created.order_id,),
                ).fetchone()
                self.assertEqual(order["status"], "awaiting_merchant")
                self.assertEqual(order["total_amount_cents"], 2300)
                self.assertEqual(order["distance_km_snapshot"], 2.0)
                stock = connection.execute(
                    "SELECT available_quantity FROM menu_items WHERE id = 'item-demo'"
                ).fetchone()[0]
                self.assertEqual(stock, 4)
                self.assertEqual(connection.execute(
                    "SELECT COUNT(*) FROM orders WHERE id = ?", (created.order_id,)
                ).fetchone()[0], 1)
                self.assertEqual(connection.execute(
                    "SELECT COUNT(*) FROM payment_records WHERE request_id = 'request-test' "
                    "AND result = 'succeeded'"
                ).fetchone()[0], 1)


if __name__ == "__main__":
    unittest.main()
