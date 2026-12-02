"""Python stand-in for the production C++ gateway. Models only what the spec change touches.

v1: ITCH over SoupBinTCP. Ordered and lossless: just apply.
v2: ITCH over MoldUDP64 multicast. Lossy: drop duplicates, re-request gaps.
"""
from gateway.book import OrderBook


class Gateway:
    def __init__(self, spec_version, retransmission_server=None, order_entry=None):
        self.spec_version = spec_version
        self.retransmission_server = retransmission_server
        self.order_entry = order_entry
        self.book = OrderBook()
        self.expected_seq = 1
        self.received_seqs = set()

    def on_packet(self, packet):
        if self.spec_version == "v1":
            self.book.apply(packet.msg)
            return

        if packet.seq in self.received_seqs:  # duplicate
            return
        if packet.seq > self.expected_seq:    # gap
            for missed in self.retransmission_server.request(self.expected_seq, packet.seq):
                self.book.apply(missed.msg)
                # DEMO BUG: missed.seq is not recorded, so a late original is applied twice. Fix: self.received_seqs.add(missed.seq)
        self.received_seqs.add(packet.seq)
        self.book.apply(packet.msg)
        self.expected_seq = max(self.expected_seq, packet.seq + 1)

    def send_order(self, token, side, price, qty):
        """token: OUCH client order id."""
        return self.order_entry.enter_order(token, side, price, qty)
