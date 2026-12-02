class OrderBook:
    """Order-by-order book built from ITCH messages."""

    def __init__(self):
        self.orders = {}  # order_id -> {side, price, qty}

    def apply(self, msg):
        oid = msg["order_id"]
        if msg["type"] == "A":
            self.orders[oid] = {"side": msg["side"], "price": msg["price"], "qty": msg["qty"]}
            return
        if oid not in self.orders:
            return  # unknown order: ignore (real gateway logs it)
        if msg["type"] == "D":
            del self.orders[oid]
            return
        self.orders[oid]["qty"] -= msg["qty"]  # E and X both reduce qty
        if self.orders[oid]["qty"] <= 0:
            del self.orders[oid]

    def best_bid(self):
        return max((o["price"] for o in self.orders.values() if o["side"] == "B"), default=None)

    def best_ask(self):
        return min((o["price"] for o in self.orders.values() if o["side"] == "S"), default=None)
