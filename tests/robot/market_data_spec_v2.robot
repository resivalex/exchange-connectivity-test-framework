*** Settings ***
Documentation     Is the gateway ready for the new exchange spec? v1 = ITCH over SoupBinTCP, v2 = ITCH over MoldUDP64 multicast. Tags: v1/v2 = spec version, smoke = PR check, negative = fault injection, spec:* = spec section.
Library           ConnectivityLibrary.py    ${SPEC_VERSION}

*** Variables ***
${SPEC_VERSION}    v1

*** Test Cases ***
Order Book Is Built From A Clean Feed
    [Documentation]    Spec: ITCH 5.0 §4 Add / Execute / Cancel / Delete
    [Tags]    smoke    v1    v2    spec:ITCH-4
    Given exchange publishes synthetic feed
    When gateway receives the feed
    Then gateway book should match exchange book

Marketable Order Is Accepted And Executed
    [Documentation]    Spec: OUCH §2 Accepted / Executed
    [Tags]    smoke    v1    v2    spec:OUCH-2
    Given exchange publishes synthetic feed
    When gateway sends marketable buy order
    Then order should be accepted
    And order should be executed

Lost Packet Is Recovered Via Retransmission
    [Documentation]    Spec: MoldUDP64 §gap detection and re-request
    [Tags]    v2    negative    spec:MoldUDP64-gap
    Given exchange publishes synthetic feed
    And network drops packet 10
    When gateway receives the feed
    Then gateway should have requested 1 retransmission
    And gateway book should match exchange book

Duplicate Packet Is Ignored
    [Documentation]    Spec: MoldUDP64 §sequence numbers
    [Tags]    v2    negative    spec:MoldUDP64-seq
    Given exchange publishes synthetic feed
    And network duplicates packet 10
    When gateway receives the feed
    Then gateway should have requested 0 retransmissions
    And gateway book should match exchange book

Late Packet After Retransmission Is Ignored
    [Documentation]    Spec: MoldUDP64 §gap - a "lost" packet may still arrive late
    [Tags]    v2    negative    spec:MoldUDP64-gap
    Given exchange publishes synthetic feed
    # Packet 39 = Execute on order 12. Gateway sees 40 first, re-requests 39, then the late original 39 must be ignored.
    And network delays packet 39 by 3 packets
    When gateway receives the feed
    Then gateway should have requested 1 retransmission
    And gateway book should match exchange book
