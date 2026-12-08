"""Run the same three inputs against a selected project copy."""

import argparse
import sys
import tempfile
from pathlib import Path


parser = argparse.ArgumentParser()
parser.add_argument("module_root", type=Path)
args = parser.parse_args()
sys.path.insert(0, str(args.module_root.resolve()))

from app.access import mask_phone  # noqa: E402
from app.after_sales import apply_refund_result  # noqa: E402
from app.checkout import confirm_checkout, create_order  # noqa: E402
from app.cli import seed_demo  # noqa: E402
from app.identity import disable_store  # noqa: E402
from app.map_points import delivery_fee  # noqa: E402
from app.payment import apply_payment_result, start_payment  # noqa: E402


print("S1:", repr(mask_phone("13812345678")))
print("S2:", delivery_fee({"x": 0, "y": 0}, {"x": 2, "y": 0})[1])

with tempfile.TemporaryDirectory() as temporary:
    path = Path(temporary) / "seed.sqlite3"
    seed_demo(path)
    token = confirm_checkout(path, "customer-demo", "cart-demo", "address-demo").confirmation_id
    order_id = create_order(path, "customer-demo", token).order_id
    start_payment(path, "customer-demo", order_id, "paid")
    apply_payment_result(path, "paid", True)
    disable_store(path, "admin-demo", "store-demo", (order_id,))
    try:
        result = apply_refund_result(path, order_id, True)
        print("S3:", result.result)
    except Exception as error:  # Capture the seeded failure for the experiment record.
        print("S3:", type(error).__name__, str(error))
