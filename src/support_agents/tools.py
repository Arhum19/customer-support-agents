"""Tools the system can use. They only read, and only the signed-in customer's own orders."""
import json
from pathlib import Path


class OrderTool:
    def __init__(self, orders_file: Path):
        self.orders = json.loads(orders_file.read_text(encoding="utf-8"))

    def for_customer(self, customer_id: str) -> list[dict]:
        # customer_id comes from the signed login token, never from the LLM or the message text.
        return [
            {"order_id": order_id, **{k: v for k, v in order.items() if k != "customer_id"}}
            for order_id, order in self.orders.items() if order["customer_id"] == customer_id
        ]
