"""Deterministic ITCH-like feed. Types: A = Add, E = Executed, X = Cancel (partial), D = Delete."""
import random
from dataclasses import dataclass


@dataclass(frozen=True)
class Packet:
    seq: int   # explicit in MoldUDP64, implicit in SoupBinTCP
    msg: dict


def generate_feed(n=50, seed=42):
    """Same seed, same feed."""
    rnd = random.Random(seed)
    live = {}  # order_id -> remaining qty
    msgs, next_id = [], 1
    while len(msgs) < n:
        kind = rnd.choice(["add", "add", "execute", "cancel", "delete"]) if live else "add"
        if kind == "add":
            side = rnd.choice("BS")
            price = 100 - rnd.randint(1, 5) if side == "B" else 100 + rnd.randint(1, 5)
            qty = rnd.choice([100, 200, 300])
            msgs.append({"type": "A", "order_id": next_id, "side": side, "price": price, "qty": qty})
            live[next_id] = qty
            next_id += 1
            continue
        oid = rnd.choice(sorted(live))
        if kind == "delete":
            msgs.append({"type": "D", "order_id": oid})
            del live[oid]
        else:
            qty = min(100, live[oid])
            msgs.append({"type": "E" if kind == "execute" else "X", "order_id": oid, "qty": qty})
            live[oid] -= qty
            if not live[oid]:
                del live[oid]
    return [Packet(i + 1, m) for i, m in enumerate(msgs)]
