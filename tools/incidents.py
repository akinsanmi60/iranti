# -*- coding: utf-8 -*-
"""The dated incidents behind the timeline, and the root causes that recur.

One definition, three consumers: the social preview image
(assets/social-preview.py), the website hero (via tools/build_catalog.py ->
web/data/library.json), and anything else that needs to draw the same picture.
If a date or a loss changes here, every rendering of it changes.

Each incident is (year, month, label, loss in $M, label_on_chart). A loss of
0.0 means no funds were lost — Wormhole was caught before exploitation and
Multichain's figure is disputed, so neither carries a number here.

Losses are the headline reported figures and are deliberately coarse: this is a
chart axis, not a citation. The cited, qualified figures live in the precedent
libraries, and docs/precedents.md shows each with its source.
"""

# (year, month, label, loss $M, show_label_on_chart)
EVENTS = [
    (2017,  7, "Parity #1",     34.0,  1),
    (2017, 11, "Parity #2",    150.0,  1),
    (2021,  2, "Furucombo",     14.0,  0),
    (2021,  3, "PAID",          27.4,  0),
    (2022,  2, "Wormhole",       0.0,  1),
    (2022,  3, "Ronin",        620.0,  1),
    (2022,  4, "Beanstalk",    182.0,  0),
    (2022,  6, "Harmony",      100.0,  0),
    (2022,  8, "Nomad",        190.0,  1),
    (2022,  9, "Wintermute",   160.0,  0),
    (2022, 10, "Transit",       21.0,  0),
    (2022, 10, "TempleDAO",      2.3,  0),
    (2023,  5, "Tornado",        2.2,  0),
    (2023,  7, "Multichain",     0.0,  0),
    (2024,  1, "Socket",         3.3,  0),
    (2024,  7, "LI.FI",         10.0,  1),
    (2025,  4, "UPCX",          70.0,  1),
    (2026,  5, "Bankr",          0.17, 1),
]

# The point of the picture: the same root cause, years apart.
# (from year, from month, to year, to month, arc height, label)
ARCS = [
    (2017,  7, 2022,  8, 168, "Uninitialised implementation"),
    (2022,  3, 2025,  4, 108, "Key or delegation left live"),
    (2022, 10, 2024,  7,  50, "Router holds the approvals"),
]

# Wormhole is drawn differently everywhere: it is the one incident here that
# was caught before anyone lost money ($10M bounty, Feb 2022).
CAUGHT_FIRST = "Wormhole"
