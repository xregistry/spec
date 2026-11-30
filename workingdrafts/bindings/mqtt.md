# xRegistry MQTT 5.0 RPC Binding

<!-- words: djik mqtt mqtts topicbase uuids xids memberorigins selectedxid -->
<!-- words: correlationdata messageexpiryinterval payloadformatindicator responsetopic userproperties -->
<!-- words: capabilitiesoffered contentlocation setdefaultversionid txid xregtxid -->
<!-- words: assetid protver stat upsert -->
<!-- words: maxchunkbytes maxcontrolbytes nextoffset ywi -->

## Abstract

This binding defines remote procedure calls (RPC) for the xRegistry API
using MQTT 5.0 PUBLISH properties and JSON payloads. Clients can access
a Registry directly without a Federation catalog or an HTTP endpoint.
Resolvers use the same read operations for
[xRegistry Federation](../federation/spec.md).
It also defines an OPTIONAL mapping for [Registry events](#registry-events).
The OPTIONAL [downstream deployment profile](#downstream-deployment)
defines a separate MQTT API.

**Status:** Unreleased working draft using xRegistry Core Version 1.0-rc4.

## Scope and Terminology

The key words "MUST", "MUST NOT", "REQUIRED", "SHALL", "SHALL NOT",
"SHOULD", "SHOULD NOT", "RECOMMENDED", "MAY", and "OPTIONAL" are to be
interpreted as described in [RFC 2119][rfc2119].

Clients use the request and response mechanism in [MQTT 5.0][mqtt5]
Section 4.10 to exchange xRegistry messages. This binding defines the
request and reply topics, properties, and payloads. Message delivery
is a deployment concern. Only a collection `read` can request
[pages](#a4-native-collection-pagination), each as a separate read.

## Advertisement

An MQTT binding advertisement in the [Registry catalog][advertisements]
MUST set `binding` to `mqtt`. The `endpoint` MUST use the absolute URI
form `mqtts://host[:port]`, with no user information, path, query, or
fragment. An explicit port MUST fall between 1 and 65535 inclusive. If
omitted, the client uses port 8883. The endpoint identifies the broker,
not an xRegistry entity or a document retrieval URL. `mqtts` requires
MQTT over TLS; see [Security and Conformance](#security-and-conformance).

The `parameters` object MUST contain a `topicbase` string. Its value
MUST be a concrete MQTT Topic Name: nonempty, representable as an MQTT
UTF-8 Encoded String, and containing neither `+` nor `#`. Its levels
MUST NOT be empty or equal to `.` or `..`. The base and `/read/` suffix
combined MUST fit in an MQTT UTF-8 Encoded String. The client uses the
base as supplied, without percent-decoding or treating it as a Topic
Filter or XID. The broker and base select one exposed Registry view:
the entities and collections made available under that base and
interpreted under that view's model. The request's
[`view` member](#a1-native-requests-and-targets) instead selects
metadata or a domain document within that Registry.

The resolver MUST validate common advertisement fields and apply caller
policy as part of [catalog selection][selection]. After selecting an
advertisement and before contacting the broker, the resolver MUST check
the parameter names. A key other than `topicbase` produces
`unsupported_operation`. If there are no unknown parameter names, a
missing or invalid `topicbase` produces `invalid_package` under the
[Registry catalog error rules][catalog-errors]. These are selection
failures, not PUBLISH replies.

A client can also obtain the broker URI and topic base through local
configuration. The native API works without catalog discovery.

```json
{
  "binding": "mqtt",
  "endpoint": "mqtts://broker.example.com",
  "parameters": {
    "topicbase": "registries/supplier"
  }
}
```

## MQTT PUBLISH Properties

The table defines the properties for MQTT RPC requests and replies.
Names and literal values are case-sensitive. `__stat` is a User
Property, not an MQTT Reason Code.

| Property | Request | Reply |
| --- | --- | --- |
| Response Topic | REQUIRED. A concrete Topic Name different from the request topic, authorized as described in [Security and Conformance](#security-and-conformance). | MUST be absent. Publish the reply to the request's Response Topic. |
| Correlation Data | REQUIRED: 16 octets. Clients MUST generate a fresh UUID version 4 ([RFC 9562][uuid]) in network byte order for each new request. The Registry treats the octets as opaque. | REQUIRED: the same 16 octets, unchanged. |
| Message Expiry Interval | REQUIRED: a positive lifetime in whole seconds. | A positive lifetime in whole seconds when supplied. |
| Content Type | REQUIRED for a nonempty payload: `application/json`. MUST be absent for an empty payload. | REQUIRED for `200`: `application/json`. MUST be absent for every other status. |
| Payload Format Indicator | REQUIRED for a nonempty payload: `1`. MUST be absent for an empty payload. | REQUIRED for `200`: `1`. MUST be absent for every other status. |
| User Property `__protVer` | Protocol version; one `1.0` for a JSON request carried directly in a PUBLISH. | Protocol version; one `1.0` for a JSON reply carried directly in a PUBLISH. |
| User Property `__stat` | MUST be absent. | REQUIRED: exactly one [reply status](#reply-status). |

An empty request payload MUST omit both content properties. For a
nonempty request, Content Type and Payload Format Indicator MUST match
the table, and the payload MUST be UTF-8 JSON. An invalid combination
does not reach xRegistry operation processing.

### Reply Status

| `__stat` | Meaning |
| --- | --- |
| `200` | A JSON xRegistry `result` or `error`, as defined in [Reply Payload](#reply-payload). |
| `204` | Empty reply without an xRegistry outcome. Clients recognize it; Registries MUST NOT send it under this binding. |
| `400` | A request envelope field is invalid or absent, or the Registry could not decode the payload after accepting its content properties. |
| `408` | The operation did not complete within its execution limit. |
| `415` | The content type or payload format is unsupported. |
| `500` | Operation processing or reply construction did not produce a conforming outcome. |
| `503` | A resource or dependency is unavailable, or no xRegistry outcome fits within the applicable reply limits. |
| `505` | The request version was rejected. |

The Registry MUST use `200` for a conforming xRegistry outcome it can
send. It MUST send an empty payload without content properties for
other statuses. The client MUST validate the status and the encoding
applicable to `200`. An absent, repeated, or unknown `__stat`, or a
value other than exactly three ASCII digits, makes the reply invalid.
Only a valid `200` with the matching reply topic and Correlation Data
can establish an xRegistry outcome.

## Request Topics and Validation

The client MUST publish to `<topicbase>/<action><target>`. The six
case-sensitive actions are `read`, `replace`, `update`, `upsert`,
`delete`, and `options`. The target begins with `/` and is `/` for the
Registry root, a Registry-relative [entity XID][xid], or a
[typed collection path][collections]. For example, the root read topic
for `registries/supplier` is `registries/supplier/read/`. A collection
read can use `registries/supplier/read/documents/main/assets`.

The client MUST append the target as written, without percent-encoding
or normalizing it at the MQTT layer. The Registry matches the configured
base plus `/` exactly, takes the next level as the action, and takes the
remaining suffix, including its initial `/`, as the target. It MUST NOT
percent-decode or normalize the topic. The target MUST NOT contain empty
levels other than the root, `.` or `..` levels, a query, fragment, or
HTTP suffix such as `$details`. Resolve names against the selected model
and use Core's [case-sensitive ID lookup][ids]. The full topic MUST satisfy
the MQTT Topic Name length and encoding rules. A Registry MUST NOT dispatch
a request to more than one view; deployments sharing a broker MUST avoid
overlapping request routes.

In request and reply payloads, the receiver MUST reject duplicate member
names in binding-defined JSON objects before collapsing object members.
This includes `flags`, `page`, document wrappers, `result`, `error`,
and origin objects. It does not redefine Core processing of entity
metadata or mutation objects, and does not apply to opaque domain bytes.

For requests delivered under its base, the Registry MUST first validate
the envelope and authorize the reply route, then make these checks in order:

1. The topic MUST have a nonempty action level. The Registry MUST process
   a zero-length payload admitted by envelope validation exactly as `{}`.
   A nonempty payload admitted by envelope validation MUST be a JSON
   object, with no duplicate top-level names and no `operation` or `target`
   member. A failure at this step produces `bad_request`.
2. An unrecognized action produces `unsupported_operation`.
3. For a known action, apply [Section A.1](#a1-native-requests-and-targets).
   A missing target or a malformed target path produces `malformed_xid`
   at that section's target validation stage.

When possible, the Registry MUST report these errors in a conforming
`200` [error reply](#reply-payload). A request outside the configured
base is not addressed to this Registry.

An empty payload and `{}` both carry no arguments. A client that does not
know whether the Registry accepts the empty form can send `{}` with the
content properties for a nonempty payload.

<a id="read-replies"></a>

## Reply Payload

To treat a `200` reply as an xRegistry outcome, the client MUST validate
its payload against these rules and the applicable result shape rules
in [Annex A](#annex-a-correspondence-to-the-xregistry-http-binding-normative).

The client MUST check member presence, absence, and constraints when
it can determine which rules apply from the request, the reply, and
other facts available to it. For example, a `200` result
without `page` for an explicitly paginated native collection read, or
without `order` for a paginated or explicitly sorted native collection
read, does not establish an xRegistry outcome. The client does not
have to establish unobservable facts unless a specific rule requires
evidence. Duplicate-member checks apply even to allowed member names.

The client MUST reject unlisted members in binding-defined reply
objects, including `result`, origin and `catalog` objects, `options`
results, document wrappers, `page`, and its link objects. The `error`
object also permits the extensions described below. This rule does
not restrict Core-defined objects or metadata extensions, member IDs
used as map keys, catalog advertisement fields governed by the Registry
catalog, or opaque document bytes. An object in a map still follows
its own shape rules.

A `200` reply MUST contain one UTF-8 JSON object with exactly one member,
`result` or `error`, whose value is an object. `error` MUST contain `code`,
the string name of an applicable [Federation error][errors] or
[Core error][core-errors], not an HTTP status code. For example, this
binding uses the Federation error name `unsupported_operation` for an
unsupported operation. Core uses `mismatched_epoch` for a failed epoch
check. The `error` object MAY contain `message`, a diagnostic string
that does not disclose credentials. It MAY also include the Core error
fields `type`, `title`, `detail`, `subject`, `args`, `txid`, and
`source`, and extension fields permitted by
[Core error processing][core-errors].

A conforming `200` reply with an `error` reports failure for the
execution that produced it. If the operation runs twice, a conditional
write can commit on the first execution and return
`mismatched_epoch` on the next. If the success reply was lost, that error
alone does not establish whether the write took effect.

A non-`200` reply, invalid envelope, invalid `200` payload, or absent
reply does not establish an xRegistry outcome, such as a Federation
`not_found`.

## Result Provenance

An ordinary native result MAY include `origin`. An ordinary native
collection result MAY include `memberorigins` whether or not it includes
`origin`. If supplied, `memberorigins` MUST contain exactly the keys in
the returned collection `value`. For a page or collection mutation, this
is the returned subset, not the entire collection. `memberorigins` MUST
be absent from non-collection results.

A producer-resolved Federation view MUST provide `origin` for each
successful read result and `memberorigins` for collection results. These
requirements apply to each page when a collection is paginated. The
collection's origin identifies the exposed collection view; it does not
replace the origin of each member.

An origin object contains `source`, `selectedxid`, and `revision`.
`source` is a nonempty opaque label for the selected Registry access
context, scoped to the serving Registry's origin reporting. It is not
a retrieval URI, a transferable or persistent identifier, or a trust
assertion. `selectedxid` is the selected entity XID or typed collection
path in that context. For a domain-document result, it identifies the
exact Version that supplied the bytes or locator.
`revision` is a string identifying the
[pinned immutable snapshot][snapshots] of the source Registry, or `null`
when the source has no such pin. Compare revision identifiers only after
independently establishing the same source Registry and binding. A
revision identifier is not a Core Version ID, a catalog-description
Version ID, or a global equality test.

Each origin object, including each member origin, MUST contain `catalog`
if the serving Registry used a catalog to select that origin's source.
Otherwise `catalog` MUST be absent.
In that object, `source` MUST be a nonempty opaque string identifying
the catalog access context. It has the same serving-Registry reporting
scope and constraints as the outer `source`: it is not a retrieval URI,
a transferable or persistent identifier, or a trust assertion.
`selectedxid` is the XID of the catalog entry's description Version, and
`advertisement` is the selected
[Registry catalog advertisement][advertisements]. A client that selected
the serving Registry through its own catalog retains that selection
separately. Origin data is not part of a Core entity's metadata. MQTT
correlation and expiry do not establish an immutable snapshot.

The client MUST validate the origin fields it can check and reject a
reply if known facts about the serving Registry's catalog selection
contradict the presence, absence, or contents of `catalog`. The client
does not have to prove catalog use it cannot observe. Opaque `source`
labels do not establish identity or trust.

## Document Bytes

In a `document` object, `base64` carries the exact bytes in standard
[RFC 4648][base64] Base64, with padding where applicable and no line
breaks. `""` denotes zero bytes, not a missing document.

When present, `contenttype` MUST be a JSON string and SHOULD conform to
the media-type syntax in
[RFC 9110, Section 8.3.1](https://www.rfc-editor.org/rfc/rfc9110#section-8.3.1),
as specified for [Core `contenttype`][media-type]. A non-string value,
including `null`, produces `bad_request` in a request. A reply with a
non-string `contenttype` does not establish an xRegistry outcome.

<a id="example"></a>

## Read Examples

The examples show MQTT publications in JSON notation. They show
`correlationdata` in hexadecimal and `userproperties` as an ordered list
of pairs. An object under `payload` represents UTF-8 JSON on the wire.
The notation `""` represents zero bytes, not a JSON string.

This request reads the advertised Registry root with no arguments. It
omits both content properties. Sending `{}` with both properties produces
the same result if the Registry state and access conditions are unchanged.

```json
{
  "topic": "registries/supplier/read/",
  "responsetopic": "example/replies/client-7",
  "correlationdata": "2f1e0d9c8b7a4968a5b4c3d2e1f0a987",
  "messageexpiryinterval": 10,
  "userproperties": [["__protVer", "1.0"]],
  "payload": ""
}
```

The following exchange reads an exact Version's document from the same
Registry. Assume the client has an authoritative configured model and the
deployment guarantees that it applies to the selected view and this
reply. The example does not assume an immutable revision. The reply omits
other Core metadata attributes for brevity. The `self` value is a
[navigation URI](#navigation-uris), not the advertised broker endpoint.

```json
{
  "request": {
    "topic": "registries/supplier/read/documents/main/assets/item/versions/v2",
    "responsetopic": "example/replies/client-7",
    "correlationdata": "d6a64e76047a4395bc88184f8061bd59",
    "messageexpiryinterval": 10,
    "contenttype": "application/json",
    "payloadformatindicator": 1,
    "userproperties": [["__protVer", "1.0"]],
    "payload": {
      "view": "document"
    }
  },
  "reply": {
    "topic": "example/replies/client-7",
    "correlationdata": "d6a64e76047a4395bc88184f8061bd59",
    "messageexpiryinterval": 8,
    "contenttype": "application/json",
    "payloadformatindicator": 1,
    "userproperties": [["__protVer", "1.0"], ["__stat", "200"]],
    "payload": {
      "result": {
        "value": {
          "document": {"base64": "djIK", "contenttype": "text/plain"},
          "metadata": {
            "assetid": "item",
            "versionid": "v2",
            "xid": "/documents/main/assets/item/versions/v2",
            "self": "mqtts://broker.example.com/registries/supplier/read/documents/main/assets/item/versions/v2",
            "epoch": 3,
            "createdat": "2026-01-01T00:00:00Z",
            "modifiedat": "2026-01-01T00:00:00Z",
            "ancestorid": "v1",
            "isdefault": true
          }
        },
        "origin": {
          "source": "supplier",
          "selectedxid": "/documents/main/assets/item/versions/v2",
          "revision": null
        }
      }
    }
  }
}
```

The document bytes are `v2` followed by a line feed. If the same request
instead addresses a missing explicit Version, the reply uses the same
property rules, including `__stat=200`, with this payload:

```json
{"error": {"code": "not_found"}}
```

If an unpaginated read of an existing collection cannot fit within the
applicable reply limits, the Registry does not return a truncated
collection. If it can send a conforming error reply, the payload is:

```json
{"error": {"code": "limit_exceeded"}}
```

## Security and Conformance

Before contacting the broker, the client MUST check that caller policy
permits the broker endpoint. The client MUST use TLS and verify the
broker's identity before using the connection for MQTT. The client MUST
check that caller policy permits the request and response topics before
using them.

The serving Registry MUST check that its policy authorizes the
requested reply route before executing any xRegistry operation. If
the route is not authorized, the Registry MUST discard the request without
executing the operation, changing Registry state, or sending a reply.
The same authorization check applies before any reply to an invalid
envelope. Correlation Data and User Properties do not establish
permission. Broker authentication, topic authorization, and connection
credentials are configured outside catalog metadata.

If a known processing or output bound prevents an operation from
completing or its success result from fitting in a conforming reply, the
serving Registry MUST fail the operation and report `limit_exceeded`
if it can send a conforming `200` error reply.

Before committing a mutation or making its changes visible, the
serving Registry MUST establish that the final conforming success
reply fits within the applicable processing and reply bounds. If the
Registry cannot establish that fit, it MUST reject the mutation without
changing Registry state and report
`limit_exceeded` if it can send a conforming `200` error reply.
[Core Error Processing][core-errors] still requires undoing the
request if response construction fails. This binding does not
prescribe a storage or transaction mechanism.

Establishing fit does not guarantee delivery after commit. Delivery
loss and a failure to construct a conforming reply discovered after
commit are distinct: the latter violates the pre-commit requirement.
The Registry MUST NOT return an xRegistry error for an execution whose
mutation remains committed. An MQTT RPC timeout or transport error does not
establish that a mutation failed. Without a valid xRegistry outcome,
the client cannot determine from the exchange whether it took effect.

After any unsuccessful read, the resolver MUST NOT try another
advertisement for the same catalog entry in that read. Under
[Federation Discovery and Binding Selection][binding-selection], a
genuine Resource miss can advance to the next source entry, not to
another advertisement for the same entry.

A conforming serving Registry MUST implement `read` at `/` without
`surface`, with `surface: "model"`, and with `surface: "capabilities"`.
A Registry serving a Federation view MUST also support the native read
mappings needed for that view under [Federation reads][federation-mqtt].

The three root reads do not require Federation. Supporting a mapping
does not grant access or guarantee success for every view, model,
target, or reply limit. Other native operations and features retain
Core's optionality and applicable requirements.

## Registry Events

A Registry MAY publish [xRegistry change events][events] on MQTT 5.0
using the structured or binary mode of the
[CloudEvents MQTT binding][cloudevents-mqtt]. Publishers and subscribers
use configured event topics and access policy. Event topics MUST be
separate from RPC request and response topics. Events do not use the RPC
envelope, and the catalog advertisement does not advertise event topics.

If the event's Registry root uses this binding, `data.registry` and
CloudEvents `source` use the MQTT root read URI. The event's
`data.xid` and CloudEvents `subject` contain the same Registry-relative
path. For an entity with a native read mapping, replacing the root `/`
at the end of `source` with that entity's XID, escaped according to
[Navigation URIs](#navigation-uris), yields its read URI.

A Registry SHOULD include the xRegistry transaction ID in each `200`
reply, whether it contains a `result` or an `error` and whether or not
the interaction generates events. If present, the ID MUST appear in
exactly one `xregtxid` User Property and MUST be a nonempty string,
unique within the Registry instance for its lifetime without regard
to case. Any transaction IDs present in the reply and the events for
the same interaction MUST match, including `error.txid`, event
`data.txid`, and the CloudEvents `xregtxid` extension attribute.

The User Property is reply-only and MUST be absent from non-`200`
replies. A request carrying it is invalid. The Registry MUST NOT echo
that property or disclose its value in an error reply. The client MUST
reject a reply as an xRegistry outcome if the property is repeated,
empty, present on a non-`200` reply, or observably inconsistent with
another transaction ID for the same interaction.

If the Registry plans to send `xregtxid` in a mutation's success reply,
it MUST include the property when
[checking whether the final success reply fits](#security-and-conformance).
MQTT Correlation Data still matches the request to its reply; it does not
identify the Registry interaction in an event.

## Downstream Deployment

The OPTIONAL `xreg-deploy/1` profile maps [Federation downstream
deployment](../federation/spec.md#downstream-deployment) to MQTT. The
[shared operation data](../federation/spec.md#deployment-operation-data)
and [conformance rules](../federation/spec.md#conformance) apply.
This profile uses the properties below, not the native Registry API's
User Properties such as `__protVer` and `__stat`.

The sender and receiver MUST verify the broker's identity and use
separate broker credentials. Each grant generation has its own pair of
nonempty, distinct request and reply Topic Names. Only the authorized
sender can publish requests and receive replies for the grant. Only
the receiver can receive those requests and publish replies. The
receiver uses the configured request topic to identify the grant and
replies only on the configured reply topic. A payload, client ID, or
MQTT property supplied by the sender does not establish a principal or
grant. Revocation MUST disable the mapping. A topic pair MUST NOT be
reused for a new grant generation.

| Property | Request | Reply |
| --- | --- | --- |
| Response Topic | REQUIRED: the configured reply topic for the grant. | MUST be absent. Publish to the configured reply topic. |
| Correlation Data | REQUIRED: 16 fresh, unpredictable octets. | REQUIRED: the request's 16 octets, unchanged. |
| Message Expiry Interval | REQUIRED: positive. | REQUIRED: positive and no greater than the interval on the delivered request. |
| Content Type | REQUIRED: `application/json`. | REQUIRED: `application/json`. |
| Payload Format Indicator | REQUIRED: `1`. | REQUIRED: `1`. |

If a request arrives on the wrong topic or its properties do not match
the table, the receiver MUST discard it without processing the payload
or sending a reply. The sender MUST verify the reply topic, properties,
and profile before using the result.

The UTF-8 JSON request contains exactly `profile` with value
`"xreg-deploy/1"`, `operation`, and `arguments`. The reply contains the
same `profile` and exactly one of `result` or `error`. `result` is the
success record and `error` is the
[shared error data](../federation/spec.md#deployment-errors), with its
error code returned directly. For malformed control data in an admitted
request, the receiver MUST report `invalid_request` if it can send a
conforming reply.

An `append` carries `data` as standard [RFC 4648][base64] Base64.
The encoding MUST include applicable padding and MUST NOT contain
whitespace. The decoder MUST reject noncanonical encodings.

For a control request or reply subject to `maxControlBytes`, count the
bytes of the complete UTF-8 JSON payload, including the Base64 `data`
string in an `append` request. Do not count MQTT headers or properties
against `maxControlBytes`. The `maxChunkBytes` limit counts only decoded
document bytes in one `append`.

The [MQTT deployment request schema](../federation/schemas/deployment-request.json)
validates JSON shape. The binding and model govern size, byte decoding,
XID, authorization, and commit behavior.

The following example appends two bytes at offset zero. The payloads omit
PUBLISH properties for brevity.

```json
{
  "profile": "xreg-deploy/1",
  "operation": "append",
  "arguments": {"stage": "upload-2", "offset": "0", "data": "YWI="}
}
```

```json
{
  "profile": "xreg-deploy/1",
  "result": {"nextOffset": "2"}
}
```

A repeated `append` can return `offset_mismatch` without changing the
stage. A repeated `commit` can return `stage_unavailable` even when
the first execution committed. That reply does not supersede a usable
success for the same exchange. If no usable success is available, the
sender follows [Recovery and
Synchronization](../federation/spec.md#recovery-and-synchronization).

## Annex A: Correspondence to the xRegistry HTTP Binding (normative)

This annex defines the native Registry API over MQTT. The client addresses
the Registry selected by the broker and topic base, whether or not that
Registry uses Federation. For every operation it implements, including
the [minimum native reads](#security-and-conformance), the serving
Registry MUST apply the [Core processing rules][core] and preserve the
xRegistry semantics of the corresponding [HTTP API][http-api] operation.
This includes creation, replacement, partial update, bulk processing,
deletion, version selection, conditional changes, and atomicity. No
HTTP endpoint, proxy, or tunnel is needed. Beyond the minimum mappings,
Core's optionality and applicable obligations remain in effect. The server
MUST report an unsupported operation or feature rather than substitute
a different one. Native operations use
the common [reply payload](#reply-payload).

### A.1. Native Requests and Targets

The request topic supplies the action and target under
[Request Topics and Validation](#request-topics-and-validation). After
applying that section's empty-payload rule, the request object permits only
`surface`, `view`, `flags`, `body`, and `page`, as defined below.

- `surface` selects a Registry service instead of an entity at `/`: use
  `capabilities`, `capabilitiesoffered`, `model`, `modelsource`, `export`,
  or `discovery`. It MUST be absent for other targets.
- `view` is `metadata` (the default) or `document`. An explicit
  `view: "metadata"` MUST be accepted wherever omission of `view` is
  legal. The serving Registry MUST treat both forms as the same
  default before checking allowed qualifier combinations. Use
  `document` only for operations mapped to the domain-document path of a
  Resource or Version, including `options` on that address. The only
  exception for a metadata-only Resource or Version is `read`: either
  view returns the same metadata. Use the metadata address for `options` or a
  mutation on a metadata-only type; a metadata-only write takes a
  metadata body. `delete` addresses the entity and does not take
  `view: "document"` on any type. The `doc` flag, not `view`, requests
  Core document-view serialization of metadata.
- `flags` is an object containing the [Core request flags][flags] in
  Section A.3. A flag does not change the legal target or operation.
- `body` carries the operation input in Section A.2. If the operation
  does not take input, `body` MUST be absent.
- `page` applies only to native collection reads. See
  [Section A.4](#a4-native-collection-pagination) for its shape and
  applicability errors.

In the table, HTTP paths are relative to the HTTP Registry root. `G` is
`/<GROUPS>/<GID>`, `R` is `G/<RESOURCES>/<RID>`, and `V` is
`R/versions/<VID>`. A surface or view shown in the table is a JSON member
of the native request, not part of `target`.

For a known native operation, the serving Registry MUST validate in
this order:

1. Check binding-defined member types and shapes. A malformed member
   produces `bad_request`. The `read` and `options` operations never
   take input. Any `body` member on either operation, even `{}` or
   `null`, fails this check before the Registry checks target syntax.
   For example, a malformed document wrapper or `page` object produces
   `bad_request` even if a well-formed flag does not apply to the
   operation. Check for unknown flag names here, as described in
   [Section A.3](#a3-request-flags).
2. Check target syntax and kind, qualifier combinations, and
   applicability under Core. Malformed entity XIDs and typed target
   paths produce `malformed_xid`. An invalid combination of operation,
   target, `surface`, or `view` produces `bad_request` unless a specific
   Core error applies. Check target-dependent `body` rules here once
   the target kind is known, including model-dependent document field
   placement under [Section A.2](#a2-inputs-and-results). For example,
   `body` MUST be absent on a single-entity `delete`. Use `bad_flag`
   where Core defines it for an inapplicable flag. See Section A.4 for
   `page` applicability.
3. Check support for the requested operation and features. An
   otherwise valid request for a mapping or feature that is not
   implemented produces `unsupported_operation`. A Registry that omits
   a minimum mapping is not conforming. If supported, process the
   operation under Core rules.

If independent checks fail in the same validation stage, the serving
Registry MAY report any applicable error from that stage. A
later-stage error MUST NOT override an earlier-stage error.

| HTTP API | MQTT action | Target and qualifiers |
| --- | --- | --- |
| `GET /` | `read` | `/` |
| `PUT /`, `PATCH /`, `POST /` | `replace`, `update`, `upsert`, respectively | `/` |
| `GET /export` or its Core export flags on `GET /` | `read` | `/` with `surface: "export"`, or a root read with the export flags and no `surface` |
| `GET /capabilities`, `PUT /capabilities`, `PATCH /capabilities` | `read`, `replace`, `update`, respectively | `/`, `surface: "capabilities"` |
| `GET /capabilitiesoffered` | `read` | `/`, `surface: "capabilitiesoffered"` |
| `GET /model` | `read` | `/`, `surface: "model"` |
| `GET /modelsource`, `PUT /modelsource` | `read`, `replace`, respectively | `/`, `surface: "modelsource"` |
| `GET`, `PATCH`, `POST`, `DELETE` on `/<GROUPS>`, `G/<RESOURCES>`, or `R/versions` | `read`, `update`, `upsert`, `delete`, respectively | The typed collection path |
| `GET G`, `PUT G`, `PATCH G`, `POST G`, `DELETE G` | `read`, `replace`, `update`, `upsert`, `delete`, respectively | `G`; `upsert` addresses its child Resource collections |
| `GET`, `PUT`, `PATCH` on `R$details` or `V$details` (also bare `PUT` or `PATCH` for a metadata-only type) | `read`, `replace`, `update`, respectively | `R` or `V`, `view: "metadata"` |
| `GET` or `PUT` on bare `R` or `V` for a document-bearing type | `read` or `replace`, respectively | `R` or `V`, `view: "document"` |
| `GET` on bare `R` or `V` for a metadata-only type | `read` | `R` or `V`, either view; returns metadata |
| `POST R$details` (or bare `POST R` for a metadata-only type) | `upsert` | `R`, `view: "metadata"`; creates or updates one Version |
| Bare `POST R` for a document-bearing type | `upsert` | `R`, `view: "document"`; creates or updates one Version |
| `DELETE R` or `DELETE V` | `delete` | `R` or `V`, metadata address; deletes the entity, not just its bytes |
| `GET`, `PUT`, or `PATCH` on `R/meta` | `read`, `replace`, `update`, respectively | `R/meta`; deletion is not supported |
| `OPTIONS` on a supported API target | `options` | A qualified address with another implemented native operation. Use its `target` and applicable `surface` and `view`; for a metadata-only type, use the metadata address. |
| `GET /.xregistry` | `read` | `/`, `surface: "discovery"` |

For a metadata-only Resource, the `upsert` request at `R` takes the
Version metadata body described in Section A.2.

By default, `surface: "export"` has the semantics of a Registry read
with `flags: {"doc": true, "inline": ["*", "capabilities", "modelsource"]}`.
A native read at `/` using those flags can request the same result
without `surface`. As for [HTTP export][http-export], a supported
explicit `inline` overrides the corresponding default. `doc` is implicit
and cannot be disabled: `doc: false` fails
[shape validation](#a1-native-requests-and-targets). Apply the validation
rules in [Section A.3](#a3-request-flags) to explicitly supplied flags,
including `inline`. Other valid, supported flags apply normally.
`discovery` returns the Core Registry discovery document with its
`registries` array; it is not Federation catalog selection.

`options` is OPTIONAL and does not modify data. Determine support
from the native operation mappings implemented for the same `target`
and applicable `surface` and `view`, not from whether the target entity
exists. `options` applies only if at least one other native operation
is implemented at that address. Operations at other addresses,
including another view of the same target, do not count. After request
validation, a valid `options` request at an address with no other
implemented native operation produces `unsupported_operation`.

The serving Registry MUST NOT make a lookup for entity presence a
condition of `options` support. Normal validation and access policy
still apply, and each listed operation retains its own rules for
looking up or creating an entity.

On success, `result.value` is an object with an `operations` array
that MUST list each supported native operation name for the queried
address exactly once, including `options`. The array MUST NOT include
operations supported only at other addresses. HTTP method and
cross-origin policy headers are not returned.

### A.2. Inputs and Results

For metadata and service mutations, `body` MUST have the shape of the
corresponding Core input. For example, collection `upsert` and `update`
take a map keyed by member ID; `upsert` at `/` or `G` takes only the
named nested collections. The `upsert` operation at `R` takes the
input for one Version. The presence or absence of `versionid` follows the
[HTTP Resource `POST` rules](../../core/http.md#post-groupsgidresourcesrid).
Omitted mutable fields, explicit `null`, and nested values have their
existing replace or update semantics. A collection `delete` accepts the
same OPTIONAL map of member IDs to objects with an OPTIONAL `epoch`;
omission requests deletion of the entire collection under Core's rules.
A single-entity `delete` uses
`flags.epoch` for a precondition, not a body.

For `replace`, `update`, and `upsert`, put an epoch precondition in the
Core mutation body, including the applicable per-member body, or in
`body.metadata` for a domain-document write. `flags.epoch` is valid only
on a single-entity `delete`. Specifying it elsewhere produces `bad_flag`;
the server does not choose between it and a body epoch.

For a domain-document `replace` or `upsert`, `body` MUST be an object
with `document` and at most one other member, the OPTIONAL `metadata`
object. The `document` object MUST contain exactly one of `base64`
(exact bytes) or `url` (a Core external document reference). It MAY
also contain `contenttype`, but no other member. A malformed wrapper,
including an unknown member of `body` or `document`, produces
`bad_request` during shape validation. Core extension attributes in
`metadata` are governed by Core. Use the shared
[byte and media-type rules](#document-bytes).
An empty Base64 string supplies a zero-byte document, not a URL or
missing input. Use Core JSON types for the xRegistry attributes in
`metadata`, including any supplied IDs and epoch. Only
`document` supplies the bytes, media type, or external document locator.
At applicability validation, the Registry MUST reject `body.metadata`
with `bad_request` if it supplies any of those inputs under the selected
model. Do not reject an attribute by spelling alone; a name with a
different meaning under that model still follows Core rules. A partial
update of domain bytes is not supported.

For example, the following replaces the bytes of an exact Version, provided
its epoch is still `3`. The request topic is
`registries/supplier/replace/documents/main/assets/item/versions/v2`:

```json
{
  "view": "document",
  "body": {
    "metadata": {"epoch": 3},
    "document": {"base64": "djIK", "contenttype": "text/plain"}
  }
}
```

For every native success, the `200` reply's `result` MUST contain `value`.
Reads of metadata use Core API view unless the `doc` flag requests
document view. If metadata is returned directly in `value`, then
`value` is the root for any document-local JSON Pointers.
The `model`, `modelsource`, `capabilities`, and
`capabilitiesoffered` surfaces return the corresponding objects, not a
combined result. For a domain-document success, `result.value` MUST be
an object with exactly two members: `document`, with the same shape
as document input, and `metadata`, the Core metadata object that
accompanies the document. An unknown member in `result.value` or
its `document` object makes the reply invalid; the client MUST NOT
interpret it as an xRegistry outcome. The wrapper rules do not
restrict Core extension attributes in `metadata`.
In these read or write results, `metadata` uses Core API view unless
`flags.doc` requests document view. The flag affects only `metadata`,
which is the root for any document-local JSON Pointers. The `metadata`
object MUST NOT also inline the document returned in `document`.
Other applicable Core serialization rules still apply.
For external content, the native reply carries the URL HTTP would use
as its redirect destination. This does not authorize retrieval.

For a successful native `read` of a Resource or Version with
`view: "document"`, the serving Registry MUST return the document
wrapper for a document-bearing type or direct Core metadata for a
metadata-only type. If the client has no model known to apply to the
reply, either otherwise conforming form is acceptable. If a model
known to apply rules out the returned form, the client MUST reject
the reply. Do not infer the model from the reply members. For Federation,
the resolver MUST also meet the [applicable model rules][federation-mqtt].

This `200` reply payload for the native Version document operation above
omits other Core metadata attributes:

```json
{
  "result": {
    "value": {
      "document": {"base64": "djIK", "contenttype": "text/plain"},
      "metadata": {
        "versionid": "v2",
        "xid": "/documents/main/assets/item/versions/v2"
      }
    }
  }
}
```

Successful mutations return the corresponding result after processing;
collection `update` and `upsert` return only the processed members, not
the entire collection. A successful `delete` returns `value: null`.

- For `replace` or `update` corresponding to a single-entity `PUT` or
  `PATCH`, `location` MUST be present if the operation creates that
  entity. If the address is a single Resource or Version and the
  operation creates a Version, `contentlocation` MUST be present.
- For a Resource `upsert` that creates a Version, both `location` and
  `contentlocation` MUST be present and identify the new Version. For
  a Resource `upsert` that updates an existing Version, both MUST be
  absent.

In other cases, the corresponding member MUST be absent. The value of
`location` is the new entity's API-view `self` URI; the value of
`contentlocation` is the exact new Version's API-view `self` URI. Use
these URIs even when `value` uses document view. A client MUST
reject a reply whose inclusion or omission of either member violates
these rules when the violation can be established from the operation
or known outcome. The client does not have to infer whether a mutation
created an entity or Version when that fact is not observable.

Before committing a mutation, the serving Registry MUST ensure it can
produce any creation and Version navigation URIs the result requires.
If it cannot, it MUST reject the mutation with `unsupported_operation`
rather than commit and then report failure to construct the result.
These members describe Core results; they do not set `__stat` or
carry HTTP headers. Use `error` instead of `result` when the operation
fails. For example, if the Version's epoch does not match the one in
the native replace request above, the `200` reply can carry this payload:

```json
{"error": {"code": "mismatched_epoch"}}
```

`origin` and `memberorigins` follow [Result Provenance](#result-provenance).

#### Navigation URIs

An MQTT-only Registry MUST use retrievable MQTT URIs for Core
API-view navigation. A Registry that supports another binding MAY use
that binding's URI scheme if lookup is defined and the URI is retrievable.
The client MUST apply caller policy before following a URI for either
binding. A Core [`self` URI][self] locates retrievable metadata.

If no supported binding can represent a Core-required navigation URI
in a retrievable form for a native read, the serving Registry MUST
fail the read with `unsupported_operation` rather than supply a
placeholder URI. This rule does not override applicable access-policy,
transient-failure, size-limit, or more specific errors.

The MQTT read URI format is `mqtts://host[:port]/<encoded-topic>`
with the OPTIONAL query below. `<encoded-topic>` is the full `read`
request topic, including its topic base and target, encoded as described
below. The broker authority follows the [advertisement rules](#advertisement).

The URI path starts with one `/` before the topic. In the topic, keep `/`
separators and percent-encode every other UTF-8 octet except
[URI unreserved characters][rfc3986]. Preserve case and trailing `/`.
A client MUST parse the raw path before normalization, decode each
segment once, and reject malformed UTF-8, decoded `/` within a segment,
and literal or decoded `.` and `..` segments. It MUST re-encode the path
and reject a noncanonical encoding, except for the case of hexadecimal
digits in percent escapes. It MUST validate the decoded MQTT Topic Name.

Before publishing, the client MUST verify that the topic matches exactly
one authorized Registry's known `<topicbase>/read` followed by a valid
target path beginning with `/`. The authorized route comes from catalog
selection or configuration, not from searching for a `read` level in an
untrusted URL. A client MUST NOT publish a navigation request to a
mutation topic. When the URI has no query, the client sends an empty payload
or `{}` under the [request property rules](#mqtt-publish-properties).

An MQTT navigation URI MUST NOT contain a fragment. Its query takes
one of these forms for a valid read address:

- No query for a Registry, entity, or collection metadata URI.
- Exactly `?view=document` for a Resource or Version document URI.
- Exactly `?surface=<name>` for a Registry service URI with target `/`,
  where `<name>` is an allowed
  [`surface` value](#a1-native-requests-and-targets).

The client MUST reject other query forms, including repeated members and
combined qualifiers. It maps the selected qualifier to the corresponding
JSON member without changing the request topic.

For example, `mqtts://broker.example.com/registries/supplier/read/`
locates the Registry. The URI
`mqtts://broker.example.com/registries/supplier/read/documents/main/assets/item`
locates Resource metadata. The `self` URI contains the Registry's read
address followed by the Resource XID, with URI escaping as above.
Adding `?view=document` requests the domain document without changing
the XID or setting `flags.doc`. Core's document-view pointers retain
their usual meaning.

### A.3. Request Flags

Only the flag names defined in this section are valid in a native
request's `flags` object. An unknown name makes the request malformed
and produces `bad_request` during shape validation. `limit` in enabled
capabilities advertises pagination support; in a request use `page.limit`,
not `flags.limit`.

Each supported flag MUST follow Core's rules for what it means and where
it can be used. To request a presence-only flag (`binary`, `collections`,
or `doc`), set it to JSON `true`; otherwise omit it. The
value `false` is a malformed flag value and produces `bad_request`.
The [Core `binary` flag][binary] selects the `<RESOURCE>base64` attribute
instead of `<RESOURCE>` for an inlined domain document; it does not
cause an inline or change the JSON reply payload format. Use a Core
unsigned integer for `epoch` and a string for `specversion`. These
values are not HTTP query parameters. For `epoch` placement, see
[Section A.2](#a2-inputs-and-results).

| Flag | JSON form in `flags` |
| --- | --- |
| `filter` | Nonempty array of nonempty arrays of Core filter expressions as strings. Each inner array is an AND; the outer array is an OR. |
| `ignore` | Nonempty array of Core ignore values as strings; `["*"]` requests all supported values. |
| `inline` | Nonempty array of Core inline paths as strings; `"*"` is a path value. |
| `setdefaultversionid` | A Version ID string, `"request"`, or `null` as defined by Core. |
| `sort` | One string in Core's sort attribute and direction notation, such as `"labels.stage=desc"`. |

Array entries are individual values, not HTTP comma-separated query
strings. If a recognized flag is inapplicable, the server MUST report
the applicable Core error, such as `bad_flag` for `collections` on a
Resource. If it is valid and applicable but unsupported, the server
MUST report `unsupported_operation`. See
[Section A.1](#a1-native-requests-and-targets) for validation order.
The `filter` flag does not require a unique match on a collection read.

A native collection result MUST include `order` if it is paginated or
sorted, whether sorted by default or by the `sort` flag. An unsorted,
unpaginated native collection result MAY include `order`. It MUST be
absent from other results.

When present, `order` is an array of member IDs in returned order, with
exactly one entry for each key in `value`. The array preserves ordering
for clients that do not retain JSON object member order. It does not
guarantee the same order across reads. The
[Core Sort Flag][sort] defines default sorting; this rule does not
require default sorting of unpaginated results.

### A.4. Native Collection Pagination

A server supporting the [Pagination extension][pagination] over MQTT
advertises `limit` in its enabled `flags`. A `page` object MUST contain
exactly one member: `limit` for an initial native collection read, or
`cursor` for a continuation. For example, use `page: {"limit": 100}`.

The request's `page.limit` and the reply links' `count`, `offset`, and
`limit` MUST use unsigned decimal JSON number tokens: `0` or a token
matching `[1-9][0-9]*` in its entirety. Signs, fractions, exponents, and
JSON strings are not valid. The values MUST be represented exactly,
without rounding. The request's `page.limit` ranges from 1 through
18446744073709551615.

To obtain another page, the client sends the same read with
`page: {"cursor": "<token>"}` in place of the initial `page` object.
After request validation, the `target` string MUST match the original
read's `target` exactly. The applicable effective `surface` and `view`
and all applicable effective flags, including `filter` and `sort`,
MUST also match. Compare these flags even if they have no effect on
the particular data being read. For this comparison, omitted `flags` and
`flags: {}` are equivalent. Omitted `view` and `view: "metadata"` are
equivalent wherever omission is legal, as specified in
[Section A.1](#a1-native-requests-and-targets).

Compare the effective flag values structurally after validation and
application of existing defaults. Ignore object member order, JSON
whitespace outside strings, and differences in JSON escape spelling.
Array elements MUST match in order, and decoded strings MUST match
exactly. Do not rewrite filter expressions to test logical equivalence.
For example, reversing two distinct conjuncts in a `filter` group
makes the continuation out of scope even if they select the same
members.

The cursor is an opaque nonempty string provided by the server. It
is scoped to those read parameters, the initial `limit`, and the
authorized caller and Registry context. Serving Registry policy
determines the caller context. The continuation uses the original
limit without sending it again.

Check the `page` object during native shape validation. A malformed
object produces `bad_request`. For a well-formed `page` object, check
applicability before checking support. For this check, first rule out
collection mutations, including a collection `delete`: return
`bad_request` because `page` is for reads. For other operations with
a non-collection result, return Core `pagination_noncollection`.

An otherwise valid request for pagination when the Registry does not
support it produces `unsupported_operation`. When processing a
continuation, the server MUST reject an invalid, expired, or
out-of-scope cursor with `bad_request`. It MUST NOT silently start a
new sequence.

For a Federation continuation, `bad_request` alone does not establish
inconsistency in the page chain. Preserve the specific native failure and
any safe diagnostic. Report `inconsistent_snapshot` only when evidence
establishes a conflict in the chain. A failed continuation is not evidence
of absence and does not permit a silent restart.

The serving Registry MUST NOT start pagination unless the client
requests it. A successful native collection read with `page.limit`
or `page.cursor` MUST return a `page` object in `result`, even for
an empty or one-page sequence. `result.page` MUST be absent from all
other results. A collection read without a `page` request returns the
complete collection or the limit failure defined in this binding.

For a paginated result, `value` contains the members on that page.
The number of members MUST NOT exceed the original `limit`, including
on continuations. `page` contains `links`, an array of objects with a
string `rel` and `cursor`. A `next` link MUST be present if another
page exists and MUST be absent on the last page. Use the
[Pagination link relations and attributes][page-links], including its
[`rel`](../../pagination/spec.md#rel) semantics.
Link objects MAY also contain `count`, `offset`, `limit`, and
`expires`. When present, `count`, `offset`, and `limit` use the decimal
token syntax above and MUST be in the unsigned 64-bit range, subject to
the [Pagination server attribute constraints][page-links] for those fields.
Pagination [`expires`](../../pagination/spec.md#expires), if present, is a
JSON string in the [Core timestamp][core-types] format. The server
does not send an HTTP `Link` header, and a cursor does not imply an
immutable snapshot. Each page is one logical reply and follows the
[same transfer limits](#security-and-conformance) as an unpaginated
collection, document, or export reply.
HTTP byte ranges and HTTP conditional headers have no MQTT counterpart
here; Core epoch preconditions still apply.

## References

- [xRegistry Federation][reads]
- [xRegistry Core document view][doc]
- [MQTT Version 5.0][mqtt5]
- [RFC 2119: Requirement Levels][rfc2119]
- [RFC 4648: Base-N Encodings][base64]
- [RFC 9562: UUIDs][uuid]

[reads]: ../federation/spec.md#read-operations
[federation-mqtt]: ../federation/spec.md#mqtt-native-reads
[binding-selection]: ../federation/spec.md#discovery-and-binding-selection
[snapshots]: ../federation/spec.md#snapshots-and-completeness
[core]: ../../core/spec.md
[events]: ../../core/events.md
[cloudevents-mqtt]: https://github.com/cloudevents/spec/blob/v1.0.2/cloudevents/bindings/mqtt-protocol-binding.md
[http-api]: ../../core/http.md#registry-http-apis
[http-export]: ../../core/http.md#get-export
[core-errors]: ../../core/spec.md#error-processing
[core-types]: ../../core/spec.md#data-types
[self]: ../../core/spec.md#self-attribute
[xid]: ../../core/spec.md#xid-attribute
[ids]: ../../core/spec.md#singularid-id-attribute
[collections]: ../../core/spec.md#registry-collections
[flags]: ../../core/spec.md#request-flags
[binary]: ../../core/spec.md#binary-flag
[sort]: ../../core/spec.md#sort-flag
[pagination]: ../../pagination/spec.md
[page-links]: ../../pagination/spec.md#server-attributes
[errors]: ../federation/spec.md#errors
[advertisements]: ../models/registry/spec.md#51-common-fields
[selection]: ../models/registry/spec.md#62-advertisement-selection
[catalog-errors]: ../models/registry/spec.md#8-error-handling
[doc]: ../../core/spec.md#doc-flag
[media-type]: ../../core/spec.md#contenttype-attribute
[mqtt5]: https://docs.oasis-open.org/mqtt/mqtt/v5.0/mqtt-v5.0.html
[rfc2119]: https://www.rfc-editor.org/rfc/rfc2119
[rfc3986]: https://www.rfc-editor.org/rfc/rfc3986#section-2.3
[base64]: https://www.rfc-editor.org/rfc/rfc4648#section-4
[uuid]: https://www.rfc-editor.org/rfc/rfc9562#section-5.4
