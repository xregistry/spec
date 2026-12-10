# xRegistry HTTP Federation

<!-- words: federationprofiles modelsource weburl xregurl xid xids -->
<!-- words: revalidation revalidate revalidated etag etags nfc -->
<!-- words: readme reparsing uncacheable validators website -->
<!-- words: workingdrafts -->
<!-- words: sequencediagram -->
<!-- words: federationerror revalidates -->
<!-- words: coreerror inspectstage inspecttarget nextoffset -->
<!-- words: unprocessable -->
<!-- words: registryuri -->

## Abstract

This specification defines how a federation resolver uses the existing
[xRegistry HTTP binding][core-http] to perform
[xRegistry Federation](../federation/spec.md) reads. It specifies catalog
bootstrap, binding selection and capture requirements without changing
the Core HTTP API. The OPTIONAL [downstream deployment
profile](#downstream-deployment) defines a separate HTTPS API.

**Status:** Unreleased working draft for xRegistry Core Version 1.0-rc4.

## Table of Contents

- [Notations and Scope](#notations-and-scope)
- [Motivation and Example](#motivation-and-example)
- [Advertisement and Bootstrap](#advertisement-and-bootstrap)
- [Registry Root and Version Discovery](#registry-root-and-version-discovery)
- [Native Read Mapping](#native-read-mapping)
- [Metadata, Documents and Versions](#metadata-documents-and-versions)
- [Literal Label Selection](#literal-label-selection)
- [Pagination and No-Filter Fallback](#pagination-and-no-filter-fallback)
- [HTTP Validators and Partial Content](#http-validators-and-partial-content)
- [Redirects and Authorization Boundaries](#redirects-and-authorization-boundaries)
- [Live Capture and Errors](#live-capture-and-errors)
- [Downstream Deployment](#downstream-deployment)
- [Conformance and Offline Examples](#conformance-and-offline-examples)
  - [Concrete Read Sequences](#concrete-read-sequences)
- [References](#references)

## Notations and Scope

The key words "MUST", "MUST NOT", "REQUIRED", "SHALL", "SHALL NOT",
"SHOULD", "SHOULD NOT", "RECOMMENDED", "MAY", and "OPTIONAL" are to be
interpreted as described in [RFC2119][rfc2119].

Core defines entity types, IDs, labels, and
[default Versions][core-default].
It also defines [`xref`][core-xref], [document view][core-doc], errors,
and request flags. The [HTTP binding's representation rules][http-views]
defines methods, paths, `$details`, HTTP metadata headers, and the wire
representation of flags. [HTTP Semantics][http] and [HTTP Caching][cache]
define HTTP processing. This document's read requirements apply to
federation resolvers. They neither require servers to implement an
OPTIONAL Core API nor redefine CRUD operations.

In the tables, `B` is the selected Registry root URL, `G` is
`/<GROUPS>/<GID>`, `R` is `G/<RESOURCES>/<RID>`, and `V` is
`R/versions/<VID>`. Collection names come from the selected model.
`B + path` means appending the path below the Registry base path with one
separating slash, not resolving a leading-slash URI against the host.

## Motivation and Example

An existing xRegistry HTTP service can be a federation source through
its current API. A consumer-side resolver can select the service through its
catalog entry, or a federating API server can read the service on behalf of
its HTTP clients.

For example, a source advertised at
`https://first.example.com/services/xreg/` can supply the Resource at XID
`/documents/main/assets/item`. The resolver reads metadata from that
Resource's `$details` URL, obtains the explicit default Version choice and
reads the selected document through its Version URL. The server hosting
the consumer-visible Registry can perform those steps after a local Resource
miss. A local shadow Resource takes precedence as described by the
[shared resolution model](../federation/spec.md#design-resolving-a-consumer-request).

A catalog advertisement describes how to access the source; it does not
establish that live reads form an immutable snapshot or that the source
honors unsupported query flags. The resolver uses the source's HTTP
capabilities, pagination, and conditional requests while preserving its
authorization boundaries.

## Advertisement and Bootstrap

An HTTP advertisement has `binding: "http"` as defined by the
[Registry domain](../models/registry/spec.md#511-binding), an absolute
HTTP(S) Registry-root `endpoint`, and no recognized parameter keys in this
version. An omitted `parameters` object is equivalent to an empty one.
The advertisement's `endpoint` MUST NOT have embedded credentials,
a query or a fragment.
The resolver MUST report `invalid_package` for an invalid advertisement
and `unsupported_operation` for unknown parameters on the selected
advertisement. It MUST report `policy_denied` for an otherwise valid
endpoint denied by caller policy and MUST NOT contact that endpoint.

The [Registry domain's selection procedure](../models/registry/spec.md#62-advertisement-selection)
validates common advertisement fields before ranking, including whether
each HTTP endpoint satisfies the endpoint rules above. An invalid HTTP
endpoint makes the catalog input invalid even if that advertisement would
not be selected. Binding-specific parameter validation applies only to the
selected advertisement. These checks do not require contacting unselected
endpoints.

```json
{
  "binding": "http",
  "endpoint": "https://first.example.com/services/xreg/",
  "priority": 0
}
```

Selection, priorities, ties, and implicit `xregurl` handling follow
[Federation discovery](../federation/spec.md#discovery-and-binding-selection).
`weburl` is a website, not an API fallback.

A resolver bootstrapping from a catalog MUST read the catalog Registry's
model before interpreting the catalog's `categories` and `registries`
collections. The catalog Resources have `hasdocument: false`, so the
resolver reads `xregurl`, `weburl`, `registryuri`, and any
`federationprofiles` from the catalog Resource Version's metadata.

If the caller selects an explicit catalog-description Version, the resolver
uses that Version. Otherwise, it uses the catalog Resource's Core default
Version. The described Registry's `registryid` need not equal the catalog
entry ID.

The chosen advertisement establishes a new Registry context. The resolver
MUST discover the target's version, model, and capabilities independently
of the catalog. If an identity is expected, it applies the
[Federation identity check](../federation/spec.md#registry-identity)
to the selected root. The resolver MUST NOT transfer catalog credentials,
compatibility assumptions, or label requirements to that target.

## Registry Root and Version Discovery

The advertised root can have an arbitrary base path. For example, XID
`/documents/main/assets/item` at
`https://first.example.com/services/xreg/` is below
`/services/xreg/documents/main/assets/item`, not `/documents/main/assets/item`.
The initial root request uses the advertised root itself. When constructing
descendant URLs from typed XIDs, the resolver MUST retain the complete base
path of the selected root `B`, preserve case-sensitive Core IDs and encode
path segments without double encoding. A resolver MUST NOT derive global
entity identity by splitting an arbitrary URL.

The HTTP binding's
[`Link` with `rel=xregistry-root`][root-link]
identifies the Registry root for the received representation. The resolver
MUST resolve the link in its HTTP response context under
[RFC 8288](https://www.rfc-editor.org/rfc/rfc8288#section-3) and apply the
same locator policy as for other links.

Consider only `xregistry-root` assertions applicable to that
representation under RFC 8288. After resolving those references, the
resolver MUST compare the resulting URL strings exactly, without further
equivalence normalization. Treat identical strings as one assertion. An
HTTPS URL with an explicit `:443` is distinct from the otherwise identical
URL that omits the port. If an applicable assertion is malformed, or
applicable assertions resolve to distinct root URLs, the resolver MUST
report `invalid_package` rather than choose a root.
If no applicable assertion is present, use the effective URL of the verified
Registry-root response.

Before using a linked root as `B`, the resolver MUST establish that it
serves the same selected Registry and view and passes the caller's
destination and access checks. The resolver MUST use the verified linked
root for subsequent requests. The caller's trust policy determines what
evidence is sufficient, such as a trusted configured mapping from the
advertised root to the serving root. An authenticated link, permission to
contact its destination, and matching `registryid` and model do not, on
their own or together, prove that the roots serve the same Registry and view.

If a single well-formed assertion indicates a relocation but
the evidence is insufficient, the resolver MUST report
`unsupported_operation`. If policy denies access, retrieval fails, or a
check establishes contradictory state, report the specific failure under
[Live Capture and Errors](#live-capture-and-errors). Do not assume the
roots are interchangeable or try another advertisement. A relocated root
MUST preserve any selected Publication context or other revision pin. It
does not authorize forwarding credentials across a trust boundary.

Before interpreting model-dependent entities, the resolver MUST obtain a
valid `specversion` from the Registry representation. The resolver MUST
report `invalid_package` if the value is missing or malformed and
`unsupported_version` if the version is unsupported. Successful JSON parsing
does not establish compatibility.
Where supported, the resolver MAY use Core's
[`specversion` flag][core-specversion] to request a
compatible representation. The resolver MUST verify the returned version
and MUST NOT treat a silently ignored query parameter as successful
negotiation.

`GET B/model` retrieves the interpreted model. When available,
`GET B/modelsource` retrieves the client-provided source, preserving
information such as shared Resource type definitions. The resolver keeps
these documents distinct: a missing source is not an empty effective model,
and `{}` returned by a supported `/modelsource` retains its Core meaning.

`GET B/capabilities` retrieves
[enabled capabilities][core-capabilities].
A resolver MAY use already inlined capabilities or request supported
inlining. It MUST NOT assume that `filter`, `inline`, pagination, `/export`
or writes are enabled.

Before composing the selected view, the resolver MUST apply the shared
[resolution-owner signal](../federation/spec.md#signaling-who-performs-resolution).
With `federation.resolution: "producer"`, the resolver reads the view
directly without traversing its catalog. The resolver defaults to consumer
resolution only after obtaining the selected view's enabled capabilities
and finding that they omit `federation`. If the capabilities API is
unsupported and no equivalent enabled representation is available, the
resolver MUST report `unsupported_operation`. If retrieval fails, the
resolver MUST report that failure rather than default to consumer
resolution.

An absent capabilities API, an absent flag, or `flags: null` provides no
positive evidence for that flag.

[`/capabilitiesoffered`][core-offered] describes
choices that can be enabled. It does not report the currently enabled
capabilities.

When an OPTIONAL read API is unavailable, a resolver MAY use an equivalent
already obtained representation, a supported inline request, or an
advertised Core `/export` document. It MUST preserve the requested view
and completeness. If no equivalent read exists, it MUST return
`unsupported_operation`, not an invented empty entity or collection.

## Native Read Mapping

The following table maps the common abstract requests to existing HTTP
requests. It does not define request envelopes sent to the server. The
abstract target of `model` and `capabilities` is `/`; the `/model` and
`/capabilities` paths in this table are HTTP API paths rather than entity XIDs.

| Abstract operation and target | Native HTTP request | Result |
| --- | --- | --- |
| `entity`, `/` | `GET B` | Registry metadata. |
| `collection`, `/<GROUPS>` | `GET B/<GROUPS>` | Map keyed by Group ID. |
| `entity`, `G` | `GET B + G` | Group metadata. |
| `collection`, `G/<RESOURCES>` | `GET B + G/<RESOURCES>` | Map keyed by Resource ID, containing Resource metadata. |
| `entity`, `R`, document-bearing type | `GET B + R$details` | Resource metadata, including the default Version projection in API view. |
| `entity`, `R`, metadata-only type | `GET B + R` | Resource metadata. `$details` is also accepted by Core but is unnecessary. |
| `entity`, `R/meta` | `GET B + R/meta` | Resource Meta entity, not default Version metadata. |
| `collection`, `R/versions` | `GET B + R/versions` | Map keyed by Version ID, containing Version metadata. |
| `entity`, `V`, document-bearing type | `GET B + V$details` | That Version's metadata. |
| `entity`, `V`, metadata-only type | `GET B + V` | That Version's metadata. |
| `document`, `R`, document-bearing type | `GET B + R` | Default Version document. If HTTP returns a Core external-document redirect, apply the [redirect rules](#redirects-and-authorization-boundaries). |
| `document`, `V`, document-bearing type | `GET B + V` | Explicit Version document. If HTTP returns a Core external-document redirect, apply the [redirect rules](#redirects-and-authorization-boundaries). |
| `document`, metadata-only `R` or `V` | No document request | `unsupported_operation`. The unsuffixed URL would return metadata. |
| `model`, `/` | `GET B/model`. `GET B/modelsource` when available | Effective model and available source, kept distinct. |
| `capabilities`, `/` | `GET B/capabilities` or equivalent enabled map | Enabled capabilities for this endpoint and caller. |

Collection, Meta, Group and Registry URLs do not take `$details`.
`Accept: application/json` cannot replace `$details`, because a domain
document can itself be JSON.

The existing `GET B/export` convenience path, if supported, is precisely
`GET B?doc&inline=*,capabilities,modelsource` with Core's flag semantics.
It is not a federation-specific snapshot API. A resolver consuming an
export MUST resolve document-local pointers within that returned document,
not against `B` or a request URL.

## Metadata, Documents and Versions

A Resource's API-view `versionid` projects the default Version;
[`meta.defaultversionid`][core-defaultversionid]
records which Version was selected. A resolver MUST NOT substitute lexical
order, modification time, enumeration order or the greatest Version
identifier for that default choice.

An explicit Version target MUST select that exact, case-sensitive Version.

When a multi-request operation needs both default metadata and bytes, the
resolver SHOULD record the selected default Version ID and use its explicit
Version URLs for subsequent requests.

A resolver reporting a capture as consistent MUST detect changes to the
selection. A live Version can change without its Version ID changing.
Rechecks can reveal changes but do not prove snapshot consistency. See
[Live Capture and Errors](#live-capture-and-errors) for the limits of
revalidating individual responses.

The following partial exchange uses the non-root base from the advertisement.
Model, Core version and enabled-capability discovery precede these reads.
The paths use the existing `item` example. Response labels show only the
values needed to explain selection, not complete HTTP or JSON messages.

```mermaid
sequenceDiagram
    participant R as Resolver
    participant H as HTTP service
    R->>H: GET /services/xreg/documents/main/assets/item$details
    H-->>R: Resource metadata, projected versionid = v1
    opt Confirm the selection in Resource Meta
        R->>H: GET /services/xreg/documents/main/assets/item/meta
        H-->>R: Meta, defaultversionid = v1
    end
    R->>R: Retain selected Version v1
    R->>H: GET /services/xreg/documents/main/assets/item/versions/v1
    H-->>R: Exact domain bytes, even when the document is JSON
    opt Recheck for changes during capture
        R->>H: Recheck selection and dependent representations
        H-->>R: Current metadata or HTTP revalidation response
        R->>R: Report inconsistent_snapshot if the selection or representation changed
    end
```

Figure 1 (informative): metadata selects the Version. Its explicit URL reads
the document without resolving the default again. Version metadata instead
uses that Version URL with `$details`, not another mandatory request in this
sequence.

A metadata-only type has no document request. If the resolver detects a
selection change while trying to capture the selected state, it reports
`inconsistent_snapshot` rather than continuing with newer bytes. See
[Live Capture and Errors](#live-capture-and-errors) and the
[concrete read sequences](#concrete-read-sequences).

For document-bearing types, body `self` links to Resource/Version metadata
include `$details` in API view, as specified by Core HTTP. Metadata-only
types' `self` links MUST NOT include it. In document view, pointers are
relative to the returned JSON and never include `$details`. The resolver
MUST preserve Core navigation semantics rather than replace `self` with an
endpoint label.

Raw document reads use the domain media type and bytes. Core's
`xRegistry-` headers carry accompanying metadata and follow Core HTTP's
[header serialization rules](../../core/http.md#http-header-names). HTTP field
names are case-insensitive; a resolver cannot recover distinct map keys
that differ only in case from colliding field names.
A zero-byte document is a successful empty byte sequence, not a missing
document. The four bytes `null` in a JSON document are also successful
content, not an empty document. A resolver that inlines those bytes in
Core metadata MUST use `<RESOURCE>base64`, not `"<RESOURCE>": null`.
Absent content and metadata-only types MUST remain distinguishable.

For a Federation `document` result that returns bytes or a locator, the
resolver MUST identify the exact supplying Version XID. For a non-alias
Resource read, the checked `xRegistry-versionid` in the same Core `200`
or `303` response can identify that Version under the verified Resource XID.
`Content-Location`, when present, identifies the default Version as Core
specifies; use it as supplier evidence only after verifying that it names
the actual Version in the selected source context. An exact-Version read
from the supplying Resource identifies the supplier when the response is
verified to belong to that Version.

For an alias, the resolver can establish the supplier by verifying the
authorized one-hop Core `meta.xref` target and obtaining the result from
that target's exact selected Version. A resolver can use a producer-resolved
service's documented origin information if it verifies that the information
applies to the response. An alias-facing URI or header, a redirect
destination, or a later observation of the default does not identify the
supplier of a response already obtained. Keep the selected Registry, view,
Version selection and any revision pin. Apply the
[redirect and authorization rules](#redirects-and-authorization-boundaries)
on every retrieval path.

If an otherwise valid document result lacks evidence of its exact supplier,
the resolver MUST report `unsupported_operation`. Preserve more specific
failures and verified conflicts in the selected state. Lack of supplier
evidence does not establish absence or permit fallback to another source
or advertisement.

For byte-preserving capture, raw Version reads or supported Core `binary`
serialization are appropriate. Reparsing and pretty-printing JSON is not
byte preservation.

Core `meta.xref` is same-Registry, same Resource model type and one hop.
Source IDs and navigation are source-relative. A dangling target or a
target that is itself an alias keeps Core's minimal source serialization.
Document view MUST NOT expand an alias. Document-view requests below its
`versions` preserve `cannot_doc_xref`. Federation MUST NOT reinterpret an
absolute remote URL as `xref`.

A Version's `<RESOURCE>url` identifies domain content, not a remote
metadata alias. Following it does not merge remote Versions, rewrite source
IDs or change the selected Registry context.

## Literal Label Selection

The common selector looks up an exact label key and compares its string
value using Core's case-insensitive comparison. Labels are OPTIONAL, and
their values can be empty. An absent label does not match an empty value.
The resolver
MUST NOT require a language label, impose NFC normalization, infer a locale
from a category, or interpret the caller's `*` as a wildcard.

A supported [HTTP filter][core-filter] can reduce the
candidate set only if using it preserves
[source precedence and case-sibling checks](../federation/spec.md#local-resources-and-ordered-sources)
and the [shared selector outcome](../federation/spec.md#selectors). The
resolver MUST construct
[Core dot notation][core-dot] relative to
the requested collection while preserving the selector's literal meaning.
It MUST escape a literal wildcard using Core's backslash escape
before URI encoding. It MUST quote label keys containing dot-notation
operators using Core bracket notation. For example:

| Selector | Core expression before URI encoding |
| --- | --- |
| `{"label":"stage","value":"PRODUCTION"}` | `labels.stage=PRODUCTION` |
| `{"label":"note","value":""}` | `labels.note=` |
| `{"label":"note","value":"A*B"}` | `labels.note=A\*B` |
| `{"label":"release.channel","value":"stable"}` | `labels['release.channel']=stable` |

One encoded literal-wildcard request is:

```http
GET /services/xreg/documents/main/assets?filter=labels.note%3DA%5C%2AB HTTP/1.1
Host: first.example.com
```

The common selector is narrower than Core's filter language. For example,
the literal string `null` is not Core's missing-attribute expression.
If literal commas, quotes, backslashes, or other syntax cannot be represented
unambiguously by a supported filter, the resolver MUST use local selection
over an unfiltered collection rather than invent an escaping extension.
URI encoding alone does not escape Core expression syntax.

Even after requesting a filter, the resolver MUST apply the same literal
comparison to the returned candidates. Core permits a server to ignore
unsupported query flags, so a nonempty response does not establish that the
server applied the filter.

## Pagination and No-Filter Fallback

A resolver MUST process collection pages according to the
[pagination specification](../../pagination/spec.md). It MUST follow each
necessary `Link` with `rel=next`, resolve a relative link against the
response request URL, and then use that link without editing its query.
An empty page does not end the read while a `next` link is present.
The resolver MUST NOT synthesize page numbers, reattach the original filter,
or add `limit` to subsequent links. Pagination links are subject to the same
credential and locator policy checks as redirects.

To establish a unique label match, the resolver needs the complete relevant
candidate set. A first-page match alone is insufficient. Complete enumeration
with no match yields `not_found`; a second distinct visible match yields
`ambiguous` under the [shared selector rules](../federation/spec.md#selectors).
An unavailable later page or a traversal limit MUST NOT become either a
unique result or `not_found`.

Within one page sequence, the resolver MUST identify members by exact XID
in the selected Registry context. Compare repeated members' decoded metadata
under the selected view, not their JSON spelling or label values alone.
The resolver MUST report `inconsistent_snapshot` for conflicting member
records or changed declared totals. It MAY coalesce identical repeats but
MUST count each member only once, both for selection and for completeness.
When the sequence ends, any declared sequence total MUST agree with the
number of distinct members returned, not just those that match the local
selector. The OPTIONAL Pagination [`count`](../../pagination/spec.md#count)
parameter on a `Link` declares the total for that sequence, including any
server-side filter applied to it. It is an unsigned 64-bit integer.
An omitted `count` makes no assertion; `count=0` asserts an empty result
set. The total is not a Core collection count or the number of matches
found by a local selector. The resolver MUST report a total mismatch as
`inconsistent_snapshot`, even if no `next` link remains.
The resolver reports other failures under
[Live Capture and Errors](#live-capture-and-errors).

If filtering is unavailable, the resolver MUST enumerate the relevant
unfiltered collection and apply the common selector locally. This applies
to no-code endpoints as well as API servers. It SHOULD use metadata already
present in collection responses and avoid unrelated document downloads.
Neither filtering nor inlining is a prerequisite for HTTP federation.

An endpoint that advertises `pagination: false` normally supplies its
complete collection in one response. If a next link is nevertheless
returned, the resolver handles it under the pagination and locator-policy
rules or reports `inconsistent_snapshot` for the conflict. Reporting a
conflict does not establish completeness. A collection `count` alone is not
a replacement for the members or next links.

## HTTP Validators and Partial Content

An ETag validates one representation. It is opaque and supplies neither an
XID, a Core epoch, a global content digest, nor a Registry-wide revision pin.
Metadata and document URLs, query variants, and content codings can have
different validators.
The resolver MUST use the selected representation's validator with that
representation, respecting `Vary`, cache directives and authorization scope.

Conditional `GET` with `If-None-Match` uses HTTP's weak comparison to
revalidate a cached response. A `304 Not Modified` response supplies no
replacement body. If an applicable stored response is available, the resolver
MUST use it and update it according to RFC 9111 section 4.3.4. Otherwise, the
resolver MUST make an unconditional read or report an explicit failure.
`If-Modified-Since` and `Last-Modified` follow HTTP semantics and precedence,
independently of Core timestamp semantics.

`If-Match` uses strong comparison. A resolver MUST NOT use a weak ETag where
a strong validator is needed.

A resolver assembling partial bytes MUST apply
RFC 9110 sections 13.1.5 and 14, validate `Content-Range` and representation
identity, and account for every byte.

A weak ETag is not valid for
`If-Range`. An HTTP-date is usable there only under HTTP's strong-validator
conditions. If an `If-Range` request returns a complete `200` response,
the resolver MUST replace, not append to, its partial bytes.

A `206` response is not a complete document merely because the transfer
ended successfully. Missing ranges, truncation, changed validators, or
unverified joins MUST NOT produce a complete snapshot. A failed precondition
on a conditional read used to hold a capture stable, such as `412`, yields
`inconsistent_snapshot`. Other retrieval failures keep their specific
outcomes.

If a gateway transforms a representation, it MUST NOT forward the upstream
strong ETag unchanged as the validator for different bytes. The gateway
either preserves HTTP validator semantics for its own representation or
omits that validator. Federation does not require preservation of the
upstream ETag.

## Redirects and Authorization Boundaries

Redirect processing follows RFC 9110 section 15.4 and Core HTTP. A Core
external-document response to an unsuffixed document request uses
`303 See Other`, an empty body and the accompanying Core `xRegistry-`
metadata. Its `Location` has the same value as `<RESOURCE>url`. The
destination is domain content, not another Registry root. Other redirects
can relocate an endpoint or representation. The resolver MUST distinguish
these cases.
A generic redirect does not establish that its destination supplies the
selected Version's document. Before accepting bytes from such a redirect,
the resolver MUST establish that they belong to the selected Version, for
example through a trusted mapping or by checking a digest already bound to
that Version. If the evidence is insufficient, the resolver MUST report
`unsupported_operation`. Preserve specific failures such as policy denial,
failed retrieval, malformed Core metadata, or a verified digest mismatch
under [Live Capture and Errors](#live-capture-and-errors).

A document redirect does not select another Registry root. For a Registry
relocation, the resolver applies the
[Registry root checks](#registry-root-and-version-discovery).

Every redirect, advertised endpoint, next link, and external document URL
MUST pass caller policy. That policy includes scheme, destination, network
access, and redirect limits.

The resolver MUST reject embedded credentials and MUST NOT automatically
forward Authorization, cookies, client credentials, or origin-specific
conditional headers across a trust boundary.

Destination credentials require independent authorization. HTTPS downgrade and
access to restricted network locations require explicit policy, not an implicit
fallback.

`401` and `403` MUST NOT cause silent retries against another advertisement,
a public mirror, or a weaker authentication mode. Redirect loops and
bounded traversal exhaustion produce `limit_exceeded`. Trust rejection
produces `policy_denied`.

Redirect caching follows HTTP cache rules. Applicable cache controls
determine whether a temporary redirect can be reused.
Cached redirects do not waive target-policy checks. Shared caching of
authenticated responses remains subject to RFC 9111 section 3.5.

## Live Capture and Errors

A source implementing the OPTIONAL
[publication extension](../publication/spec.md#open-context-and-discovery)
exposes a snapshot-specific Core root and an HTTP `Link` to its open-context
record. Its absolute relation URI is
`https://xregistry.io/workingdrafts/publication/context`. A pin-aware resolver
MUST validate that record and its manifest, and keep subsequent URLs/pages
in the same selected view. The extension does not add HTTP advertisement
parameters or change the ordinary root/version discovery rules.

For example, a selected root can return:

```http
Link: <https://publisher.example.test/contexts/s12.json>; rel="https://xregistry.io/workingdrafts/publication/context"
```

That target returns the publication schema's `xregistry-open/1` record.
Following it remains subject to redirect, destination and credential policy.
The record identifies the exact manifest/Registry bytes. It is not an ETag
for every API serialization.

A context link identifies the snapshot but does not prove that API responses
match it. A conforming producer MUST serve the checked graph, and a consumer
claiming verified equivalence MUST check that correspondence.

Without this extension or another explicit snapshot guarantee, the resolver
reports live access. It MUST NOT interpret an absent link as a frozen
Registry.

A live endpoint can change between requests. Its root epoch or ETag need
not cover descendants, and equal modification times do not establish that
a subtree is unchanged. Successful revalidation of individual representations
also does not establish a transaction spanning multiple URLs.

A capture MUST record the following separately from Core IDs:

- Its selected root.
- The actual Core version.
- Selected Version IDs.
- Retrieval scope.
- Available validators.
- The immutable pin, or its absence for live access.

The capture MUST distinguish between live observations, which carry no
snapshot guarantee, and producer-guaranteed snapshots.

A resolver requiring a stronger guarantee MUST fail explicitly when the
endpoint cannot provide it. If the necessary capture operation is unsupported,
the outcome is `unsupported_operation`. If a specific failure prevents
completion, the resolver MUST report that failure and record that the
capture is incomplete.
The resolver MUST report `inconsistent_snapshot` for conflicting
observations of the selected state, or for incomplete capture when no more
specific failure is known.

For a multi-request capture, the resolver SHOULD recheck the default
selection and the representations on which the capture depends. This
recheck alone does not establish a Registry-wide consistency guarantee.

If a default or representation changes or membership conflicts, the
resolver MUST report `inconsistent_snapshot`. An interrupted page or byte
sequence MUST NOT be presented as complete or consistent. For example, if
the next page is denied, report `policy_denied`; if retrieving it times
out, report `unavailable`.
The resolver MAY start a new, separately identified operation; that fresh
capture does not continue the previous operation with mixed old and new state.

Common errors are resolver outcomes, not additional Core HTTP errors:

| Observed condition | Resolver outcome |
| --- | --- |
| No supported HTTP advertisement matches the caller's choice | `unsupported_binding` |
| Incompatible returned `specversion` or Core `unsupported_specversion` | `unsupported_version` |
| Unsupported selected parameter, unsupported API with no equivalent read, document of a metadata-only type, or insufficient evidence for a well-formed root relocation or generic document redirect | `unsupported_operation` |
| Otherwise valid document result without evidence of the exact supplying Version | `unsupported_operation` |
| Missing requested entity or complete selector with no match | `not_found` |
| More than one matching entity | `ambiguous` |
| Authentication, authorization or destination policy prevents the read | `policy_denied` |
| A promised digest or representation-integrity check fails | `integrity_error` |
| Malformed metadata, wrong XID/model type or invalid advertisement | `invalid_package` |
| Conflicting selected state, or incomplete capture with no more specific failure | `inconsistent_snapshot` |
| Page, byte or redirect budget exhausted | `limit_exceeded` |
| Transport failure, rate limit, transient server failure or unclassified `404` | `unavailable` |

The resolver MUST retain the original HTTP status and any safe Core error
detail without exposing credentials or protected data. `api_not_found`
indicates an unsupported API, not an absent entity. For a lookup, report
`not_found` only when the response or other evidence establishes that the
requested target is absent in the selected Registry context. If the
resolver cannot classify a `404` from the available evidence, it MUST
report `unavailable`, not `not_found` or an empty collection.

Failure to retrieve a previously identified member during capture leaves
the capture incomplete. It does not by itself prove a deletion. When
selecting a Group or Resource origin, advance to another eligible source
only on confirmed absence at the Group or owning Resource path. A root,
page, Version or document retrieval failure does not establish that
absence. The resolver MUST NOT try another advertisement after a selected
advertisement fails.

## Downstream Deployment

The OPTIONAL `https-deploy/1` profile maps [Federation downstream
deployment](../federation/spec.md#downstream-deployment) to HTTPS. The
[shared operation data](../federation/spec.md#deployment-operation-data)
and [conformance rules](../federation/spec.md#conformance) apply.

The profile uses a configured HTTPS base URL outside Core entity CRUD.
The base URL has no user information, query, or fragment. The sender
MUST authenticate the service, use credentials scoped to the configured
destination, and reject redirects. The receiver MUST authenticate each
request. The sender MUST NOT configure automatic transport or intermediary
retries for `commit`.

The receiver MUST implement the following paths under the complete
configured base path. `{stage}` is one path segment, and `{offset}` is a
byte count. The sender MUST NOT interpret either field as another path.

| Operation | Method and path | Request body |
| --- | --- | --- |
| `limits` | `GET /limits` | None. |
| `inspectTarget` | `POST /inspect-target` | Argument object. |
| `begin` | `POST /stages` | Argument object. |
| `inspectStage` | `POST /inspect-stage` | Argument object. |
| `append` | `POST /stages/{stage}/chunks?offset={offset}` | Raw bytes. |
| `commit` | `POST /stages/{stage}/commit` | Argument object without `stage`. |
| `abort` | `POST /stages/{stage}/abort` | Argument object without `stage`. |

An `append` request's query MUST contain only a single `offset` parameter.
Split the query into parameters before percent-decoding each name and
value once. The decoded name is case-sensitive. The decoded offset MUST
be `0` or match `[1-9][0-9]*` in its entirety, with a value at most
18446744073709551615. For example, `offset=%30` denotes zero. The receiver
rejects a missing or repeated offset, an unrecognized parameter name,
malformed percent encoding, or an invalid offset value such as `00` or
`+0` with `400 Bad Request` and `invalid_request`, without appending any
bytes. If the decoded offset is valid but differs from the stage's
`nextOffset`, the receiver reports `409 Conflict` with `offset_mismatch`.

Control request bodies and operation replies use `application/json`.
An `append` request MUST use `application/octet-stream` and MUST NOT
apply a non-identity content coding. The receiver MUST enforce body
bounds as it reads. A declared length alone does not establish that the
sender supplied that many bytes.

A successful `commit` with `outcome: "created"` MUST return `200` or `201`.
All other successful replies MUST return `200`. In both cases the body
MUST be the corresponding success object. The sender MUST accept either
status for `created` when the response otherwise conforms.
An operation error reply contains a JSON object with one `error` member
carrying the [shared error data](../federation/spec.md#deployment-errors).
The following table maps the error code to an HTTPS status. Operation
responses MUST include `Cache-Control: no-store`. A Core `PUT` or a
successful response outside this contract is not a deployment result.

| Code | HTTPS status |
| --- | --- |
| `invalid_request` | `400 Bad Request` |
| `policy_denied` | `401 Unauthorized` for missing or invalid authentication; otherwise `403 Forbidden` |
| `not_found` | `404 Not Found` |
| `stage_unavailable` | `404 Not Found` |
| `stale_precondition`, `conflict`, `offset_mismatch` | `409 Conflict` |
| `unsupported_operation` | `422 Unprocessable Content` |
| `integrity_error`, `validation_error` | `422 Unprocessable Content` |
| `limit_exceeded` | `413 Content Too Large` for a known applicable size violation, even when quota is also exceeded; `429 Too Many Requests` for quota-only rejection |

After deciding to reject a request, the receiver need not check remaining
limits. This rule does not change transport-level rejection before an
operation result can be sent.

For example, the following exchange appends the first two bytes of a
3-byte staged document. The request body is `ab`, without a newline.

```text
POST /deployment/v1/plant/stages/upload-2/chunks?offset=0 HTTP/1.1
Host: receiver.example.test
Content-Type: application/octet-stream
Content-Length: 2

ab

HTTP/1.1 200 OK
Content-Type: application/json
Cache-Control: no-store

{"nextOffset":"2"}
```

The example omits authentication. A repeat with offset `0` for the same
authorized, live stage returns `409 Conflict` with
`{"error":{"code":"offset_mismatch","nextOffset":"2"}}` and does not
append another `ab`.

## Conformance and Offline Examples

A conforming resolver implements the applicable native mappings and Core
views, checks versions, applies literal selectors and follows every necessary
page. It falls back to local selection when filtering is unavailable and
applies the HTTP validator and security rules. Live reads alone do not
establish an immutable snapshot. Servers remain subject to Core HTTP
conformance, and this document does not require query support from a no-code
server.

### Concrete Read Sequences

After discovery of the catalog's Core version and model (omitted here), the
resolver reads enabled capabilities containing `flags: null`, then the
complete unfiltered catalog collection. `specversions` advertises
supported versions; it is not the root's returned `specversion`.

```http
GET /catalog/capabilities HTTP/1.1
Host: catalog.example.com

HTTP/1.1 200 OK
Content-Type: application/json

{"flags":null,"mutable":[],"pagination":false,"specversions":["1.0-rc4"]}
```

```http
GET /catalog/categories/dev/registries HTTP/1.1
Host: catalog.example.com
```

The complete collection response contains entries `bridge` and `website`.
The literal selector `stage=PRODUCTION` selects `bridge`, whose label
value is `production`. The `website` entry has no matching label and
supplies a `weburl`. The resolver sends neither `filter` nor `inline`
and reads no domain document.

The capabilities read and collection read yield one complete collection page.
If a later page contains another match, the initial match is not unique.

The following conditional request revalidates the cached document bytes:

```http
GET /services/xreg/documents/main/assets/item/versions/v1 HTTP/1.1
Host: first.example.com
If-None-Match: "document-v1"

HTTP/1.1 304 Not Modified
ETag: "document-v1"
Cache-Control: private, max-age=0
```

The resolver reuses the bytes from the earlier `200` response,
`{"type":"string"}`. A `200` response with `Content-Length: 0` would
instead represent an empty document. Neither response establishes a
Registry-wide snapshot.

## References

- [xRegistry Core, `v1.0-rc4`][core].
- [xRegistry HTTP, `v1.0-rc4`][core-http].
- [xRegistry Pagination](../../pagination/spec.md).
- [xRegistry Federation](../federation/spec.md).
- [RFC 9110, HTTP Semantics][http], particularly sections 8.8, 13.1, 14 and
  15.4.
- [RFC 9111, HTTP Caching][cache], particularly sections 3, 3.5, 4 and 4.3.4.

[rfc2119]: https://www.rfc-editor.org/rfc/rfc2119
[http]: https://www.rfc-editor.org/rfc/rfc9110
[cache]: https://www.rfc-editor.org/rfc/rfc9111
[core]: https://github.com/xregistry/spec/blob/v1.0-rc4/core/spec.md
[core-http]: https://github.com/xregistry/spec/blob/v1.0-rc4/core/http.md
[core-default]: https://github.com/xregistry/spec/blob/v1.0-rc4/core/spec.md#default-version-of-a-resource
[core-xref]: https://github.com/xregistry/spec/blob/v1.0-rc4/core/spec.md#cross-referencing-resources
[core-doc]: https://github.com/xregistry/spec/blob/v1.0-rc4/core/spec.md#doc-flag
[http-views]: https://github.com/xregistry/spec/blob/v1.0-rc4/core/http.md#resource-metadata-vs-resource-document
[root-link]: https://github.com/xregistry/spec/blob/v1.0-rc4/core/http.md#xregistry-root-http-header
[core-specversion]: https://github.com/xregistry/spec/blob/v1.0-rc4/core/spec.md#specversion-flag
[core-capabilities]: https://github.com/xregistry/spec/blob/v1.0-rc4/core/spec.md#registry-capabilities
[core-offered]: https://github.com/xregistry/spec/blob/v1.0-rc4/core/spec.md#offered-capabilities
[core-defaultversionid]: https://github.com/xregistry/spec/blob/v1.0-rc4/core/spec.md#defaultversionid-attribute
[core-filter]: https://github.com/xregistry/spec/blob/v1.0-rc4/core/spec.md#filter-flag
[core-dot]: https://github.com/xregistry/spec/blob/v1.0-rc4/core/spec.md#dot-notation-in-filters
