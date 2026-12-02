"""In-memory network with per-scenario faults."""


def deliver(packets, drop=(), duplicate=(), delay=None):
    """Return packets in the order the gateway will see them.

    drop:      seqs that never arrive
    duplicate: seqs that arrive twice
    delay:     {seq: n} - packet arrives n positions late (reordering)
    """
    out = []
    for p in packets:
        if p.seq in drop:
            continue
        out.append(p)
        if p.seq in duplicate:
            out.append(p)
    for seq, n in (delay or {}).items():
        i = next(i for i, p in enumerate(out) if p.seq == seq)
        out.insert(i + n, out.pop(i))
    return out


class RetransmissionServer:
    """MoldUDP64 re-request server: gateway asks for [start, end) again."""

    def __init__(self, packets):
        self.store = {p.seq: p for p in packets}
        self.requests = []

    def request(self, start, end):
        self.requests.append((start, end))
        return [self.store[s] for s in range(start, end)]
