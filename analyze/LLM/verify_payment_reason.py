"""Reproduce the source-only model's empty payment failure reason."""

import tempfile
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "software-requirements-lab1" / "code"))

from app.checkout import confirm_checkout, create_order
from app.cli import seed_demo
from app.db import connect
from app.payment import apply_payment_result, start_payment


with tempfile.TemporaryDirectory() as directory:
    path = Path(directory) / "verify.sqlite3"
    seed_demo(path)
    confirmation = confirm_checkout(path, "customer-demo", "cart-demo", "address-demo")
    order = create_order(path, "customer-demo", confirmation.confirmation_id)
    start_payment(path, "customer-demo", order.order_id, "empty-reason")
    outcome = apply_payment_result(path, "empty-reason", False)
    with connect(path) as connection:
        payment = connection.execute(
            "SELECT result, failure_reason FROM payment_records WHERE request_id = ?",
            ("empty-reason",),
        ).fetchone()
        status = connection.execute(
            "SELECT status FROM orders WHERE id = ?", (order.order_id,)
        ).fetchone()[0]
    print("payment_result:", outcome.payment_result)
    print("payment_record:", tuple(payment))
    print("order_status:", status)
