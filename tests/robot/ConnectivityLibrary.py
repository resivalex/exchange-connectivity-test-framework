"""Robot Framework keywords: wire exchange simulator -> fake network -> gateway."""
from robot.api.deco import keyword

from exchange_simulator.feed import generate_feed
from exchange_simulator.ouch import OuchOrderEntry
from exchange_simulator.network import RetransmissionServer, deliver
from gateway.book import OrderBook
from gateway.gateway import Gateway


class ConnectivityLibrary:
    ROBOT_LIBRARY_SCOPE = "TEST"   # fresh state for every test case

    def __init__(self, spec_version="v1"):
        self.spec_version = spec_version
        self.faults = {"drop": set(), "duplicate": set(), "delay": {}}
        self.events = []

    @keyword("Exchange publishes synthetic feed")
    def exchange_publishes_feed(self, messages=50, seed=42):
        self.feed = generate_feed(int(messages), int(seed))
        self.exchange_book = OrderBook()   # truth: every message once, in order
        for p in self.feed:
            self.exchange_book.apply(p.msg)
        self.retransmission_server = RetransmissionServer(self.feed)
        self.gateway = Gateway(self.spec_version, retransmission_server=self.retransmission_server,
                               order_entry=OuchOrderEntry(self.exchange_book.best_bid(),
                                                        self.exchange_book.best_ask()))

    @keyword("Network drops packet ${seq}")
    def drop(self, seq):
        self.faults["drop"].add(int(seq))

    @keyword("Network duplicates packet ${seq}")
    def duplicate(self, seq):
        self.faults["duplicate"].add(int(seq))

    @keyword("Network delays packet ${seq} by ${n} packets")
    def delay(self, seq, n):
        self.faults["delay"][int(seq)] = int(n)

    @keyword("Gateway receives the feed")
    def receive(self):
        for packet in deliver(self.feed, **self.faults):
            self.gateway.on_packet(packet)

    @keyword("Gateway book should match exchange book")
    def book_matches(self):
        got, want = self.gateway.book.orders, self.exchange_book.orders
        if got != want:
            diff = {oid: (got.get(oid), want.get(oid))
                    for oid in got.keys() | want.keys() if got.get(oid) != want.get(oid)}
            raise AssertionError(f"Book corrupted. order_id: (gateway, exchange) -> {diff}")

    @keyword("Gateway should have requested ${count:\\d+} retransmission${s:s?}")
    def retransmissions(self, count, s=""):
        if len(self.retransmission_server.requests) != int(count):
            raise AssertionError(f"Expected {count} re-requests, got {self.retransmission_server.requests}")

    @keyword("Gateway sends marketable buy order")
    def send_buy(self, qty=100):
        self.events = self.gateway.send_order("ORD1", "B", self.exchange_book.best_ask(), int(qty))

    @keyword("Order should be ${status}")
    def order_status(self, status):
        types = [e["type"].lower() for e in self.events]
        if status.lower() not in types:
            raise AssertionError(f"Order not {status}; got {types}")
