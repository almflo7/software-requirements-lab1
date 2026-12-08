"""已确认原代码缺陷的回归用例；由用户执行。"""

import tempfile
import unittest
from pathlib import Path

from app.checkout import confirm_checkout, create_order
from app.cli import seed_demo
from app.db import connect
from app.delivery import assign_courier
from app.fulfillment import finish_preparation, respond_merchant
from app.payment import apply_payment_result, start_payment
from app.ui.data import UiData


class RepairedBehaviorTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.path = Path(temporary.name) / "repairs.sqlite3"
        seed_demo(self.path)

    def make_order(self):
        quote = confirm_checkout(self.path, "customer-demo", "cart-demo", "address-demo")
        return create_order(self.path, "customer-demo", quote.confirmation_id).order_id

    def test_payment_failure_without_reason_gets_message(self):
        order_id = self.make_order()
        start_payment(self.path, "customer-demo", order_id, "repair-payment")
        result = apply_payment_result(self.path, "repair-payment", False, "   ")
        self.assertEqual(result.payment_result, "failed")
        with connect(self.path) as connection:
            reason = connection.execute(
                "SELECT failure_reason FROM payment_records WHERE request_id = 'repair-payment'"
            ).fetchone()[0]
        self.assertEqual(reason, "支付失败，请重试")

    def test_cancelled_task_is_absent_from_courier_list(self):
        order_id = self.make_order()
        start_payment(self.path, "customer-demo", order_id, "repair-paid")
        apply_payment_result(self.path, "repair-paid", True)
        respond_merchant(self.path, "merchant-demo", order_id, True)
        finish_preparation(self.path, "merchant-demo", order_id)
        assign_courier(self.path, "admin-demo", order_id, "courier-demo")
        courier_data = UiData(self.path, "courier-demo")
        self.assertIn(order_id, [task["order_id"] for task in courier_data.tasks()])
        with connect(self.path) as connection:
            connection.execute("UPDATE orders SET status = 'cancelled' WHERE id = ?", (order_id,))
        self.assertNotIn(order_id, [task["order_id"] for task in courier_data.tasks()])


if __name__ == "__main__":
    unittest.main()
