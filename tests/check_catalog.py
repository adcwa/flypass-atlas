"""Offline integrity checks for the embedded FlyPass catalogue. Python 3, standard library only."""
import json
import re
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse


def load_catalog():
    page = (Path(__file__).resolve().parents[1] / "index.html").read_text(encoding="utf-8")
    matches = re.findall(r'<script id="flypass-data" type="application/json">(.*?)</script>', page, re.S)
    assert len(matches) == 1
    return json.loads(matches[0])


def check_catalog(data):
    offers, sources, net = (data[key] for key in ("offers", "ref", "network"))
    names = set(net["names"])
    affiliations = list(net["affiliates"])
    assert all(key in net["alliances"] for key in net["affiliates"].values())
    for source, (_, url) in sources.items():
        parsed = urlparse(url)
        assert parsed.scheme == "https" and parsed.netloc, source
    for key, group in {**net["alliances"], **net["groups"]}.items():
        members = group["members"]
        assert len(set(members)) == len(members) and set(members) <= names, key
        assert group["src"] and set(group["src"]) <= sources.keys(), key
        if key in net["alliances"]:
            affiliations.extend(members)
    assert Counter(affiliations) == Counter(names)
    for i, offer in enumerate(offers, 1):
        assert offer["id"] == i
        assert offer.get("allianceFare") in net["alliances"] or offer["code"] in names, i
        scope = offer["coverage"]
        covered = set(scope["confirmed"])
        assert covered <= names and len(covered) == len(scope["confirmed"]), i
        assert scope["tier"] in {"官方", "渠道", "待核"}, i
        assert bool(covered) == (scope["tier"] != "待核"), i
        for entry in (scope, offer):
            assert entry["src"] and set(entry["src"]) <= sources.keys(), i
            assert entry["checked"] <= data["asof"], i
        for origin, destination, price, *_ in offer["legs"]:
            assert {origin, destination} <= data["geo"].keys() and price > 0, i
    # Regression tests for product-specific rules. Never infer these sets from membership.
    def operators(i):
        return set(offers[i - 1]["coverage"]["confirmed"])

    assert operators(42) == set("HU CN JD GS 8L PN GX UQ FU 9H Y8".split())
    assert operators(44) == operators(65) == {"ZH"}
    assert operators(4) == {"MU", "FM"}
    assert operators(61) == set("AC CA AI ET BR NH NZ SQ ZH TG UA".split())
    assert operators(61) < operators(62)
    assert operators(63) < operators(64)
    print(data["asof"], len(names), "airlines,", len(offers), "products")
    print(Counter(o["coverage"]["tier"] for o in offers))


if __name__ == "__main__":
    check_catalog(load_catalog())
