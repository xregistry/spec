"""Offline checks for the MQTT draft's URIs and request/reply envelopes."""

import json
from pathlib import Path
import re
from urllib.parse import quote, unquote, urlsplit

import pytest

from workingdrafts.federation.tools.federation_examples import FederationError, validate_xid


DRAFT = (Path(__file__).resolve().parents[2] / "bindings" / "mqtt.md").read_text(
    encoding="utf-8"
)
BASE = "site/100% ready"
BROKER = "mqtts://broker.example.com"
SERVICES = {"capabilities", "capabilitiesoffered", "model", "modelsource", "export", "discovery"}


def navigation_request(uri, bases):
    """Translate a navigation example in a known broker and view context."""
    if any(ord(char) <= 32 for char in uri) or "?" in uri or "#" in uri:
        raise ValueError("Invalid navigation URI")
    parsed = urlsplit(uri)
    if parsed.scheme != "mqtts" or parsed.netloc != "broker.example.com":
        raise ValueError("Unauthorized broker")
    raw = parsed.path
    levels = [unquote(level, errors="strict") for level in raw[1:].split("/")]
    if not raw.startswith("/") or any("/" in level or level in (".", "..") for level in levels):
        raise ValueError("Invalid topic level")
    if raw != "/" + "/".join(quote(level, safe="") for level in levels):
        normalized = re.sub(r"%[0-9a-fA-F]{2}", lambda m: m[0].upper(), raw)
        if normalized != "/" + "/".join(quote(level, safe="") for level in levels):
            raise ValueError("Noncanonical topic path")
    topic = "/".join(levels)
    if any(char in topic for char in "\x00+#") or len(topic.encode("utf-8")) > 65535:
        raise ValueError("Invalid MQTT topic")
    matches = []
    for base in bases:
        prefix = base + "/"
        if not topic.startswith(prefix):
            continue
        route, _, suffix = topic[len(prefix):].partition("/")
        if route in SERVICES:
            if suffix != "read":
                continue
        else:
            if route == "document":
                action, _, target = suffix.partition("/")
            else:
                action, target = route, suffix
            if action != "read":
                continue
            parts = target.split("/")
            collection = len(parts) in (1, 3) or len(parts) == 5 and parts[-1] == "versions"
            if route == "document" and len(parts) not in (4, 6):
                continue
            if target:
                try:
                    validate_xid("/" + target, collection=collection)
                except FederationError:
                    continue
            elif route != "read" or not topic.endswith("/"):
                continue
        matches.append(base)
    if len(matches) != 1:
        raise ValueError("Unauthorized read route")
    return topic, {}


@pytest.mark.parametrize("route", [
    "read/",
    "read/discovery/Main",
    "read/document/Main",
    "read/documents/Main/assets/item/versions/V2",
    "document/read/documents/Main/assets/item",
    "document/read/documents/Main/assets/item/versions/V2",
    "model/read",
    "capabilities/read",
])
def test_direct_navigation_keeps_route_root_slash_and_exact_xid(route):
    assert navigation_request(f"{BROKER}/site/100%25%20ready/{route}", [BASE]) == (
        f"{BASE}/{route}", {},
    )


@pytest.mark.parametrize("route", [
    "site/100%25%20ready/delete/documents/Main",
    "site/100%25%20ready/document/replace/documents/Main/assets/item",
    "site/100%25%20ready/modelsource/replace",
    "site/100%25%20ready/model/read/",
    "site/100%25%20ready/model/read/document",
    "site/100%25%20ready/unknown/read",
    "site/100%25%20ready/document/read/documents/Main/assets",
    "site/100%25%20ready/document/read/documents/Main/assets/item/meta",
    "site/100%25%20ready/read",
    "site/100%25%20ready/read/../documents",
    "site/100%25%20ready/read/%2E%2E/documents",
    "site/100%25%20ready/read/documents%2FMain",
    "site/100%25%20ready/read/?",
    "site/100%25%20ready/model/read?arg=abc",
    "site/100%25%20ready/read/#",
])
def test_navigation_rejects_invalid_read_routes(route):
    with pytest.raises(ValueError):
        navigation_request(BROKER + "/" + route, [BASE])


def test_navigation_rejects_a_read_under_multiple_authorized_bases():
    uri = f"{BROKER}/site/100%25%20ready/document/read/documents/Main/assets/item"
    with pytest.raises(ValueError, match="Unauthorized read route"):
        navigation_request(uri, [BASE, BASE + "/document"])


@pytest.fixture
def root_read():
    examples = DRAFT.split("\n## Read Examples\n", 1)[1].split("\n## ", 1)[0]
    packets = (json.loads(body) for body in re.findall(r"^```json\n(.*?)\n```$", examples, re.M | re.S))
    return next(packet for packet in packets if packet.get("topic") == "registries/supplier/read/")


def request_arguments(payload, properties):
    """Check the content properties before decoding the example payload."""
    expected = {"contenttype": "application/json", "payloadformatindicator": 1} if payload else {}
    if properties != expected:
        raise ValueError("Invalid content properties in request envelope")
    return json.loads(payload.decode("utf-8")) if payload else {}


def test_published_empty_root_read_matches_json_empty_object(root_read):
    root = root_read
    assert root["payload"] == ""
    properties = {
        name: root[name] for name in ("contenttype", "payloadformatindicator") if name in root
    }
    assert request_arguments(root["payload"].encode("utf-8"), properties) == request_arguments(
        b"{}", {"contenttype": "application/json", "payloadformatindicator": 1},
    ) == {}
    assert root["userproperties"] == [["__protVer", "1.0"]]


@pytest.mark.parametrize("properties", [
    {"contenttype": "application/json"},
    {"payloadformatindicator": 1},
    {"contenttype": "application/json", "payloadformatindicator": 1},
])
def test_empty_request_with_content_properties_fails_envelope_validation(properties):
    with pytest.raises(ValueError, match="Invalid content properties in request envelope"):
        request_arguments(b"", properties)
