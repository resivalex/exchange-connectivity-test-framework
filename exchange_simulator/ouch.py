"""Tiny OUCH-like order entry: every order is Accepted, marketable ones are Executed."""


class OuchOrderEntry:
    def __init__(self, best_bid, best_ask):
        self.best_bid, self.best_ask = best_bid, best_ask

    def enter_order(self, token, side, price, qty):
        events = [{"type": "Accepted", "token": token}]
        crosses = price >= self.best_ask if side == "B" else price <= self.best_bid
        if crosses:
            fill = self.best_ask if side == "B" else self.best_bid
            events.append({"type": "Executed", "token": token, "price": fill, "qty": qty})
        return events
