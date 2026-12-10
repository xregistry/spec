"""Representative resolution cases and proposed closure-shape examples."""

from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import parse_qsl, unquote, urldefrag, urljoin, urlsplit

import jsonschema
import pytest

from workingdrafts.models.wot.tests.resolution import check_vectors
from workingdrafts.publication.tools.publication_examples import (
    PublicationError,
    checked_bytes,
)

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = json.loads((ROOT / "schemas" / "publication-closure.schema.json").read_text())
EXAMPLE = json.loads((ROOT / "samples" / "publication-closure.json").read_text())
IDENTITY_SCHEMA = json.loads(
    (ROOT / "schemas" / "publication-document-identities.schema.json").read_bytes()
)
IDENTITY_EXAMPLE = (ROOT / "samples" / "publication-document-identities.json").read_bytes()
VECTORS = check_vectors.load_vectors()
VECTOR_SCHEMA = json.loads((check_vectors.HERE / "schema.json").read_bytes())


@pytest.mark.parametrize("name", VECTORS)
def test_resolution_vector(name):
    jsonschema.validate({name: VECTORS[name]}, VECTOR_SCHEMA)
    check_vectors.check_case(name, VECTORS[name])


def test_long_semver_floor_is_not_limited_by_core_identifier_length():
    target = "urn:example:pump:v1"
    digest = "sha256:" + "0" * 64
    floor = "1.0.0-" + "a" * 123
    assert len(floor) > 128

    check_vectors.check_case(
        "long-semver-floor",
        {
            "registry": [
                {
                    "wotid": target,
                    "defaultversionsticky": False,
                    "defaultversionid": "1.0.0",
                    "versions": [
                        {
                            "versionid": "1.0.0",
                            "versionorigin": "authored",
                            "contentdigest": digest,
                        }
                    ],
                }
            ],
            "reference": {
                "kind": "ref",
                "target": target,
                "minVersion": floor,
            },
            "expect": {
                "result": {
                    "wotid": target,
                    "versionid": "1.0.0",
                    "contentdigest": digest,
                }
            },
        },
    )


def test_long_implicit_semver_floor_is_not_limited_by_core_identifier_length():
    target = "urn:example:pump-model:v1"
    digest = "sha256:" + "0" * 64
    floor = "1.0.0-" + "a" * 123
    assert len(floor) == 129

    check_vectors.check_case(
        "long-implicit-semver-floor",
        {
            "registry": [
                {
                    "wotid": target,
                    "defaultversionsticky": False,
                    "defaultversionid": "1.0.0",
                    "versions": [
                        {
                            "versionid": "1.0.0",
                            "versionorigin": "authored",
                            "contentdigest": digest,
                        }
                    ],
                }
            ],
            "reference": {
                "kind": "type",
                "target": target,
            },
            "document": {
                "version.model": floor,
                "typeLinks": [{"target": target}],
            },
            "expect": {
                "result": {
                    "wotid": target,
                    "versionid": "1.0.0",
                    "contentdigest": digest,
                }
            },
        },
    )


def test_huge_implicit_semver_floor_with_no_matching_version_is_unsatisfied():
    target = "urn:example:pump-model:v1"
    floor = "9" * 5000 + ".0.0"

    check_vectors.check_case(
        "huge-implicit-semver-floor",
        {
            "registry": [
                {
                    "wotid": target,
                    "defaultversionsticky": False,
                    "defaultversionid": "1.0.0",
                    "versions": [
                        {
                            "versionid": "1.0.0",
                            "versionorigin": "authored",
                            "contentdigest": "sha256:" + "0" * 64,
                        }
                    ],
                }
            ],
            "reference": {
                "kind": "type",
                "target": target,
            },
            "document": {
                "version.model": floor,
                "typeLinks": [{"target": target}],
            },
            "expect": {"error": "unsatisfied"},
        },
    )


@pytest.mark.parametrize(
    "model",
    [
        pytest.param("latest", id="malformed-semver"),
        pytest.param("1.2.3+build", id="build-metadata"),
        pytest.param("0.0.0-1", id="generated-id"),
        pytest.param(None, id="null"),
        pytest.param(1, id="non-string"),
    ],
)
def test_present_invalid_implicit_model_floor_returns_invalid_version(model):
    target = "urn:example:pump-model:v1"
    check_vectors.check_case(
        "invalid-implicit-model-floor",
        {
            "registry": [
                {
                    "wotid": target,
                    "defaultversionsticky": False,
                    "defaultversionid": "1.0.0",
                    "versions": [
                        {
                            "versionid": "1.0.0",
                            "versionorigin": "authored",
                            "contentdigest": "sha256:" + "0" * 64,
                        }
                    ],
                }
            ],
            "reference": {"kind": "type", "target": target},
            "document": {
                "version.model": model,
                "typeLinks": [{"target": target}],
            },
            "expect": {"error": "invalid-version"},
        },
    )


def test_null_implicit_model_floor_preserves_ambiguous_floor_precedence():
    target = "urn:example:pump-model:v1"
    check_vectors.check_case(
        "null-implicit-model-floor-ambiguous",
        {
            "registry": [
                {
                    "wotid": target,
                    "defaultversionsticky": False,
                    "defaultversionid": "1.0.0",
                    "versions": [
                        {
                            "versionid": "1.0.0",
                            "versionorigin": "authored",
                            "contentdigest": "sha256:" + "0" * 64,
                        }
                    ],
                }
            ],
            "reference": {"kind": "type", "target": target},
            "document": {
                "version.model": None,
                "typeLinks": [
                    {"target": target},
                    {"target": "urn:example:controller-model:v1"},
                ],
            },
            "expect": {"error": "ambiguous-floor"},
        },
    )


def test_authored_semver_version_id_remains_core_length_limited():
    target = "urn:example:pump:v1"
    version = "1.0.0-" + "a" * 123

    check_vectors.check_case(
        "long-authored-version",
        {
            "registry": [
                {
                    "wotid": target,
                    "defaultversionsticky": False,
                    "defaultversionid": None,
                    "versions": [],
                }
            ],
            "publish": {
                "target": target,
                "version.model": version,
            },
            "expect": {"error": "invalid-version"},
        },
    )


def test_large_semver_major_compares_without_integer_conversion_limit():
    floor = check_vectors.Version("9" * 5000 + ".0.0")
    candidate = check_vectors.Version("1.0.0")

    assert candidate < floor


def test_proposed_closure_shape():
    jsonschema.Draft202012Validator.check_schema(SCHEMA)
    jsonschema.validate(EXAMPLE, SCHEMA)


def test_closure_shape_preserves_empty_external_reference_href():
    source_uri = "https://models.example.test/source.json"
    link = {
        "rel": "tm:extends",
        "href": "",
        "@context": {"@base": "https://models.example.test/target.json"},
    }
    resolved = urljoin(link["@context"]["@base"], link["href"])
    assert resolved == "https://models.example.test/target.json"
    assert resolved != source_uri

    example = deepcopy(EXAMPLE)
    binding = example["bindings"][0]
    binding["pointer"] = "/links/0"
    binding["operator"] = link["rel"]
    binding["href"] = link["href"]
    jsonschema.validate(example, SCHEMA)
    assert json.loads(json.dumps(example))["bindings"][0]["href"] == ""


@pytest.mark.parametrize("href", [None, 0, [], {}])
def test_closure_shape_still_requires_a_string_href(href):
    example = deepcopy(EXAMPLE)
    example["bindings"][0]["href"] = href
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(example, SCHEMA)


def test_closure_shape_still_requires_the_href_member():
    example = deepcopy(EXAMPLE)
    del example["bindings"][0]["href"]
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(example, SCHEMA)


def _classify_captured_reference(href, base, operator, identities):
    resolved = urldefrag(urljoin(base, href)).url
    if operator in {"tm:ref", "td:ref"} and resolved == urldefrag(base).url:
        return "document-local", None, None
    matches = {
        (identity["kind"], identity["resource"], identity.get("version"))
        for identity in identities
        if identity["identity_type"] in {"wotid", "document-view"}
        and identity["uri"] == resolved
    }
    if len(matches) != 1:
        raise ValueError("The captured URI identity is missing or ambiguous.")

    kind, resource, version = matches.pop()
    if operator in {"tm:ref", "describedby"} and kind == "schema":
        return "outside-profile", resource, version
    expected_kind = {
        "tm:ref": "thingmodel",
        "td:ref": "thingdescription",
        "type": "thingmodel",
        "describedby": "schema",
    }.get(operator)
    if expected_kind is None or kind != expected_kind:
        raise ValueError("The captured Resource kind does not match the operator.")
    return "dependency", resource, version


@pytest.mark.parametrize(
    ("href", "selection"),
    [
        ("#/properties/speed", "document-local"),
        ("https://registry.example/models/~#/properties/speed", "dependency"),
    ],
)
def test_closure_compares_same_document_uris_without_normalization(href, selection):
    resource = "/thingmodelgroups/acme/thingmodels/pump"
    version = resource + "/versions/7"
    identities = [{
        "uri": "https://registry.example/models/~",
        "identity_type": "document-view",
        "kind": "thingmodel",
        "resource": resource,
        "version": version,
    }]
    target = (None, None) if selection == "document-local" else (resource, version)

    assert _classify_captured_reference(
        href, "https://registry.example/models/%7E", "tm:ref", identities,
    ) == (selection, *target)


def test_closure_identity_classifies_tm_reference_from_wotid_without_binding():
    identities = [
        {
            "uri": "urn:example:pump-model:v1",
            "identity_type": "wotid",
            "kind": "thingmodel",
            "resource": "/thingmodelgroups/acme/thingmodels/pump",
        }
    ]

    result = _classify_captured_reference(
        "urn:example:pump-model:v1",
        "https://registry.example/thingmodels/source",
        "tm:ref",
        identities,
    )

    assert result == (
        "dependency",
        "/thingmodelgroups/acme/thingmodels/pump",
        None,
    )


def test_closure_identity_excludes_schema_reference_before_binding():
    href = (
        "../../schemagroups/acme/schemas/temperature/versions/1"
        "#/properties/value"
    )
    identities = [
        {
            "uri": (
                "https://registry.example/schemagroups/acme/schemas/"
                "temperature/versions/1"
            ),
            "identity_type": "document-view",
            "kind": "schema",
            "resource": "/schemagroups/acme/schemas/temperature",
            "version": "/schemagroups/acme/schemas/temperature/versions/1",
        }
    ]

    result = _classify_captured_reference(
        href,
        "https://registry.example/thingmodels/pump/v1",
        "tm:ref",
        identities,
    )

    assert result == (
        "outside-profile",
        "/schemagroups/acme/schemas/temperature",
        "/schemagroups/acme/schemas/temperature/versions/1",
    )
    assert href == (
        "../../schemagroups/acme/schemas/temperature/versions/1"
        "#/properties/value"
    )


def test_closure_identity_excludes_describedby_schema_link():
    uri = "https://registry.example/schemas/temperature/versions/1"
    identities = [
        {
            "uri": uri,
            "identity_type": "document-view",
            "kind": "schema",
            "resource": "/schemagroups/acme/schemas/temperature",
            "version": "/schemagroups/acme/schemas/temperature/versions/1",
        }
    ]

    result = _classify_captured_reference(
        uri,
        "https://registry.example/things/oven",
        "describedby",
        identities,
    )

    assert result == (
        "outside-profile",
        "/schemagroups/acme/schemas/temperature",
        "/schemagroups/acme/schemas/temperature/versions/1",
    )


def test_closure_identity_resolves_type_link_through_captured_view_url():
    uri = "https://registry.example/thingmodels/pump/versions/2"
    identities = [
        {
            "uri": uri,
            "identity_type": "document-view",
            "kind": "thingmodel",
            "resource": "/thingmodelgroups/acme/thingmodels/pump",
            "version": "/thingmodelgroups/acme/thingmodels/pump/versions/2",
        }
    ]

    result = _classify_captured_reference(
        uri + "#/properties/speed",
        "https://registry.example/things/oven",
        "type",
        identities,
    )

    assert result == (
        "dependency",
        "/thingmodelgroups/acme/thingmodels/pump",
        "/thingmodelgroups/acme/thingmodels/pump/versions/2",
    )


@pytest.mark.parametrize(
    "identities",
    [
        [],
        [
            {
                "uri": "https://registry.example/shared",
                "identity_type": "wotid",
                "kind": "thingmodel",
                "resource": "/thingmodelgroups/acme/thingmodels/pump",
            },
            {
                "uri": "https://registry.example/shared",
                "identity_type": "document-view",
                "kind": "schema",
                "resource": "/schemagroups/acme/schemas/pump",
            },
        ],
        [
            {
                "uri": "https://registry.example/shared",
                "identity_type": "document-view",
                "kind": "thingmodel",
                "resource": "/thingmodelgroups/acme/thingmodels/pump",
                "version": "/thingmodelgroups/acme/thingmodels/pump/versions/1",
            },
            {
                "uri": "https://registry.example/shared",
                "identity_type": "document-view",
                "kind": "thingmodel",
                "resource": "/thingmodelgroups/acme/thingmodels/pump",
                "version": "/thingmodelgroups/acme/thingmodels/pump/versions/2",
            },
        ],
    ],
)
def test_closure_identity_rejects_missing_or_ambiguous_mappings(identities):
    with pytest.raises(ValueError):
        _classify_captured_reference(
            "https://registry.example/shared",
            "https://registry.example/thingmodels/source",
            "tm:ref",
            identities,
        )


def test_duplicate_identity_records_for_the_same_target_are_not_ambiguous():
    identity = {
        "uri": "urn:example:pump-model:v1",
        "identity_type": "wotid",
        "kind": "thingmodel",
        "resource": "/thingmodelgroups/acme/thingmodels/pump",
    }

    result = _classify_captured_reference(
        identity["uri"],
        "https://registry.example/thingmodels/source",
        "tm:ref",
        [identity, identity.copy()],
    )

    assert result == (
        "dependency",
        "/thingmodelgroups/acme/thingmodels/pump",
        None,
    )


@pytest.mark.parametrize("identity_type", ["originRegistry", "base"])
def test_closure_identity_requires_more_than_provenance_or_reference_base(identity_type):
    identity = {
        "uri": "https://registry.example/shared",
        "identity_type": identity_type,
        "kind": "thingmodel",
        "resource": "/thingmodelgroups/acme/thingmodels/pump",
    }

    with pytest.raises(ValueError):
        _classify_captured_reference(
            identity["uri"],
            "https://registry.example/thingmodels/source",
            "tm:ref",
            [identity],
        )


def _identity_descriptor(raw):
    return {
        "reference": {
            "registry": {"binding": "http", "endpoint": "https://publisher.example"},
            "version": "/publications/acme/objects/identities/versions/content",
        },
        "digest": "sha256:" + hashlib.sha256(raw).hexdigest(),
        "size": len(raw),
    }


def _read_closure_identity_artifact(manifest, read_document):
    extension = IDENTITY_SCHEMA["$id"]
    descriptor = manifest.get("extensions", {}).get(extension)
    if descriptor is None or extension not in manifest.get("requiredExtensions", []):
        raise ValueError("The WoT document identity extension is missing or not required.")
    artifact = json.loads(checked_bytes(descriptor, read_document))
    jsonschema.validate(artifact, IDENTITY_SCHEMA)
    return artifact


@pytest.mark.parametrize("presence", ["missing", "unmarked", "required"])
def test_closure_requires_identity_artifact_even_when_empty(presence):
    artifact = json.loads(IDENTITY_EXAMPLE)
    artifact["identities"] = []
    raw = json.dumps(artifact).encode()
    extension = IDENTITY_SCHEMA["$id"]
    manifest = {}
    if presence != "missing":
        manifest["extensions"] = {extension: _identity_descriptor(raw)}
    if presence == "required":
        manifest["requiredExtensions"] = [extension]
        assert _read_closure_identity_artifact(manifest, lambda _: raw) == artifact
    else:
        with pytest.raises(ValueError, match="missing or not required"):
            _read_closure_identity_artifact(manifest, lambda _: pytest.fail("Unexpected read"))


@pytest.mark.parametrize("operator", ["type", "tm:ref"])
def test_checked_identity_artifact_distinguishes_resource_and_version_urls(operator):
    extension = IDENTITY_SCHEMA["$id"]
    manifest = {
        "extensions": {extension: _identity_descriptor(IDENTITY_EXAMPLE)},
        "requiredExtensions": [extension],
    }
    artifact = _read_closure_identity_artifact(manifest, lambda _: IDENTITY_EXAMPLE)
    candidates = []
    for entry in artifact["identities"]:
        version = entry.get("version")
        resource = entry["resource"] if version is None else version.rsplit("/versions/", 1)[0]
        candidates.append({
            "uri": entry["uri"],
            "identity_type": "document-view",
            "kind": "thingmodel",
            "resource": resource,
            "version": version,
        })

    resource = "/thingmodelgroups/acme/thingmodels/base"
    uri = "https://registry.example" + resource
    base = "https://registry.example/things/oven"
    assert _classify_captured_reference(uri, base, operator, candidates) == (
        "dependency", resource, None,
    )
    assert _classify_captured_reference(
        uri + "/versions/7#/properties/speed", base, operator, candidates,
    ) == ("dependency", resource, resource + "/versions/7")

    with pytest.raises(PublicationError) as caught:
        _read_closure_identity_artifact(
            manifest, lambda _: IDENTITY_EXAMPLE.replace(b"/versions/7", b"/versions/8"),
        )
    assert caught.value.code == "integrity_error"


@pytest.mark.parametrize(
    "entry",
    [
        {"uri": "/relative", "resource": "/groups/g/resources/r"},
        {"uri": "https://example.test/file#part", "resource": "/groups/g/resources/r"},
        {"uri": "https://example.test/file\n", "resource": "/groups/g/resources/r"},
        {"uri": "https://example.test/file"},
        {"uri": "https://example.test/file", "version": "/groups/g/resources/r"},
        {"uri": "https://example.test/file", "resource": "/groups/g/resources/r/versions/v1"},
        {
            "uri": "https://example.test/file",
            "resource": "/groups/g/resources/r",
            "version": "/groups/g/resources/r/versions/v1",
        },
    ],
)
def test_document_identity_schema_rejects_invalid_uri_or_scope(entry):
    artifact = json.loads(IDENTITY_EXAMPLE)
    artifact["identities"] = [entry]
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(artifact, IDENTITY_SCHEMA)


@pytest.mark.parametrize(
    "operator",
    [
        "tm:extends",
        "tm:submodel",
        "tm:ref",
        "td:extends",
        "td:subthing",
        "td:ref",
        "type",
    ],
)
def test_closure_shape_accepts_canonical_operator_strings(operator):
    example = deepcopy(EXAMPLE)
    example["bindings"][0]["operator"] = operator
    jsonschema.validate(example, SCHEMA)


@pytest.mark.parametrize(
    "operator",
    [
        "",
        None,
        ["type"],
        "TYPE",
        "@type",
        "td:type",
        "model:ref",
        "https://www.w3.org/2019/wot/tm#ref",
        "https://www.w3.org/2019/wot/td#type",
        "https://example.org/wot#custom",
    ],
)
def test_closure_shape_rejects_noncanonical_operator_strings(operator):
    example = deepcopy(EXAMPLE)
    example["bindings"][0]["operator"] = operator
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(example, SCHEMA)


@pytest.mark.parametrize("pointer", ["links/0"])
def test_invalid_json_pointer_rejected(pointer):
    example = deepcopy(EXAMPLE)
    example["bindings"][0]["pointer"] = pointer
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(example, SCHEMA)


def test_missing_exact_target_rejected():
    example = deepcopy(EXAMPLE)
    del example["bindings"][0]["target"]
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(example, SCHEMA)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("entries", "/thingmodelgroups/acme/thingmodels/pump"),
        ("source", "urn:example:pump:v1"),
        ("target", "https://example.test/thingmodels/base"),
    ],
)
def test_closure_requires_exact_version_xids(field, value):
    example = deepcopy(EXAMPLE)
    if field == "entries":
        example[field][0] = value
    else:
        example["bindings"][0][field] = value

    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(example, SCHEMA)


@pytest.mark.parametrize(
    (
        "index",
        "expected_subject",
        "expected_scheme",
        "expected_netloc",
        "expected_path",
        "expected_fragment",
    ),
    [
        (
            0,
            "lamp42",
            "https",
            "factory.example.com",
            "/line1",
            "source-context",
        ),
        (
            1,
            "lamp42",
            "",
            "",
            "../things/lamp-42",
            "",
        ),
    ],
    ids=["absolute-source", "relative-source"],
)
def test_cloudevents_source_and_subject_match_lamp_td(
    index,
    expected_subject,
    expected_scheme,
    expected_netloc,
    expected_path,
    expected_fragment,
):
    events = json.loads((ROOT / "samples" / "cloudevents.json").read_bytes())
    assert len(events) == 2
    event = events[index]
    assert set(event) == {
        "specversion",
        "id",
        "source",
        "type",
        "subject",
        "datacontenttype",
        "describedby",
        "data",
    }
    assert event["specversion"] == "1.0"
    assert event["id"] == f"lamp-42-overheated-{index + 1}"
    assert event["type"] == "com.fabrikam.lamp.overheated.v1"
    assert re.fullmatch(
        r"[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)+",
        event["type"],
    )
    assert re.fullmatch(r"v[1-9][0-9]*", event["type"].rsplit(".", 1)[-1])
    assert events[0]["type"] == events[1]["type"]
    assert set(event["data"]) == {"temperature"}
    assert type(event["data"]["temperature"]) is int
    assert event["datacontenttype"] == "application/json"

    source = urlsplit(event["source"])
    assert (source.scheme, source.netloc, source.path) == (
        expected_scheme,
        expected_netloc,
        expected_path,
    )
    assert source.fragment == expected_fragment
    assert "#" in event["source"]
    names = {
        name
        for name, _ in parse_qsl(source.query.replace(";", "&"), keep_blank_values=True)
    }
    assert names.isdisjoint({"wotid", "wotversion"})

    descriptor_url = urlsplit(event["describedby"])
    assert descriptor_url.scheme == "https"
    assert descriptor_url.netloc == "registry.example"
    assert "#" not in event["describedby"]

    readme = (ROOT / "samples" / "README.md").read_text(encoding="utf-8")
    descriptors = json.loads(re.search(r"```json\n(.*?)\n```", readme, re.DOTALL)[1])
    descriptor = descriptors[index]
    descriptor_id = ("lamp-42-temperature", "lamp-42")[index]
    assert descriptor_url.path == (
        f"/descriptorgroups/subjects/descriptors/{descriptor_id}/versions/1"
    )
    assert set(descriptor) == {"thingdescription"}
    assert set(descriptor["thingdescription"]) == {"lamp42"}
    entry = descriptor["thingdescription"]["lamp42"]
    expected_fields = {"url", "affordanceselector"} if index == 0 else {"url"}
    assert set(entry) == expected_fields

    registry = json.loads((ROOT / "samples" / "registry.json").read_bytes())
    resource = registry["thingdescriptiongroups"]["Fabrikam.FactoryFloor.01"][
        "thingdescriptions"
    ]["urn.fabrikam.lamp.42"]
    td = resource["thingdescription"]
    assert td["id"] == "urn:fabrikam:lamp:42"
    assert resource["versionid"] == td["version"]["instance"] == "1.0.0"
    assert entry["url"] == (
        "https://registry.example/thingdescriptiongroups/"
        "Fabrikam.FactoryFloor.01/thingdescriptions/urn.fabrikam.lamp.42/"
        f"versions/{resource['versionid']}"
    )

    assert event["subject"] == expected_subject
    selected = td
    pointer = entry.get("affordanceselector", "")
    for token in pointer.split("/")[1:]:
        selected = selected[token.replace("~1", "/").replace("~0", "~")]
    if index == 0:
        assert selected is td["events"]["overheated"]
    else:
        assert selected is td
    jsonschema.validate(event["data"], td["events"]["overheated"]["data"])
