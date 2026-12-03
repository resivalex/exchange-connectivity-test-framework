# Exchange connectivity test framework

**The exchange ships a new spec. Is our gateway ready?**

Minimal skeleton of a connectivity test framework. Python + Robot Framework scenarios run against the current spec (v1) and the new one (v2) side by side, so the gateway team sees what breaks before go-live.

## The change under test

| | v1 (today) | v2 (new spec) |
|---|---|---|
| Transport | ITCH over SoupBinTCP | ITCH over MoldUDP64 multicast |
| Delivery | Reliable, ordered | Packets may be lost, duplicated, reordered |
| Gateway must | Apply messages | Track sequence numbers, drop duplicates, re-request gaps |

Example change used in this demo: market data moving from TCP to multicast. The same pattern applies to any mandatory spec change (see below).

## A scenario

```robotframework
Late Packet After Retransmission Is Ignored
    [Documentation]    Spec: MoldUDP64 §gap - a "lost" packet may still arrive late
    [Tags]    v2    negative    spec:MoldUDP64-gap
    Given exchange publishes synthetic feed
    And network delays packet 39 by 3 packets
    When gateway receives the feed
    Then gateway should have requested 1 retransmission
    And gateway book should match exchange book
```

- Gateway sees packet 40 before 39, re-requests 39.
- Original 39 arrives late and is applied twice. Book corrupted.
- Result: v1 green, v2 red. **Caught before go-live.**

**CI matrix:** v1 green, v2 red.

![CI matrix](docs/ci-matrix.png)

**Failed scenario** in the [published Robot log](https://resivalex.github.io/exchange-connectivity-test-framework/robot-v2/log.html):

![Failed step](docs/failed-step.png)

## Architecture

```mermaid
flowchart TD
    spec["Exchange spec"] --> robot["Robot scenarios"]
    robot --> lib["Keyword library (Python)"]
    lib --> gw["Gateway v1 | v2"]
    gw <-- "feed + faults / orders (OUCH)" --> sim["Exchange simulator"]
```

| Path | Role |
|---|---|
| `exchange_simulator/feed.py` | Deterministic ITCH-like feed: Add, Execute, Cancel, Delete. Fixed seed. |
| `exchange_simulator/network.py` | In-memory network: drop, duplicate, reorder. Retransmission server. |
| `exchange_simulator/ouch.py` | OUCH-like order entry: Accepted, Executed. |
| `gateway/` | Python stand-in for the production C++ gateway. Spec flag `v1` / `v2` (`SPEC_VERSION`). |
| `tests/robot/` | Scenarios tagged by spec section. Keywords in Python. |
| `tests/pytest/` | Unit tests: fixtures, parametrize. |
| `.github/workflows/` | Matrix v1 × v2. PR: smoke. main: full. Reports to Pages. |

Out of scope: real sockets, binary ITCH/FIX parsing.

## Run

```bash
python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt
SPEC_VERSION=v2 pytest
robot --pythonpath . --variable SPEC_VERSION:v2 --include v2 --outputdir results/v2 tests/robot
```

- Use `v1` instead of `v2` for the current spec.
- Smoke only: `--include smokeANDv2`.
- One-line fix: see comment in `gateway/gateway.py`.

## Other changes it is built to catch

- **Transport:** TCP → multicast, new recovery flow (this demo).
- **Fields:** renamed, widened (32 → 64-bit IDs), new message types.
- **Granularity:** tick size, decimals, lot size, timestamp precision.
- **Sync ↔ async:** synchronous response becomes ack + later execution report.
- **Session rules:** login, heartbeat, throttling.

## GitHub setup

- Settings → Pages → Source: **GitHub Actions**.
- Reports: `https://<user>.github.io/exchange-connectivity-test-framework/`.
- Each run also uploads the Robot report as an artifact.
