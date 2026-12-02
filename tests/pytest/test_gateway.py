import pytest

from exchange_simulator.feed import generate_feed
from exchange_simulator.network import RetransmissionServer, deliver
from gateway.book import OrderBook
from gateway.gateway import Gateway


def reference_book(feed):
    book = OrderBook()
    for p in feed:
        book.apply(p.msg)
    return book.orders


def run(spec_version, feed, **faults):
    gw = Gateway(spec_version, retransmission_server=RetransmissionServer(feed))
    for p in deliver(feed, **faults):
        gw.on_packet(p)
    return gw.book.orders


def test_feed_is_deterministic():
    assert generate_feed(seed=7) == generate_feed(seed=7)


@pytest.mark.parametrize("faults, expected_seqs", [
    ({"drop": {2}}, [1, 3, 4, 5]),
    ({"duplicate": {2}}, [1, 2, 2, 3, 4, 5]),
    ({"delay": {2: 2}}, [1, 3, 4, 2, 5]),
])
def test_transport_faults(faults, expected_seqs):
    feed = generate_feed(5)
    assert [p.seq for p in deliver(feed, **faults)] == expected_seqs


def test_clean_feed_builds_correct_book(spec_version, feed):
    assert run(spec_version, feed) == reference_book(feed)


@pytest.mark.parametrize("faults", [
    pytest.param({"drop": {10}}, id="lost"),
    pytest.param({"duplicate": {10}}, id="duplicate"),
    pytest.param({"delay": {39: 3}}, id="late-after-retransmission"),
])
def test_v2_survives_network_faults(spec_version, feed, faults):
    if spec_version != "v2":
        pytest.skip("v1 runs over TCP: no loss, duplication or reordering")
    assert run(spec_version, feed, **faults) == reference_book(feed)
