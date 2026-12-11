"""Keep the federation examples executable and byte-accurate."""

import base64
from copy import deepcopy
import json
from pathlib import Path
import re
from unittest.mock import Mock
from uuid import RFC_4122, UUID

import jsonschema
import pytest

from workingdrafts.federation.tools.federation_examples import (
    FederationError, execute_selected, select_label, select_profile, select_version, validate_profile,
    validate_xid,
)
from workingdrafts.federation.tools.federation_resolution_examples import (
    Source, check_composed_siblings, resolve_resource_read, select_composed_label,
)


def test_published_mqtt_example_selects_and_returns_exact_version_bytes():
    federation = Path(__file__).resolve().parents[1]
    draft = (federation.parent / "bindings" / "mqtt.md").read_text(encoding="utf-8")
    pattern = r"^```json\n(.*?)\n```$"
    intro, examples = draft.split("\n## Read Examples\n", 1)
    profiles = (json.loads(body) for body in re.findall(pattern, intro, re.M | re.S))
    profile = next(snippet for snippet in profiles if "binding" in snippet)
    selected = select_profile({"federationprofiles": [profile]}, {"mqtt"})
    examples = examples.split("\n## ", 1)[0]
    snippets = [json.loads(body) for body in re.findall(pattern, examples, re.M | re.S)]
    exchange = next(snippet for snippet in snippets if "request" in snippet)
    request, reply = exchange["request"], exchange["reply"]

    base = selected["parameters"]["topicbase"]
    assert request["topic"].startswith(base + "/document/read/")
    assert reply["topic"] == request["responsetopic"] != request["topic"]
    assert "responsetopic" not in reply
    correlation = bytes.fromhex(request["correlationdata"])
    identifier = UUID(bytes=correlation)
    assert identifier.variant == RFC_4122 and identifier.version == 4
    assert bytes.fromhex(reply["correlationdata"]) == correlation
    for packet in (request, reply):
        assert 1 <= packet["messageexpiryinterval"] <= 4294967295
        assert packet["userproperties"].count(["__protVer", "1.0"]) == 1
    assert reply["contenttype"] == "application/json" and reply["payloadformatindicator"] == 1
    assert "contenttype" not in request and "payloadformatindicator" not in request
    assert request["userproperties"] == [["__protVer", "1.0"]]
    assert reply["userproperties"] == [["__protVer", "1.0"], ["__stat", "200"]]

    target = validate_xid(request["topic"][len(base + "/document/read"):])
    assert request["payload"] == ""
    assert set(reply["payload"]) == {"result"}
    result = reply["payload"]["result"]
    assert result["origin"]["selectedxid"] == target
    assert result["origin"]["revision"] is None
    assert result["value"]["metadata"]["xid"] == target
    assert result["value"]["metadata"]["self"] == f"{selected['endpoint']}/{base}/read{target}"
    assert base64.b64decode(result["value"]["document"]["base64"], validate=True) == b"v2\n"
    errors = [
        snippet["error"]["code"]
        for snippet in snippets if isinstance(snippet, dict) and set(snippet) == {"error"}
    ]
    assert sorted(errors) == ["limit_exceeded", "not_found"]


def test_retained_selection_requests_labels_and_independent_contexts():
    request = SELECTION["requests"][0]
    assert request == {
        "operation": "collection", "target": "/documents/main/assets",
        "selector": {"label": "stage", "value": "PRODUCTION"},
    }
    assert select_label(
        SELECTION["labels"], request["selector"]["label"], request["selector"]["value"],
    )["assetid"] == "item"
    assert select_label(SELECTION["labels"], "note", "")["assetid"] == "item"
    with pytest.raises(FederationError) as missing:
        select_label(SELECTION["labels"], "stage", "prod*")
    assert missing.value.code == "not_found"
    assert SELECTION["requests"][1] == {
        "operation": "document", "target": "/documents/main/assets/item/versions/v1",
    }
    assert [(c["registryid"], c["endpoint"], c["xid"]) for c in SELECTION["contexts"]] == [
        ("first", "https://first.example.com/registry", "/documents/main/assets/item"),
        ("second", "https://second.example.com/registry", "/documents/main/assets/item"),
    ]
    resource = SELECTION["registry"]["documents"]["main"]["assets"]["item"]
    assert select_version(resource)["versionid"] == "v1"
    assert select_version(resource, "v2")["labels"] == {"stage": "development"}


@pytest.mark.parametrize("local_shadow", [True, False], ids=["unique-after-shadowing", "ambiguous-without-shadow"])
def test_published_selection_example_filters_after_resource_shadowing(local_shadow):
    collection = "/documents/main/assets"
    calls = []

    def resource(identifier, version, stage):
        return {
            "xid": collection + "/" + identifier, "assetid": identifier,
            "meta": {"defaultversionid": version},
            "versions": {version: {"versionid": version, "labels": {"stage": stage}}},
        }

    def source(name, entities):
        def read(operation, target):
            calls.append((name, operation, target))
            if target not in entities:
                raise FederationError("not_found", "Resource absent")
            entity = entities[target]
            if operation == "document":
                selected = select_version(entity)["versionid"]
                return f"source {name} version {selected}\n".encode()
            return entity
        return Source(name, read)

    local = source("Local", {collection + "/item": resource("item", "v1", "development")} if local_shadow else {})
    sources = [
        source("A", {collection + "/item": resource("item", "v2", "production")}),
        source("B", {collection + "/other": resource("other", "v7", "production")}),
    ]
    visible = [
        resolve_resource_read(collection + "/" + identifier, "entity", local, sources)
        for identifier in ("item", "other")
    ]
    effective = [{**select_version(item["value"]), **item["value"]} for item in visible]
    assert [item["origin"] for item in visible] == (["Local", "B"] if local_shadow else ["A", "B"])
    assert [select_version(item["value"])["versionid"] for item in visible] == (
        ["v1", "v7"] if local_shadow else ["v2", "v7"]
    )
    if local_shadow:
        selected = select_composed_label(effective, "stage", "production")
        assert selected["assetid"] == "other"
        assert ("A", "entity", collection + "/item") not in calls
        document = resolve_resource_read(selected["xid"], "document", local, sources)
        assert document == {
            "origin": "B", "target": collection + "/other", "value": b"source B version v7\n"
        }
    else:
        with pytest.raises(FederationError) as error:
            select_composed_label(effective, "stage", "production")
        assert error.value.code == "ambiguous"


@pytest.mark.parametrize("target", [
    None, "/documents/main/assets/Pump", "/documents/main/assets/pump/versions/v1",
])
def test_case_only_projected_siblings_are_ambiguous(target):
    projected = ["/documents/main/assets/Pump", "/documents/main/assets/pump"]
    with pytest.raises(FederationError) as error:
        check_composed_siblings(projected, target=target)
    assert error.value.code == "ambiguous"


def test_case_only_collision_is_reported_before_label_selection():
    visible = [
        {"xid": "/documents/main/assets/Pump", "labels": {"stage": "production"}},
        {"xid": "/documents/main/assets/pump", "labels": {"stage": "development"}},
    ]
    with pytest.raises(FederationError) as error:
        select_composed_label(visible, "stage", "production")
    assert error.value.code == "ambiguous"


def test_case_only_collision_leaves_unrelated_exact_lookup_unchanged():
    collection = "/documents/main/assets/"
    entities = {collection + name: {"xid": collection + name} for name in ("Pump", "pump", "Fan")}

    def read(operation, target):
        if target not in entities:
            raise FederationError("not_found", "Resource absent")
        return entities[target]

    local = Source("local", read)
    target = collection + "Fan"
    check_composed_siblings(entities, target=target)
    assert resolve_resource_read(target, "entity", local, [])["value"] == entities[target]
    target = collection + "PUMP"
    check_composed_siblings(entities, target=target)
    with pytest.raises(FederationError) as error:
        resolve_resource_read(target, "entity", local, [])
    assert error.value.code == "not_found"


def test_composition_policy_can_remove_case_only_collision():
    collection = "/documents/main/assets/"
    check_composed_siblings([collection + "Pump"])
    check_composed_siblings([collection + "Pump", collection + "SupplierPump"])
    check_composed_siblings([collection + "Pump", "/documents/other/assets/pump"])
    with pytest.raises(FederationError) as error:
        check_composed_siblings(
            ["/documents/Main", "/documents/main"], target=collection + "Pump",
        )
    assert error.value.code == "ambiguous"


# Independent baseline retained before sample-tree removal.
SELECTION = {'requests': [{'operation': 'collection',
               'target': '/documents/main/assets',
               'selector': {'label': 'stage', 'value': 'PRODUCTION'}},
              {'operation': 'document', 'target': '/documents/main/assets/item/versions/v1'}],
 'contexts': [{'registryid': 'first',
               'endpoint': 'https://first.example.com/registry',
               'xid': '/documents/main/assets/item'},
              {'registryid': 'second',
               'endpoint': 'https://second.example.com/registry',
               'xid': '/documents/main/assets/item'}],
 'labels': [{'assetid': 'item', 'labels': {'stage': 'production', 'note': ''}},
            {'assetid': 'other', 'labels': {'stage': 'development'}},
            {'assetid': 'unlabeled'}],
 'registry': {'documents': {'main': {'assets': {'item': {'assetid': 'item',
                                                         'meta': {'defaultversionid': 'v1'},
                                                         'versions': {'v1': {'versionid': 'v1',
                                                                             'labels': {'stage': 'production'}},
                                                                      'v2': {'versionid': 'v2',
                                                                             'labels': {'stage': 'development'}}}}}}}}}


@pytest.mark.parametrize(
    ("other", "supported", "binding", "message"),
    [
        pytest.param(
            {"binding": "example.extension", "endpoint": "/invalid", "priority": -1, "parameters": []},
            {"http"}, None, "Endpoint must be absolute", id="unsupported-malformed-fields",
        ),
    ],
)
def test_select_profile_filters_before_priority_and_parameter_validation(other, supported, binding, message):
    winner = {"binding": "http", "endpoint": "https://selected.example.test/nonroot/registry"}
    entry = {"federationprofiles": [deepcopy(other), winner]}
    before = deepcopy(entry)

    selected = select_profile(entry, supported, binding=binding)

    assert selected is winner
    assert selected == {"binding": "http", "endpoint": "https://selected.example.test/nonroot/registry"}
    assert entry == before
    # Real validation would reject the other entry. Selection must not validate it.
    with pytest.raises(FederationError) as raised:
        validate_profile(other)
    assert raised.value.code == "invalid_package"
    assert str(raised.value) == message


@pytest.mark.parametrize(
    ("selected_profile", "code", "message"),
    [
        pytest.param(
            {"binding": "oci", "endpoint": "oci://registry.example.test/catalog", "priority": 0},
            "invalid_package", "Missing or invalid OCI reference", id="selected-missing-reference",
        ),
    ],
)
def test_select_profile_does_not_fallback_after_selected_validation_error(selected_profile, code, message):
    alternate = {"binding": "http", "endpoint": "https://alternate.example.test/registry", "priority": 5}
    entry = {"federationprofiles": [deepcopy(selected_profile), alternate]}
    before = deepcopy(entry)
    assert validate_profile(alternate) is None

    with pytest.raises(FederationError) as raised:
        select_profile(entry, {"git", "http", "oci"})

    assert raised.value.code == code
    assert str(raised.value) == message
    assert entry == before
    assert alternate == {"binding": "http", "endpoint": "https://alternate.example.test/registry", "priority": 5}


@pytest.fixture
def bridge_entry():
    registry = Path(__file__).resolve().parents[2] / "models" / "registry"
    catalog = json.loads((registry / "samples" / "bridge-catalog.json").read_text(encoding="utf-8"))
    schema = json.loads((registry / "schemas" / "document-schema.json").read_text(encoding="utf-8"))
    jsonschema.Draft7Validator(schema, format_checker=jsonschema.FormatChecker()).validate(catalog)
    resource = catalog["categories"]["plant"]["registries"]["line3"]
    entry = resource["versions"][resource["meta"]["defaultversionid"]]
    entry["federationprofiles"].reverse()  # Prefer the relay but keep the native route eligible.
    return entry


@pytest.mark.parametrize("root", [{}, {"registryuri": "URN:example:plant:line3:registry"}])
def test_mqtt_relay_identity_mismatch_never_falls_back_to_opcua(bridge_entry, root):
    mqtt, opcua = bridge_entry["federationprofiles"]
    assert select_profile(bridge_entry, {"opcua"}) is opcua
    read_root = Mock(return_value=root)
    read = Mock()
    allow_relay = Mock(return_value=True)

    with pytest.raises(FederationError) as error:
        execute_selected(
            bridge_entry, {"mqtt", "opcua"}, read,
            read_root=read_root, allow_relay=allow_relay,
        )

    assert error.value.code == "integrity_error"
    allow_relay.assert_called_once_with(mqtt, bridge_entry["registryuri"])
    read_root.assert_called_once_with(mqtt)
    read.assert_not_called()


def test_identity_match_reads_the_target_only_after_checking_the_relay_root(bridge_entry):
    mqtt = bridge_entry["federationprofiles"][0]
    operations = Mock()
    operations.root.return_value = {"registryuri": bridge_entry["registryuri"]}
    operations.read.return_value = b"v7\n"

    result = execute_selected(
        bridge_entry, {"mqtt", "opcua"}, operations.read,
        expectedregistryuri=bridge_entry["registryuri"], read_root=operations.root,
        allow_relay=lambda profile, identity: profile is mqtt and identity == bridge_entry["registryuri"],
    )

    assert result == b"v7\n"
    assert [call[0] for call in operations.mock_calls] == ["root", "read"]
    operations.root.assert_called_once_with(mqtt)
    operations.read.assert_called_once_with(mqtt)


def test_via_without_registryuri_rejects_even_an_unselected_advertisement(bridge_entry):
    del bridge_entry["registryuri"]
    with pytest.raises(FederationError, match="via requires") as error:
        select_profile(bridge_entry, {"opcua"})
    assert error.value.code == "invalid_package"


def test_malformed_via_rejects_even_an_unselected_advertisement(bridge_entry):
    bridge_entry["federationprofiles"][0]["via"] = "urn:example:relay#fragment"
    with pytest.raises(FederationError, match="via must be an absolute URI") as error:
        select_profile(bridge_entry, {"opcua"})
    assert error.value.code == "invalid_package"


def test_xregurl_cannot_bypass_the_matching_http_relay_policy(bridge_entry):
    bridge_entry["xregurl"] = "https://relay.example.com/xreg"
    bridge_entry["federationprofiles"].append({
        "binding": "http", "endpoint": bridge_entry["xregurl"],
        "via": "urn:example:plant:relay",
    })
    allow_relay = Mock(return_value=False)
    with pytest.raises(FederationError, match="xregurl overlaps") as error:
        select_profile(bridge_entry, {"http"}, allow_relay=allow_relay)
    assert error.value.code == "invalid_package"
    allow_relay.assert_not_called()


def test_relay_without_route_authorization_is_not_contacted(bridge_entry):
    read_root, read = Mock(), Mock()
    with pytest.raises(FederationError) as error:
        execute_selected(bridge_entry, {"mqtt"}, read, read_root=read_root)
    assert error.value.code == "policy_denied"
    read_root.assert_not_called()
    read.assert_not_called()


def test_conflicting_identity_expectations_fail_before_target_access(bridge_entry):
    read_root, read = Mock(), Mock()
    allow_relay = Mock(return_value=True)
    with pytest.raises(FederationError, match="Caller and catalog") as error:
        execute_selected(
            bridge_entry, {"mqtt", "opcua"}, read, allow_relay=allow_relay,
            expectedregistryuri="urn:example:other", read_root=read_root,
        )
    assert error.value.code == "integrity_error"
    allow_relay.assert_not_called()
    read_root.assert_not_called()
    read.assert_not_called()


def test_caller_can_require_identity_on_a_legacy_catalog_entry(bridge_entry):
    _, opcua = bridge_entry["federationprofiles"]
    entry = {"federationprofiles": [opcua]}
    read_root = Mock(return_value={"registryuri": bridge_entry["registryuri"]})
    read = Mock(return_value=b"v1\n")

    assert execute_selected(
        entry, {"opcua"}, read,
        expectedregistryuri=bridge_entry["registryuri"], read_root=read_root,
    ) == b"v1\n"
    read_root.assert_called_once_with(opcua)
    read.assert_called_once_with(opcua)


def test_identity_check_preserves_the_root_read_failure(bridge_entry):
    failure = FederationError("unavailable", "Cannot read the Registry root")
    read_root, read = Mock(side_effect=failure), Mock()
    with pytest.raises(FederationError) as error:
        execute_selected(bridge_entry, {"opcua"}, read, read_root=read_root)
    assert error.value is failure
    read_root.assert_called_once_with(bridge_entry["federationprofiles"][1])
    read.assert_not_called()


@pytest.mark.parametrize("malformed", [None, "/relative", "urn:example:registry#fragment"])
def test_identity_check_rejects_a_malformed_reported_uri(bridge_entry, malformed):
    read_root, read = Mock(return_value={"registryuri": malformed}), Mock()
    with pytest.raises(FederationError, match="root registryuri") as error:
        execute_selected(bridge_entry, {"opcua"}, read, read_root=read_root)
    assert error.value.code == "invalid_package"
    read.assert_not_called()


@pytest.mark.parametrize("invalid", [None, "/relative", "urn:example:registry#fragment"])
def test_abstract_request_requires_an_absolute_fragment_free_expected_identity(invalid):
    federation = Path(__file__).resolve().parents[1]
    schema = json.loads((federation / "schemas" / "request.json").read_text(encoding="utf-8"))
    design = (federation / "design" / "design.md").read_text(encoding="utf-8")
    bridge = design.split("\n### Bridged access\n", 1)[1]
    read = json.loads(bridge.split("```json\n", 1)[1].split("```", 1)[0])
    validator = jsonschema.Draft202012Validator(schema)
    assert read["expectedregistryuri"] == "urn:example:plant:line3:registry"
    validator.validate(read)
    validator.validate({k: v for k, v in read.items() if k != "expectedregistryuri"})
    with pytest.raises(jsonschema.ValidationError):
        validator.validate({**read, "expectedregistryuri": invalid})


XID = "/documents/main/assets/item"
RESOURCE = {"xid": XID, "assetid": "item"}


def missing():
    return FederationError("not_found", "Resource absent")


@pytest.mark.parametrize("owner", ["consumer", "producer"])
@pytest.mark.parametrize("target,returned_xid", [
    ("/documents/main/assets/%69tem", XID),
    (XID, "/documents/%6Dain/assets/item"),
])
def test_resolution_compares_decoded_xids_without_rewriting_metadata(owner, target, returned_xid):
    metadata = {**RESOURCE, "xid": returned_xid}
    read = Mock(return_value=metadata)
    local = Source("local", read, {"federation": {"resolution": owner}})
    result = resolve_resource_read(target, "entity", local, [])
    assert result == {"origin": "local", "target": target, "value": metadata}
    assert result["value"]["xid"] == returned_xid
    read.assert_called_once_with("entity", target)


@pytest.mark.parametrize("owner", ["consumer", "producer"])
def test_resolution_rejects_case_only_xid_mismatch(owner):
    read = Mock(return_value={**RESOURCE, "xid": "/documents/main/assets/Item"})
    local = Source("local", read, {"federation": {"resolution": owner}})
    with pytest.raises(FederationError) as error:
        resolve_resource_read("/documents/main/assets/%69tem", "entity", local, [])
    assert error.value.code == "invalid_package"


def test_missing_version_does_not_mix_resource_origins():
    chosen = Mock(side_effect=[RESOURCE, FederationError("not_found", "Version absent")])
    lower = Mock(side_effect=AssertionError("Must not borrow a Version"))
    local = Source("local", Mock(side_effect=missing()))
    sources = [Source("chosen", chosen), Source("lower", lower)]
    with pytest.raises(FederationError) as error:
        resolve_resource_read(XID + "/versions/v2", "document", local, sources)
    assert error.value.code == "not_found"
    assert str(error.value) == "Version absent"
    assert chosen.call_args_list == [(("entity", XID),), (("document", XID + "/versions/v2"),)]
    lower.assert_not_called()


@pytest.mark.parametrize("code", [
    "policy_denied",
])
def test_source_failures_are_not_treated_as_absence(code):
    failure = FederationError(code, "Source read failed")
    lower = Mock(side_effect=AssertionError("No fallback after failure"))
    with pytest.raises(FederationError) as error:
        resolve_resource_read(
            XID, "entity", Source("local", Mock(side_effect=missing())),
            [Source("first", Mock(side_effect=failure)), Source("second", lower)],
        )
    assert error.value is failure
    lower.assert_not_called()


@pytest.mark.parametrize("code", [
    "not_found",
])
def test_producer_view_errors_do_not_trigger_consumer_fallback(code):
    failure = FederationError(code, "Producer read failed")
    local = Mock(side_effect=failure)
    remote = Mock(side_effect=AssertionError("No retry in another Registry"))
    with pytest.raises(FederationError) as error:
        resolve_resource_read(
            XID, "document",
            Source("combined", local, {"federation": {"resolution": "producer"}}),
            [Source("remote", remote)],
        )
    assert error.value is failure
    local.assert_called_once_with("document", XID)
    remote.assert_not_called()


@pytest.mark.parametrize("binding", ["file", "oci"])
def test_snapshot_capabilities_preserve_producer_resolution_without_catalog_reads(tmp_path, binding):
    if binding == "file":
        from workingdrafts.bindings.tools.mapping_examples import (
            DocumentTree, MemoryStore, encode_tree, sample_records,
        )
        records, documents = sample_records()
        records[0]["entity"]["capabilities"]["federation"] = {"resolution": "producer"}
        reader = DocumentTree(MemoryStore(encode_tree(records, documents)))
        capabilities = reader.capabilities()
        target = "/documents/main/assets/item"
        expected = b'{"hello":"world"}\n'
        read = Mock(side_effect=lambda operation, xid: reader.document(xid))
    else:
        from workingdrafts.bindings.tools.oci_examples import FixtureLayout, build_layout, sample_records
        records, documents = sample_records()
        records[0]["entity"]["capabilities"]["federation"] = {"resolution": "producer"}
        build_layout(tmp_path, records, documents)
        reader = FixtureLayout(tmp_path)
        capabilities = reader.lookup("/", operation="capabilities")["value"]
        target = "/dirs/main/files/sample"
        expected = b'{"type":"string"}\n'
        read = Mock(side_effect=lambda operation, xid: reader.lookup(xid, operation=operation)["data"])
    assert capabilities["federation"] == {"resolution": "producer"}
    catalog = Mock(side_effect=AssertionError("Do not resolve the stored view again"))
    result = resolve_resource_read(target, "document", Source(binding, read, capabilities), catalog)
    assert result == {"origin": binding, "target": target, "value": expected}
    read.assert_called_once_with("document", target)
    catalog.assert_not_called()
