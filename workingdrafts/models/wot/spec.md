# WoT Registry Service - Version 1.0-rc4

<!-- words: WoT JSON-LD Servient affordances affordance discoverability tm -->
<!-- words: td thingdescription thingdescriptionid thingdescriptionurl -->
<!-- words: thingdescriptions thingdescriptionsurl thingdescriptionscount -->
<!-- words: thingdescriptionbase thingmodel thingmodels thingmodelid -->
<!-- words: thingmodelurl thingmodelsurl thingmodelscount thingmodelbase -->
<!-- words: thingdescriptiongroup thingdescriptiongroups -->
<!-- words: thingdescriptiongroupid thingdescriptiongroupsurl -->
<!-- words: thingdescriptiongroupscount thingmodelgroup thingmodelgroups -->
<!-- words: thingmodelgroupid thingmodelgroupsurl thingmodelgroupscount -->
<!-- words: invokeaction readproperty writeproperty subscribeevent -->
<!-- words: securitydefinitions versionmode urn href workbench fabrikam -->
<!-- words: lamp lighting jwt tenantid deviceid formatvalidated -->
<!-- words: compatibilityvalidated formatvalidatedreason -->
<!-- words: compatibilityvalidatedreason coap describedby integrators -->
<!-- words: lifecycles modbus opc tds tms ua matchversions wotid wotids -->
<!-- words: derivedfrom canonicalurl standardsbody submodel spdx openusd -->
<!-- words: toolchain byom contoso maturity publisher nosniff validateformat -->
<!-- words: shortself documenturl REQUIREDEXTENSIONS -->
<!-- words: allowprerelease contentdigest minversion prereleases unversioned versionorigin -->
<!-- words: namespace sourcename uav viewversion iri jsonld -->
<!-- words: percent dereferenceable affordanceselector -->
<!-- words: compatibilityline wotversionprofile wotversion vn -->
<!-- words: curated observedat observerid sourcekey -->
<!-- words: modelname -->
<!-- words: originversion -->
<!-- words: datatypedefinitions opcfoundation originregistry sourcedigest -->
<!-- words: strictvalidation subthing validatecompatibility wotproj -->

## Abstract

This specification extends the xRegistry document format and API
[specification][xRegistry Core] with a WoT (Web of Things) Registry for
storing, managing, and discovering W3C
[WoT Thing Description (WoT-TD)][WoT-TD-1.1] and
[WoT Thing Model (WoT-TM)][WoT-TM-1.1] documents.

This draft uses xRegistry Core and its HTTP binding at revision `4966096`,
which defines `documenturl` for HTTP document retrieval.

## Table of Contents

- [WoT Registry Service - Version 1.0-rc4](#wot-registry-service---version-10-rc4)
  - [Abstract](#abstract)
  - [Table of Contents](#table-of-contents)
  - [1. Overview](#1-overview)
    - [1.1. Thing Descriptions and Thing Models](#11-thing-descriptions-and-thing-models)
    - [1.2. Relationship to Other xRegistry Specs](#12-relationship-to-other-xregistry-specs)
    - [1.3. Versioning](#13-versioning)
    - [1.4. Document Store](#14-document-store)
  - [2. Notations and Terminology](#2-notations-and-terminology)
    - [2.1. Notational Conventions](#21-notational-conventions)
    - [2.2. Terminology](#22-terminology)
      - [2.2.1. Thing Description](#221-thing-description)
      - [2.2.2. Thing Model](#222-thing-model)
      - [2.2.3. WoT Identifier](#223-wot-identifier)
    - [2.3. Thing Description Group](#23-thing-description-group)
    - [2.4. Thing Model Group](#24-thing-model-group)
  - [3. WoT Registry Model](#3-wot-registry-model)
  - [4. WoT Registry](#4-wot-registry)
    - [4.1. Thing Description Groups](#41-thing-description-groups)
    - [4.2. Thing Description Resources](#42-thing-description-resources)
    - [4.3. Thing Model Groups](#43-thing-model-groups)
    - [4.4. Thing Model Resources](#44-thing-model-resources)
    - [4.5. Formats](#45-formats)
      - [4.5.1. WoT Thing Description](#451-wot-thing-description)
      - [4.5.2. WoT Thing Model](#452-wot-thing-model)
    - [4.6. Provenance and Selection Metadata](#46-provenance-and-selection-metadata)
    - [4.7. Discovery Provenance](#47-discovery-provenance)
  - [5. Identity and Resolution](#5-identity-and-resolution)
    - [5.1. WoT Identifiers and Registry Ids](#51-wot-identifiers-and-registry-ids)
      - [5.1.1. Breaking Changes and Successor Identifiers](#511-breaking-changes-and-successor-identifiers)
    - [5.2. Preserving Customer Documents](#52-preserving-customer-documents)
    - [5.3. Lookup](#53-lookup)
      - [5.3.1. CloudEvents WoT Source Resolution](#531-cloudevents-wot-source-resolution)
      - [5.3.2. Retention of Descriptor-Linked Versions](#532-retention-of-descriptor-linked-versions)
    - [5.4. Versioned Reference Resolution](#54-versioned-reference-resolution)
      - [5.4.1. Floors and Pins](#541-floors-and-pins)
      - [5.4.2. Resolver Algorithm](#542-resolver-algorithm)
      - [5.4.3. Errors](#543-errors)
      - [5.4.4. Publication closure](#544-publication-closure)
      - [5.4.5. Payload Schema Capture](#545-payload-schema-capture)
    - [5.5. Incremental Profile](#55-incremental-profile)
      - [5.5.1. Publication](#551-publication)
      - [5.5.2. Compatibility Line](#552-compatibility-line)
  - [6. Relationships and Cross-References](#6-relationships-and-cross-references)
    - [6.1. Thing Description to Thing Model](#61-thing-description-to-thing-model)
    - [6.2. Thing Description to Thing Description](#62-thing-description-to-thing-description)
    - [6.3. Thing Description to Endpoint Registry](#63-thing-description-to-endpoint-registry)
    - [6.4. Thing Description to Schema Registry](#64-thing-description-to-schema-registry)
    - [6.5. Affordance Grouping](#65-affordance-grouping)
  - [7. Security](#7-security)

## 1. Overview

A WoT Registry stores and manages two W3C Web of Things document classes.
Thing Descriptions (TDs) describe concrete, network-facing Things. Thing Models
(TMs) define reusable, abstract templates for classes of Things.

Device fleets, gateways, integrators, and consuming applications use the
Registry to share Thing metadata and discover Things and their templates as
described by W3C [WoT Discovery][WoT-Discovery]. TDs and TMs can also be
cross-referenced from xRegistry [Endpoint][xRegistry Endpoint],
[Message][xRegistry Message], and [Schema][xRegistry Schema] entries.

### 1.1. Thing Descriptions and Thing Models

A Thing Description (TD) is a [JSON-LD 1.1][JSON-LD] document conforming to
[WoT-TD 1.1][WoT-TD-1.1]. It identifies a deployed Thing, declares its
properties, actions, and events, and provides `forms` that bind those
interaction affordances to network endpoints over protocols such as HTTP,
MQTT, CoAP, OPC-UA, or Modbus.

A JSON-LD document is JSON whose context defines the meaning of its terms.
WoT document semantics come from the WoT specifications. A resolver uses
the applicable JSON-LD context where this draft calls for expanded terms.

A Thing Model (TM) is a JSON-LD 1.1 document conforming to
[WoT-TM 1.1][WoT-TM-1.1]. It describes an abstract class of Things and
typically omits the network target (`href`) from its forms. A TD MAY be
derived from more than one TM and can identify the models with `type`
links, as described in
[Section 6.1](#61-thing-description-to-thing-model). A concrete TD MAY
extend or compose one or more TMs through WoT mechanisms such as
`tm:extends` for inheritance or `tm:ref` for a definition reference.
JSON-LD `@type` declares a type; it does not instruct a processor to merge
documents and is not the `type` link relation.

Although both document classes use JSON-LD and share part of its vocabulary,
a WoT Registry MUST treat them as distinct Resource types. Their intended use,
validation rules and lifecycles differ.

### 1.2. Relationship to Other xRegistry Specs

A WoT Registry is complementary to the xRegistry [Endpoint][xRegistry Endpoint],
[Message][xRegistry Message], and [Schema][xRegistry Schema] registries:

- A Thing Description's `forms` array describes protocol bindings that MAY
  also be represented as `endpoint` Resources. See
  [Section 6.3](#63-thing-description-to-endpoint-registry).
- A Thing Description's property/action/event data schemas (declared inline
  via WoT data-schema vocabulary) MAY reference external schemas managed by
  the xRegistry Schema Registry. See
  [Section 6.4](#64-thing-description-to-schema-registry).
- A Thing Description MAY reference one or more Thing Models from which it
  is derived. See [Section 6.1](#61-thing-description-to-thing-model).

The [xRegistry Publication working draft](../../publication/spec.md) defines
immutable snapshots and domain-closure requirements. WoT closure records
exact Versions for entry documents and reachable in-scope dependencies.
[Section 5.4.4](#544-publication-closure) defines prerequisites for WoT
publication closure and records the unresolved mapping decisions needed to
reconstruct a pinned WoT view. It does not define a complete WoT closure
profile.

For ordinary storage, this specification does not require the Registry to
resolve or validate the cross-references listed above. An implementation
MAY check that a referent exists, but it still stores and serves the document
when a referent is absent. The requirements for a publication claiming
closure are separate. A Consumer composing a TD from Thing Models or
binding an affordance to an endpoint depends on those references independently
of the Registry's checks.

### 1.3. Versioning

A Registry exposes either the [Semantic Versioning][SemVer] (SemVer)
[model](model.json) or the [incremental model](model-incremental.json).
The SemVer profile uses semantic precedence. The incremental profile uses
increasing integer IDs within one Resource sequence. The read-only Registry
attribute `wotversionprofile` identifies the model as `semver` or
`incremental`. If the Consumer already knows that a trusted source uses
the legacy SemVer model, omission denotes `semver`. Omission MUST NOT
identify an arbitrary Core provider as SemVer. An unrecognized profile fails
version-aware selection with `unknown-profile`. Neither a Version ID
nor an authored document field identifies the profile.

The SemVer-specific assignment, compatibility and successor rules below
apply only to the SemVer profile. The incremental profile uses
[Section 5.5](#55-incremental-profile) instead and retains the shared
document, identity and retrieval rules.

Each Version of a `thingdescription` or `thingmodel` Resource holds a complete
WoT document, stored according to the byte-preservation rules in
[Section 5.2](#52-preserving-customer-documents). The Resource ID and the
`wotid` in Version metadata remain stable across compatible revisions.
The models declare `wotid` with Core's
[`matchversions`][xRegistry matchversions], which compares strings
case-insensitively. In both WoT profiles, the Registry MUST also compare
the decoded `wotid` strings exactly across Versions of the same
Resource and reject a Version whose value differs, including a
case-only difference. In the SemVer profile, a Thing Model's major
version MUST be part of its `wotid`.
[Section 5.1.1](#511-breaking-changes-and-successor-identifiers) defines how a
Producer publishes a breaking Thing Model change.

In the SemVer profile, Thing Model and Thing Description Resources MUST use Core
[`versionmode`][Core versionmode] `semver` and
[`singleversionroot`][Core singleversionroot] `true`. Core orders each
Resource's [`ancestorid`][Core ancestorid] lineage by SemVer precedence and
forbids multiple roots with these aspects. The assignment rules for the
corresponding authored fields are:

| Resource | Authored field | SemVer without build metadata that fits a Core ID | Missing or non-SemVer |
| --- | --- | --- | --- |
| TM | `version.model` | `versionid` MUST equal the authored value verbatim. | The registry MUST assign `0.0.0-N`. |
| TD | `version.instance` | `versionid` MUST equal the authored value verbatim. | The registry MUST assign `0.0.0-N`. |

For either Resource type, the registry MUST inspect the authored field
without modifying the stored document. The original authored field MUST NOT
be rewritten, including when absent or non-SemVer.

SemVer build metadata (`+build`) MUST be rejected as `invalid-version`
because `+` is not allowed by Core's [ID constraints][Core id constraints].
An authored SemVer value that exceeds Core's 128-character limit MUST also
be rejected as `invalid-version`. These values do not take the generated-ID
branch in the table.

`N` is the lowest positive integer whose complete id is not already used
in the Resource. The registry MUST assign an omitted `versionid`. A supplied
`versionid` MUST equal the authored or generated assignment, or the registry
MUST reject it as `version-mismatch`. A supplied id that violates Core's id
grammar MUST be rejected as `invalid-version` before this comparison. Core
requires an immutable, unique [`versionid`][Core versionid]. This extension
defines the assignment in place of its default
[Version ID algorithm][Core Version IDs].

The Registry MUST perform assignment and creation atomically with respect to
concurrent writes, so it cannot assign the same generated id to two writes.

Each Thing Model Version and each Thing Description Version MUST have a
server-set, read-only `versionorigin`. Its value MUST be `authored` when the
Version's id comes from a SemVer authored field, and `generated` otherwise.

Client-supplied `versionorigin` MUST be ignored under Core's
[read-only attribute rules][Core read-only rules]. The model initializes
the attribute to `authored`. When the registry assigns a generated id, it
MUST replace that initial value with `generated`. The model default does
not replace the assignment rules above.

Generated ids are prereleases. They MUST NOT be used as minimum-version floors,
even when the target Version is absent.

A TD's `version.model` describes a model dependency, not the TD's instance
version. [Section 5.4](#54-versioned-reference-resolution) defines when it
sets an implicit floor and how floors apply to TD and TM references.

These pseudo-JSON fragments show the authored version and the Version
attributes the registry assigns. Ellipses mark omitted members. The TM
reference's `tm:minVersion` constrains the dependency, not the TM's own
`versionid`.

```yaml
{
  "id": "urn:example:pump:v1",
  "version": { "model": "1.4.0" },
  "properties": {
    "pressure": {
      "tm:ref": "./base.tm.json#/properties/pressure",
      "tm:minVersion": "1.2.0"
    }
  },
  ...
}
```

```yaml
{
  "versionid": "1.4.0",
  "versionorigin": "authored",
  ...
}
```

A TD's `version.instance` determines its own Version ID independently of
the floor on a TD it extends. In this example the Version gets
`versionid: "2.0.0"` and `versionorigin: "authored"`:

```yaml
{
  "@context": [...],
  "id": "urn:example:pump:42",
  "version": { "instance": "2.0.0" },
  "links": [
    {
      "rel": "td:extends",
      "href": "urn:example:pump:base",
      "td:minVersion": "1.4.0"
    }
  ],
  ...
}
```

For Thing Models, the Resource-level [`compatibility`][Core compatibility]
attribute in `meta` MUST default to `backward`. A backward-compatible TM
revision MUST NOT remove or narrow an affordance, a data schema, or an `@type`,
and MUST NOT introduce a new mandatory member. Narrowing includes reducing
the accepted values or operations of an existing member. These constraints
apply to every earlier Version in the Resource's Core
[`ancestorid`][Core ancestorid] lineage.

A Registry MAY validate this domain-specific compatibility rule through Core's
[`validatecompatibility`][Core validatecompatibility]
capability. Core's [`strictvalidation`][Core strictvalidation] rules still
apply. The requirement to use a successor Resource for a breaking Thing
Model change applies even if the Registry does not check compatibility.

When [`defaultversionsticky`][Core defaultversionsticky] is false, Core's SemVer
[`versionmode`][Core versionmode] orders the default. A late `1.0.1` after
`1.1.0` MUST NOT replace `1.1.0` as the default. A sticky default MUST be
honoured.

Reference resolution additionally applies floors and prerelease eligibility in
[Section 5.4](#54-versioned-reference-resolution). An ordinary unversioned
Resource retrieval still serves Core's default.

For migration, an operator SHOULD inventory every Version and root of a
legacy Resource before enabling this model. Compatible TM roots SHOULD be
imported into one SemVer-ordered lineage with ids assigned by the rules above.
Incompatible roots MUST be placed in distinct Resources with distinct
major-version `wotid`s.

The operator SHOULD inventory legacy TD Resources with manually assigned
`versionid`s and re-import them with ids assigned from `version.instance` or
generated by these rules.

Where changing an old immutable id or authored document would be necessary,
the operator SHOULD preserve the legacy Resource outside the conforming
collection and import a copy under a new registry Resource id.

The operator MUST preserve authored bytes, record old-to-new registry paths
for callers holding pins, and establish a valid default before enabling
`singleversionroot`. The path mapping records the migration; it does not
redirect an exact pin or guarantee that the old path remains available.
An operator MUST NOT claim that an unresolved multiple-root Resource
conforms to this model.

`tm:minVersion` and `td:minVersion` are proposed extensions to the W3C WoT
Thing Description. They are not part of the published WoT 1.1 Recommendation.
Sections 5.4 and 6.2 define their resolver and TD-composition behavior.

### 1.4. Document Store

The WoT Registry is a document store. The `thingdescriptions` and `thingmodels`
Resources use the xRegistry Core default of
[`hasdocument`][xRegistry hasdocument] `true`; [model.json](model.json)
therefore does not declare it.

Clients can read the Resource metadata or retrieve its domain document.
The applicable protocol binding defines how clients request each
representation. The [xRegistry HTTP binding][Core HTTP views] uses these
URL forms:

| URL form | Target | Representation |
| --- | --- | --- |
| [`self`][xRegistry self] | Metadata | xRegistry attributes. |
| [`documenturl`][xRegistry documenturl] | Document | Stored document bytes. |
| [`shortself`][xRegistry shortself], when enabled | Document | Alternative document URL. |

The Core [`doc` flag][Core document view] selects an entity metadata
representation, separate from retrieval of the domain document.

The Registry serves the stored JSON-LD bytes under their media type:
[`application/td+json`][WoT-TD media] for TDs and
[`application/tm+json`][WoT-TM media] for TMs, or an explicitly registered
deployment media type under [Section 4.2](#42-thing-description-resources)
or [Section 4.4](#44-thing-model-resources).

An xRegistry-unaware WoT consumer MAY use a Version's `documenturl` or
`shortself` URL as a regular WoT TD or TM URL. In the HTTP binding, `self`
ends in `$details` and returns xRegistry metadata rather than the document.
The metadata and document URLs are not interchangeable.

Addressing a `thingdescription` or `thingmodel` Resource without naming a
Version serves that Resource's [Core default Version][Core defaults].
[Section 5.3](#53-lookup) describes both forms of retrieval.

## 2. Notations and Terminology

### 2.1. Notational Conventions

The key words "MUST", "MUST NOT", "REQUIRED", "SHALL", "SHALL NOT", "SHOULD",
"SHOULD NOT", "RECOMMENDED", "MAY", and "OPTIONAL" in this document are to be
interpreted as described in [RFC 2119](https://tools.ietf.org/html/rfc2119).

Clients can omit OPTIONAL attributes.
[Core's attribute and extension rules][Core attributes] govern when the
server stores supplied attributes or rejects the write.

In the pseudo JSON format snippets `?` means the preceding attribute is
OPTIONAL, `*` means the preceding attribute MAY appear zero or more times,
and `+` means the preceding attribute MUST appear at least once. An
unquoted `#` starts a comment in these pseudo-JSON snippets.
Whitespace characters in the JSON snippets are used for readability and are
not normative.

### 2.2. Terminology

#### 2.2.1. Thing Description

The Thing Description is the WoT-TD 1.1 JSON-LD document. A
`thingdescription` Resource groups one or more Versions for the same Thing
instance, each holding one such document. Addressing the Resource without
naming a Version serves its [default Version][xRegistry version-ids].

The TD's `version.instance` carries its revision, including breaking major
revisions. A major revision keeps the same `wotid` and Resource, and the same
`id` if the document supplies one.
If a Resource declares the [`compatibility`][xRegistry compatibility] attribute,
all its Versions MUST adhere to that policy. A TD that identifies a different
Thing MUST use a distinct `wotid` and a corresponding Resource. See
[Section 1.3](#13-versioning).

#### 2.2.2. Thing Model

The Thing Model is the WoT-TM 1.1 JSON-LD document. A `thingmodel`
Resource groups its Versions, each holding one such document. As with
Things, the Resource's `compatibility` attribute governs versioning.

A Thing Model describes a class of Things and typically lacks concrete `href`
values in its forms. A Thing Description instead describes a specific deployed
Thing instance.

#### 2.2.3. WoT Identifier

A WoT document can carry its identifier as a URI in the `id` member, as
defined by [WoT-TD 1.1][WoT-TD-1.1], for example `urn:fabrikam:lamp:42`.
Other WoT documents and tools use it to identify what the document
describes, independently of its storage location.

A WoT identifier is held in the `wotid` attribute. It is distinct from the
xRegistry `thingdescriptionid`/`thingmodelid`, which identifies the Resource
within a Registry. The two MAY hold the same string when the authored identifier
satisfies xRegistry's id grammar. For example, a URL such as
`https://fabrikam.example/things/lamp-42` is not a legal xRegistry id. The
model therefore keeps them as separate attributes rather than reusing the
Resource id.
[Section 5.1](#51-wot-identifiers-and-registry-ids) defines how the two
relate.

### 2.3. Thing Description Group

A Thing Description Group contains Thing Descriptions related in an
application-defined way, for example all TDs for a tenant, fleet, or physical
site. This specification places no restriction on which Thing Descriptions a
Group contains.

### 2.4. Thing Model Group

A Thing Model Group contains Thing Models related in an application-defined
way, for example all TMs published by one vendor or for one product family.
This specification places no restriction on which Thing Models a Group
contains.

## 3. WoT Registry Model

The authoritative xRegistry extension models for the WoT Registry are
[model.json](model.json) for SemVer and
[model-incremental.json](model-incremental.json) for incremental.
Their `modelversion` is `0.1` while this specification is a working draft.
It identifies the WoT model version independently of the xRegistry Core
specification version in a Registry's `specversion`.

This notation shows the SemVer serialization. An incremental Registry
uses the same collections and additionally exposes the OPTIONAL Version
attribute `compatibilityline` (Section 5.5.2).

```yaml
{
  "specversion": "<STRING>",                       # xRegistry core attributes
  "wotversionprofile": "semver",
  "registryid": "<STRING>",
  "self": "<URL>",
  "xid": "<XID>",
  "epoch": <UINTEGER>,
  "name": "<STRING>", ?
  "description": "<STRING>", ?
  "documentation": "<URL>", ?
  "labels": {
    "<STRING>": "<STRING>" *
  }, ?
  "createdat": "<TIMESTAMP>",
  "modifiedat": "<TIMESTAMP>",

  "model": { ... }, ?

  "thingdescriptiongroups": {                      # ThingDescriptionGroups collection
    "KEY": {                                       # thingdescriptiongroupid
      "thingdescriptiongroupid": "<STRING>",                  # xRegistry core attributes
      "self": "<URL>",
      "xid": "<XID>",
      "epoch": <UINTEGER>,
      "name": "<STRING>", ?
      "description": "<STRING>", ?
      "documentation": "<URL>", ?
      "labels": { "<STRING>": "<STRING>" * }, ?
      "createdat": "<TIMESTAMP>",
      "modifiedat": "<TIMESTAMP>",
      "deprecated": { ... }, ?

      "thingdescriptions": {                       # ThingDescriptions collection
        "KEY": {                                   # thingdescriptionid
          "thingdescriptionid": "<STRING>",                   # xRegistry core attributes
          "versionid": "<STRING>",
          "self": "<URL>",
          "xid": "<XID>",

          #  Start of default Version's attributes
          "epoch": <UINTEGER>,
          "name": "<STRING>", ?
          "description": "<STRING>", ?
          "documentation": "<URL>", ?
          "labels": { "<STRING>": "<STRING>" * }, ?
          "createdat": "<TIMESTAMP>",
          "modifiedat": "<TIMESTAMP>",
          "ancestorid": "<STRING>",
          "versionorigin": "<STRING>",              # authored or generated; server-set
          "contenttype": "<STRING>", ?             # application/td+json; see 4.2
          "format": "<STRING>",                    # MUST be "JSON-LD/1.1"
          "wotid": "<STRING>",                     # the document's authored 'id'
          "derivedfrom": [ "<STRING>" * ], ?       # advisory index of referenced TM wotids
          "manufacturer": "<STRING>", ?           # name from the TD
          "modelname": "<STRING>", ?              # textual model from the TD
          "discovery": {                           # discovery provenance
            "url": "<URL>",
            "observedat": "<TIMESTAMP>",
            "observerid": "<STRING>", ?
            "sourcekey": "<STRING>" ?
          }, ?
          "license": "<STRING>", ?                 # provenance metadata
          "publisher": "<STRING>", ?
          "standardsbody": "<STRING>", ?
          "canonicalurl": "<URL>", ?
          "maturity": "<STRING>", ?
          "formatvalidated": <BOOLEAN>, ?
          "formatvalidatedreason": "<STRING>", ?
          "compatibilityvalidated": <BOOLEAN>, ?
          "compatibilityvalidatedreason": "<STRING>", ?

          "thingdescriptionurl": "<URL>", ?
          "thingdescription": <ANY>, ?                        # the WoT-TD JSON-LD document
          "thingdescriptionbase64": "<STRING>", ?
          "documenturl": "<URL>",
          #  End of default Version's attributes

          "metaurl": "<URL>",
          "meta": { ... }, ?

          "versions": { ... }, ?
          "versionsurl": "<URL>",
          "versionscount": <UINTEGER>
        } *
      }, ?
      "thingdescriptionsurl": "<URL>",
      "thingdescriptionscount": <UINTEGER>
    } *
  }, ?
  "thingdescriptiongroupsurl": "<URL>",
  "thingdescriptiongroupscount": <UINTEGER>,

  "thingmodelgroups": {                            # ThingModelGroups collection
    "KEY": {                                       # thingmodelgroupid
      "thingmodelgroupid": "<STRING>",                        # xRegistry core attributes
      "self": "<URL>",
      "xid": "<XID>",
      "epoch": <UINTEGER>,
      "name": "<STRING>", ?
      "description": "<STRING>", ?
      "documentation": "<URL>", ?
      "labels": { "<STRING>": "<STRING>" * }, ?
      "createdat": "<TIMESTAMP>",
      "modifiedat": "<TIMESTAMP>",
      "deprecated": { ... }, ?

      "thingmodels": {                             # ThingModels collection
        "KEY": {                                   # thingmodelid
          "thingmodelid": "<STRING>",                         # xRegistry core attributes
          "versionid": "<STRING>",
          "self": "<URL>",
          "xid": "<XID>",

          #  Start of default Version's attributes
          "epoch": <UINTEGER>,
          "name": "<STRING>", ?
          "description": "<STRING>", ?
          "documentation": "<URL>", ?
          "labels": { "<STRING>": "<STRING>" * }, ?
          "createdat": "<TIMESTAMP>",
          "modifiedat": "<TIMESTAMP>",
          "ancestorid": "<STRING>",
          "versionorigin": "<STRING>",              # authored or generated; server-set
          "contenttype": "<STRING>", ?             # application/tm+json; see 4.4
          "format": "<STRING>",                    # MUST be "JSON-LD/1.1"
          "wotid": "<STRING>",                     # the document's authored 'id'
          "derivedfrom": [ "<STRING>" * ], ?       # advisory index of referenced TM wotids
          "license": "<STRING>", ?                 # provenance metadata
          "publisher": "<STRING>", ?
          "standardsbody": "<STRING>", ?
          "canonicalurl": "<URL>", ?
          "maturity": "<STRING>", ?
          "formatvalidated": <BOOLEAN>, ?
          "formatvalidatedreason": "<STRING>", ?
          "compatibilityvalidated": <BOOLEAN>, ?
          "compatibilityvalidatedreason": "<STRING>", ?

          "thingmodelurl": "<URL>", ?
          "thingmodel": <ANY>, ?                              # the WoT-TM JSON-LD document
          "thingmodelbase64": "<STRING>", ?
          "documenturl": "<URL>",
          #  End of default Version's attributes

          "metaurl": "<URL>",
          "meta": { ... }, ?

          "versions": { ... }, ?
          "versionsurl": "<URL>",
          "versionscount": <UINTEGER>
        } *
      }, ?
      "thingmodelsurl": "<URL>",
      "thingmodelscount": <UINTEGER>
    } *
  }, ?
  "thingmodelgroupsurl": "<URL>",
  "thingmodelgroupscount": <UINTEGER>
}
```

## 4. WoT Registry

The WoT Registry organizes Thing Descriptions, Thing Models, and their Versions.
It stores both their metadata and their documents.

Implementations of this specification MAY include additional extension
attributes, including the `*` attribute of type `any`.

Groups, Resources, and Versions inherit their Core attributes from the
[xRegistry specification][xRegistry Core].

### 4.1. Thing Description Groups

A Thing Description Group collects Thing Descriptions related in an
application-defined way, without restricting the contained Thing Descriptions.
Its Group Type (`<GROUP>`) name is `thingdescriptiongroup` (singular), and
its collection name is `thingdescriptiongroups`. It has no specific extension
attributes.

Every `thingdescription` Resource MUST reside inside a Thing Description
Group.

Example:

```yaml
{
  # xRegistry top-level attributes excluded for brevity

  "thingdescriptiongroups": {
    "fabrikam.factory-floor-01": {
      "thingdescriptiongroupid": "fabrikam.factory-floor-01",
      # other xRegistry Group-level attributes excluded for brevity

      "thingdescriptionsurl": "https://example.com/thingdescriptiongroups/fabrikam.factory-floor-01/thingdescriptions",
      "thingdescriptionscount": 12
    }
  },
  "thingdescriptiongroupsurl": "https://example.com/thingdescriptiongroups",
  "thingdescriptiongroupscount": 1
}
```

### 4.2. Thing Description Resources

A Thing Description Resource contains one or more Versions, each holding a
complete WoT-TD 1.1 JSON-LD document. Inside Thing Description Groups, its
Resource Type (`<RESOURCE>`) name is `thingdescription` and its collection
name is `thingdescriptions`.

In the SemVer profile, Thing Description Resources MUST use Core
[`versionmode`][Core versionmode] value `semver` and
[`singleversionroot`][Core singleversionroot]
value `true`, as specified in [Section 1.3](#13-versioning). Core derives
`ancestorid` by SemVer precedence and enforces one root
([`ancestorid`][Core ancestorid]).

The Version-level `versionorigin` attribute is REQUIRED, read-only, and uses
the strict enumeration `authored` or `generated`. In the SemVer profile,
[Section 1.3](#13-versioning) assigns `versionid` from `version.instance`
when valid, distinguishes generated IDs from rejected values, and
preserves the original document bytes. The incremental profile assigns
IDs as described in [Section 5.5](#55-incremental-profile).

The `format` attribute of a `thingdescription` Resource Version MUST be
`"JSON-LD/1.1"`. [model.json](model.json) declares the `format` enumeration
as `strict`, so a registry rejects any other value.

The `contenttype` of a `thingdescription` document MUST be
[`application/td+json`][WoT-TD media] or another media type that the
deployment has explicitly registered for WoT documents.

The client supplies `contenttype`, which determines the media type the
Registry uses for [document retrieval](#14-document-store). A Registry
MUST NOT serve a stored document under a client-supplied media type that
would interpret it as active content, such as `text/html`, `image/svg+xml`,
or `application/xhtml+xml`.
A Registry MUST either reject such a write or serve the document under the
media type this section requires.

WoT tooling dereferences a Version's document URL directly. When serving
a document it did not author over HTTP, a Registry SHOULD return
`X-Content-Type-Options: nosniff` or serve that document from an HTTP origin
separate from any Registry user interface. See [Section 7](#7-security).

The `wotid` attribute is REQUIRED and holds the document's authored WoT
identifier, distinct from the `thingdescriptionid`. See
[Section 5.1](#51-wot-identifiers-and-registry-ids). The OPTIONAL
`derivedfrom` attribute lists the `wotid`s of the Thing Models this Thing
Description extends or composes. It is a producer-supplied index rather than
an authority over the document's own references, as
[Section 5.2](#52-preserving-customer-documents) describes.

All Versions of a single Thing Description Resource MUST adhere to the
semantic rules of the Thing Description's [`compatibility`][Core compatibility]
attribute, if specified.

The default Version is the one served when no Version is named. It MUST be
determined by the xRegistry Core rules, including the Resource's
[`defaultversionsticky`][Core defaultversionsticky] setting. A deployment MAY
use that setting to pin the default to a Version other than the newest.
This specification does not redefine default-Version selection. See
[Version IDs][xRegistry version-ids] for more information.

A Registry MAY expose the following read-only string attributes on a
Thing Description Version. Both are OPTIONAL and describe the stored TD:

| Attribute | Source on the TD's root Thing |
| --- | --- |
| `manufacturer` | One inline Organization under [`https://schema.org/manufacturer`][Schema.org manufacturer], with one plain string value for `https://schema.org/name`. |
| `modelname` | One plain string value for [`https://schema.org/model`][Schema.org model]. |

The Registry matches the expanded terms under the applicable JSON-LD
context. The manufacturer object MUST explicitly have the type
`https://schema.org/Organization`. A Registry that exposes these attributes
MUST take each value verbatim from the bytes of that Version. It MUST omit
the corresponding attribute if the source is missing, empty or ambiguous,
is an identifier or object instead of a string, or needs a language
choice. It MUST NOT dereference an Organization or model identifier, read an
affordance, or infer a value from a publisher, title or Thing Model. If the
Registry cannot interpret the context without fetching it, it MUST omit the
affected attributes rather than fetch the context for indexing.
If a permitted write replaces the Version's document, the Registry MUST
recompute or omit these attributes. Extraction does not change the TD.

These attributes use Core [filter comparisons][Core filters]. For example,
`GET /thingdescriptiongroups/shop/thingdescriptions/pump/versions?filter=manufacturer=Fabrikam`
filters the Version collection. On a Resource collection, the same filter
inspects the exposed default Version, not all historical Versions.

### 4.3. Thing Model Groups

A Thing Model Group is a collection of Thing Models related in some
application-defined way, typically by vendor or product family. Its Group Type
name is `thingmodelgroup` (singular), and its collection name is
`thingmodelgroups`. It has no specific extension attributes.

Every `thingmodel` Resource MUST reside inside a Thing Model Group.

### 4.4. Thing Model Resources

Each `thingmodel` Resource groups one or more `versions`, each holding a
concrete WoT-TM 1.1 JSON-LD document. Within Thing Model Groups, its Resource
Type name is `thingmodel` and its collection name is `thingmodels`.

The `format` attribute of a `thingmodel` Resource Version MUST be
`"JSON-LD/1.1"`, enforced by the same `strict` enumeration used for
`thingdescription`. The `contenttype` MUST be
[`application/tm+json`][WoT-TM media] or another media type that the
deployment has explicitly registered for WoT documents. The constraint on
serving stored bytes as active content in
[Section 4.2](#42-thing-description-resources) also applies.

The `compatibility`, `versionid`, `versionorigin`, and
[`ancestorid`][Core ancestorid] rules for Thing
Models are defined in [Section 1.3](#13-versioning), subject to Core's
[`compatibility`][Core compatibility] and
[`versionid`][Core versionid] semantics. The Version-level `versionorigin` is
a REQUIRED string with the strict enumeration `authored` or `generated`, and is
read-only. The SemVer model declares `compatibility` under `metaattributes`,
with `required: true` and `default: backward`, as Core requires for an attribute
with a default.

The `wotid` attribute is REQUIRED on a `thingmodel` and holds the document's
authored WoT identifier, which is distinct from the `thingmodelid`. Where a
Thing Model extends another through a `tm:extends` link relation, references
one through `tm:ref`, or composes one through `tm:submodel`, the referenced
Thing Models' `wotid`s SHOULD be listed in `derivedfrom`.

### 4.5. Formats

Both Thing Descriptions and Thing Models are serialized as JSON-LD 1.1
documents, so both use the [Core `format`][Core format] identifier
`JSON-LD/1.1`. The Resource type (`thingdescription` versus `thingmodel`) and
the `contenttype` attribute distinguish the two document classes; `format`
does not.

#### 4.5.1. WoT Thing Description

- Format identifier: `JSON-LD/1.1`
- `contenttype`: [`application/td+json`][WoT-TD media], subject to the
  deployment rules in [Section 4.2](#42-thing-description-resources).
- Document: a JSON-LD 1.1 document conformant with
  [W3C WoT Thing Description 1.1][WoT-TD-1.1].
- The document's `@context` MUST include
  `https://www.w3.org/2022/wot/td/v1.1`.
- A URI-reference pointing to a TD MAY use a JSON-Pointer
  ([RFC 6901](https://www.rfc-editor.org/rfc/rfc6901)) fragment to deep-link
  into a particular property, action, or event affordance, for example,
  `…/thingdescriptions/lamp-42#/properties/status`.

#### 4.5.2. WoT Thing Model

- Format identifier: `JSON-LD/1.1`
- `contenttype`: [`application/tm+json`][WoT-TM media], subject to the
  deployment rules in [Section 4.4](#44-thing-model-resources).
- Document: a JSON-LD 1.1 document conformant with
  [W3C WoT Thing Model 1.1][WoT-TM-1.1].
- The document's `@context` MUST include
  `https://www.w3.org/2022/wot/td/v1.1` and the document's top-level
  `@type` MUST include `tm:ThingModel`.
- Deep-linking through JSON-Pointer fragments is permitted, as for TDs.

### 4.6. Provenance and Selection Metadata

Tools and autonomous agents need explicit metadata to choose among documents
describing similar Things rather than inferring their provenance from titles
or naming conventions. Each Version of a `thingdescription` or `thingmodel`
Resource can carry the following OPTIONAL attributes:

| Attribute | Type | Meaning |
|---|---|---|
| `license` | string | The license the document is offered under, as an [SPDX][SPDX] license expression or a URL |
| `publisher` | string | The organization that published the document |
| `standardsbody` | string | The standards organization that defines or endorses the document, where one does |
| `canonicalurl` | url | The canonical upstream location of the document, where it is also published outside this registry |
| `maturity` | string | One of `Standard`, `Vendor`, `Community`, or `Experimental` |

A Consumer choosing between candidate Thing Models SHOULD prefer, in order:

1. `maturity` of `Standard` accompanied by a `standardsbody`.
2. `maturity` of `Vendor`, or `maturity` of `Standard` with no `standardsbody`.
   The two rank equally: marking a document `Standard` does not make it an
   interoperable standard.
3. `maturity` of `Community`.
4. `maturity` of `Experimental`.
5. No `maturity` at all.

If the choice remains open, the Consumer SHOULD prefer the document whose
`canonicalurl` it already trusts. [model.json](model.json) declares the
`maturity` enumeration as `strict`, so a Registry rejects values outside this
set. A Consumer that nonetheless encounters one, for example from a federated
Registry, MUST NOT rank it above `Experimental`. This specification defines
no precedence for it.

These attributes are advisory and unverified assertions by the Resource's
writer about the document's origin and maturity. This specification defines
no mechanism for a Registry to validate a `publisher` or `standardsbody`
claim. A Registry MUST NOT be assumed to have validated one.

A Consumer MUST NOT treat these attributes as authenticated provenance. The
preference order only breaks ties among documents the Consumer already trusts,
whether by Group, writer identity, or an out-of-band signature. It MUST NOT be
used to establish trust in a document from an untrusted writer.

One `wotid` MAY legitimately match several Resources written by different
parties ([Section 5.3](#53-lookup)), so a Consumer can face this choice.
See also [Section 7](#7-security).

These attributes do not determine WoT identity. A Registry MUST NOT infer
that two documents share a WoT identity because their provenance attributes
agree, or that their WoT identities differ because those attributes differ.
`wotid` identifies the Thing or model, not an exact Version's bytes or
a unique Resource across Groups.

A Version MAY carry these attributes alongside the document they describe.
The xRegistry Core rules for writing and updating Version attributes apply.

### 4.7. Discovery Provenance

A Registry MAY expose `discovery`, a read-only object on a Thing Description
Version. It records an observation of the stored TD bytes, not a Publisher's
identity or a claim about who owns the Thing.

| Member | Type | Presence | Meaning |
| --- | --- | --- | --- |
| `url` | URL | REQUIRED | The absolute HTTP(S) URL from which the observer obtained these TD bytes, after any permitted redirects. It has no user information or fragment. |
| `observedat` | Timestamp | REQUIRED | When the observer obtained the bytes, using the Core timestamp type. |
| `observerid` | String | OPTIONAL | A nonempty deployment-assigned identifier for the observing service or system, not a person's identity. |
| `sourcekey` | String | OPTIONAL | A nonempty opaque key the observer assigns to the discovered source. The key stays the same across observations of that source by that observer. |

The Registry MUST omit the object if either REQUIRED value is unknown or
not authorized for disclosure to the reader, or if the URL discloses
credentials. It MUST omit either OPTIONAL value when unknown or not
authorized for disclosure, and MUST omit `sourcekey` unless it also
exposes `observerid`. The same restrictions apply to collection views
and filters. Compare a key only within the scope of its observer in the
assigning deployment. Equal values across deployments do not identify the
same observer or source. Neither field identifies the Thing or its
Registry Version.

The observation does not make the URL an exact Version address or a
retrieval instruction. It does not grant read or write access. If the
stored bytes are replaced, the Registry MUST remove the observation unless
it has an observation of the replacement bytes.

**Example (informative).** A discovery service reads a TD from an authorized
[WoT Discovery][WoT-Discovery] service and stores it in an intake Group with
the observed URL and time, its service identifier, and its stable source
key. A curator in the same deployment reviews that Version and uses an
authorized publishing process to copy its bytes and the observation fields
that the curated audience is authorized to see. The copy keeps the
original observer and key when both can be disclosed, not the curator's
identity. It keeps the same TD `id` and `wotid`, but has its own Registry
path and Version identity. If the intake Version came from a
federated Registry, the curator can also preserve the exact source identity
and byte digest using the existing
[Publication document association](../../publication/spec.md#registry-json-and-document-associations).
The curated Group applies its own access policy. Later discoveries do not
automatically change a curated Version or its Resource's default Version.

## 5. Identity and Resolution

### 5.1. WoT Identifiers and Registry Ids

xRegistry gives every entity an id — a `thingdescriptionid` or
`thingmodelid` for a Resource — and an [`xid`][Core XID], the stable path
those ids form within the Registry. Under
[Core's ID rules][Core id constraints], each entity id is constrained to
[RFC 3986][RFC3986] `unreserved` characters plus `:` and `@`, starting with a
letter, a digit, or `_`, at most 128 characters long, and unique
case-insensitively within its parent. A WoT identifier is a URI, such as
`urn:fabrikam:lamp:42` or `https://fabrikam.example/things/lamp-42`. It comes
from the TD or TM's `id` when present. Otherwise, the Producer supplies
`wotid` at write time as described below.

These identifiers serve a similar purpose but follow different grammars.
`https://fabrikam.example/things/lamp-42` is not a valid entity id or `xid`
component. The Registry's `xid` is separate from the WoT identifier. Where
an authored identifier satisfies the id grammar, a client MAY use it as
the Resource id. A Registry cannot rely on that choice.

This specification therefore does not equate them, and does not define a
mapping between them:

> A `thingdescription`'s `wotid` is its document's identity in the WoT
> identifier space ([Section 2.2.3](#223-wot-identifier)). Its
> `thingdescriptionid` is the Resource's id *within this registry* and is
> chosen by the client that creates the Resource, subject to the xRegistry
> Core id rules and to whatever further naming constraints the deployment
> imposes. This specification mandates no derivation between them. The same
> applies to a `thingmodel`'s `wotid` and `thingmodelid`.

A client creating a Resource therefore chooses its id the same way it chooses
a Group id:

- It names the id in the request path.
- It supplies the id in the request body.
- It omits the id and lets the registry assign one under the xRegistry
  Core rules.

This specification does not dictate this choice, and later resolution does not
depend on it. A Consumer holding a WoT identifier queries the Registry's
`wotid` attribute ([Section 5.3](#53-lookup)) to find matching Resources
rather than reconstructing their paths.

A deployment MAY derive its Resource ids from `wotid` values by a convention
of its own. The [OpenUSD Artifact Registry][OpenUSD Draft] working draft
defines one such construction. No convention is mandated by this
specification, and a Consumer MUST NOT assume that an id it did not assign
was produced by one.

A `wotid` MUST NOT encode a compatible revision of the document it names. In
the SemVer profile a Thing Model's major version MUST be included in that
stable identity, for example `urn:fabrikam:lamp:v1` or
`https://fabrikam.example/tm/lamp/v1`. Minor and patch revisions are carried by
`versionid` and `version.model`, not appended to the identifier. No particular
spelling of the major-version token
is mandated.

When a document is revised compatibly, the Registry creates a new Version
under the same Resource. The Resource ID and the `wotid` in Version
metadata MUST remain unchanged. A SemVer Thing Model breaking revision
uses a distinct major-version `wotid` as specified in
[Section 5.1.1](#511-breaking-changes-and-successor-identifiers).
A major Thing Description revision preserves the `wotid` in Version
metadata and the TD's authored `id`, if present. A new TD identifier
names a different concrete Thing.

A `wotid` is REQUIRED, and the rule for populating it depends on the document:

- Where the document carries an `id` member, `wotid` MUST equal it verbatim.
  A registry that parses the stored document MUST reject a write whose
  `wotid` differs from that `id`, rather than storing two identities for one
  document. A registry that does not parse the document cannot detect the
  disagreement. Both types of registry MUST NOT rewrite either value to
  resolve the disagreement, because
  [Section 5.2](#52-preserving-customer-documents) forbids editing the
  document.
- Where the document carries no `id` member — which
  [WoT-TD 1.1][WoT-TD-1.1] permits for TDs served from a fixed URL, and which
  is common for TMs — the Producer MUST supply a `wotid` at write time, and
  that supplied value is thereafter the document's identity in this registry.
- A registry MUST reject a write that supplies neither an `id` member nor a
  `wotid`, rather than inventing one, because an invented identifier is not
  stable across registries.

#### 5.1.1. Breaking Changes and Successor Identifiers

This subsection applies to SemVer. Incremental compatibility boundaries
follow Section 5.5.2.

A Producer publishing a breaking Thing Model change MUST use a new
major-version `wotid` and a distinct Resource. The predecessor's `wotid`
MUST NOT be modified. A major Thing Description revision remains a Version
of the same concrete Thing under the same `wotid` and Resource. If the
document carries an `id`, it matches
that `wotid`. A different `wotid` identifies a different concrete Thing,
not a breaking revision of the existing one.

The Producer publishing the breaking Thing Model successor MUST mark
the predecessor Resource with Core's [`deprecated`][xRegistry deprecated]
attribute. The attribute's `alternative` MUST be the successor Resource's
URL. The Registry MUST keep the predecessor Resource's Versions retrievable.
Deprecation alone MUST NOT cause the resolver to redirect a reference to the
successor. A Consumer MAY inspect the successor and explicitly choose to adopt
its different identity.

| | Predecessor | Successor |
|---|---|---|
| `wotid` | `urn:fabrikam:lamp:v1` | `urn:fabrikam:lamp:v2` |
| `thingmodelid` | `urn.fabrikam.lamp.v1` | `urn.fabrikam.lamp.v2` |
| Versions | `1.0.0`, `1.1.0`, `1.1.1` | `2.0.0` |
| `deprecated` | `alternative` names the successor URL | absent |

### 5.2. Preserving Customer Documents

By default, Registries store Thing Models and Thing Descriptions as authored.
A vendor, standards body, or toolchain can supply a document, and artifacts
outside the Registry can already reference it.

- The Registry MUST store the supplied document byte-for-byte unless the
  client explicitly requests a transformation. If the Registry applies a
  requested transformation, it stores the resulting bytes in the Version.
  The prohibition on rewriting identifiers below applies in either case.
- A registry MUST NOT rewrite the document's `id` member, its `links[].href`
  values, its `tm:extends` or `tm:ref` targets, or any other identifier
  internal to the document, into registry-specific identifiers.
- The Registry MUST return the exact stored bytes when a client retrieves
  the Version's domain document. Re-serializing on retrieval —
  reordering members, re-indenting, or normalizing its JSON-LD — is not
  permitted.

Rewriting is incompatible with these documents for three reasons:

- A TM published by a standards body is referenced by `id` from artifacts
  outside the registry, and rewriting the `id` would break those references
  even though the registry would still serve its copy as the standard document.
- A TD's `tm:extends` target resolves in the WoT identifier space, so a
  rewritten target no longer matches what any other WoT tool would look for.
- A document copied between two registries would acquire two different
  identities for the same bytes, so neither registry could tell the copies
  apart from distinct documents.

The Registry identifies the Resource through its `thingdescriptionid` or
`thingmodelid` and the resulting `xid`. An exact Version address identifies
a particular document revision. The Version's metadata carries its WoT
identity in `wotid`, which preserves the authored `id` when present, and
can index WoT references in `derivedfrom`. Keeping the identifier spaces
separate lets the document round-trip unchanged.

Where a registry wants the TD-to-TM link to be traversable without parsing the
document, it records the referenced Thing Models' *authored* identifiers in
the `derivedfrom` attribute. `derivedfrom` holds the target TMs' `wotid`
values, not `xid` values or the literal syntax of a relative reference.
Identify the target TM under the applicable reference rules before comparing
its `wotid` to this index.

`derivedfrom` is a producer-supplied *index* of the document's references, not
an authority over them. A registry MAY verify that it matches the
`tm:extends`, `tm:submodel`, `tm:ref`, and `links[].rel="type"` targets in the
stored document, and SHOULD reject a write where the two disagree. Where a
registry does not verify, the document is authoritative.

When making a trust, allow-list, or compliance decision about a document's
lineage, a Consumer MUST derive that lineage from the document itself and
MUST NOT rely on `derivedfrom` alone.

### 5.3. Lookup

A Consumer can resolve a WoT identifier to a stored document in two ways. The
identifier typically comes from a `tm:extends` link, a `tm:ref`, another
`links[].href`, or a message attribute.

**By path.** If the Consumer already has the Resource's Group and id, or
follows a stored `self` URL, it addresses the Resource directly:

```
/thingmodelgroups/<thingmodelgroupid>/thingmodels/<thingmodelid>
```

**By `wotid`.** Otherwise, the Consumer queries the `wotid` attribute. This is
the usual case because WoT documents reference one another by authored
identifier rather than by registry path:

```
GET /thingmodelgroups/Fabrikam.Lighting/thingmodels?filter=wotid=urn:fabrikam:lamp:v1
```

An implementation SHOULD avoid a full scan for each lookup, for example by
indexing `wotid` on `thingdescriptions` and `thingmodels`.

A `wotid` SHOULD be unique within a Group, so that a Group-scoped query for
one identifies a single Resource. Across Groups a `wotid` MAY repeat — the
same vendor TM legitimately appears in two tenants' Groups. A
registry-wide query MAY therefore match more than one Resource. Naming a
Group narrows the query but does not guarantee a unique match.

A Registry-wide query MUST return every matching Resource rather than an
arbitrary one of them. A Consumer can query the relevant Groups using Core
operations; the Group-scoped example does not define a root `thingmodels`
collection. [Section 4.6](#46-provenance-and-selection-metadata) governs
how a Consumer chooses among candidate TMs.

Version selection is separate from the *identifier*. The URL carries the
selection through the `versions` collection:

| Intent | Request |
|---|---|
| Default Version | `<resource-url>`, which serves its default Version |
| A specific Version | `<resource-url>/versions/<versionid>` |
| Enumerate Versions | `<resource-url>/versions` |

`<resource-url>` above is the Resource's [`self`][xRegistry self] URL with
the `$details` suffix removed. For HTTP Resource or Version metadata,
append `$details` at the end of the complete Resource or Version URL.
`<resource-url>/versions/2$details`, for example, requests Version `2`'s
metadata, and `<resource-url>/versions/2` requests its document. See
[Section 1.4](#14-document-store).

A request to the Resource URL without a Version returns the Core default,
even when [`defaultversionsticky`][Core defaultversionsticky]
is true. A registry MUST serve that default
when no Version is named.

For WoT document reference resolution, a resolver MUST use
[Section 5.4](#54-versioned-reference-resolution), not lexical id order,
publication time or an assumption that the default satisfies the reference.

Callers SHOULD NOT fold the identifier and version into one opaque string.
When carrying both through a transport, such as message headers, a caller
SHOULD use separate values, for example a
`wotid` header and a `versionid` header, rather than a single compound token
like `urn:fabrikam:lamp@3` that every recipient has to take apart. The
identifier stays a WoT identifier, and the version stays a `versionid` the
recipient can put straight into a URL.

#### 5.3.1. CloudEvents WoT Source Resolution

CloudEvents for a TD in this Registry MUST follow the proposed
[CloudEvents WoT profile][CE WoT profile]
([CloudEvents PR 1406](https://github.com/cloudevents/spec/pull/1406)). The
profile requires `describedby` and selects the TD through a Descriptor entry
of class `thingdescription`. The publication profile selects that entry by
name or, without a name, by the unique entry of that class. `source` and
`subject` retain their CloudEvents Core meanings; neither a `wotid` nor a
`wotversion` source query selects the TD or provides a fallback.

For a TD in this Registry, the Descriptor Publisher SHOULD use the document
URL of an explicit Thing Description Version as the entry's `url`. A Resource
URL returns the current Core default Version, including a sticky default, and
therefore does not identify a stable view.

The Document bytes of the referenced Version MUST be the resolved TD view.
Producing or publishing the view MUST NOT overwrite or rewrite stored authored
source bytes ([Section 5.2](#52-preserving-customer-documents)). When the
resolved view differs from the authored source, the Producer MUST publish the
resolved bytes as a publication Version with its own exact document address.
It MUST retain the authored source bytes separately. The Descriptor Publisher
MUST NOT reference an authored source Version whose bytes do not represent
the resolved view.

The Producer MUST use a separate Thing Description Resource sequence for
generated resolved views, distinct from the authored source sequence.
When the resolved view or its source closure changes, the Producer MUST
publish a new Version containing a generated TD with a fresh
`version.instance` valid for the publication sequence's profile.
The Registry assigns the new publication Version's
`versionid` from that value under the
[SemVer](#13-versioning) or [Incremental](#55-incremental-profile) rules.
The Producer leaves the stored authored TD and its `version.instance`
unchanged. The Descriptor Publisher MUST publish a new Descriptor Version
that points to the exact new resolved TD Version. Bytes at previously
published Version URLs remain unchanged.

The entry's OPTIONAL `affordanceselector` is a plain JSON Pointer selecting a
property, action or event in the referenced Version's resolved Document bytes,
not Registry metadata or an unresolved source document. Omission selects the
whole Thing. A Consumer MUST report a missing, invalid, ambiguous or unavailable
Descriptor, TD or selector rather than substitute another description.

A Consumer MAY retrieve the published resolved TD or reconstruct the same
logical view from a complete pinned source closure and the applicable
resolution rules. For a reconstructed view, the published Version's
`versionid` supplies `version.instance`, not the source TD's version.
If the closure cannot establish that result, the Consumer MUST obtain the
published view or report failure. It MUST NOT substitute live dependencies
or a pointer into an unresolved source document.
[Section 5.4.4](#544-publication-closure) records unresolved closure mappings;
the existing closure extension and schema alone do not establish that such
reconstruction is possible.

The [Publication byte checks](../../publication/spec.md#byte-descriptors)
apply to captured document bytes and the closure extension.

The CloudEvents `type` identifies the payload contract, not the Registry
Resource or TD Version; its revision is independent of `version.instance`,
`version.model`, `versionid`, and the Descriptor Version.

**Example (informative).** A site keeps the pump's authored TD at
`version.instance: "2.0.0"`. It publishes the resolved view in a separate
Resource sequence for an authorized audience. A changed dependency leads
the site to generate a TD with `version.instance: "2.1.0"` in that
sequence. The event's `describedby` selects the new Descriptor Version.
Its `thingdescription` entry uses this document URL:

```text
https://site.example/thingdescriptiongroups/shared/thingdescriptions/pump/versions/2.1.0
```

A Consumer can read the document directly from the site or use the
[HTTP Federation binding](../../bindings/http-federation.md#metadata-documents-and-versions)
to read that exact Version from the same authorized source. Both paths
return the same published bytes and identify the same supplying Registry,
Resource and Version. The TD keeps its `id`, and the Version metadata keeps
its `wotid`. The Descriptor, TD and exposed Registry metadata omit private
source names. A Core [`xref`][xRegistry xref] is a same-Registry Resource
alias; it does not bring a remote Version's bytes into the Consumer's Registry.

The [CloudEvents samples](samples/cloudevents.json) address an affordance and
the whole TD through Descriptors that reference an explicit Version.

#### 5.3.2. Retention of Descriptor-Linked Versions

A deployment MAY enable a retention policy for Descriptor-linked WoT
Versions outside Publication snapshots. This policy does not change the
[Publication retention rules](../../publication/spec.md#workflows-and-lifecycle)
for current channel heads or retained snapshots.

The deployment MUST declare which published Descriptor Versions it retains
under this policy and the scope of the WoT Versions it controls. For each
retained Descriptor Version, the policy protects the WoT document Versions
in that scope named by exact Version document URLs in its entries. It also
protects Thing Model Versions in that scope that the Publisher has pinned
as dependencies of those documents, including transitive Thing Model
dependencies. The Publisher MUST record each pin outside the authored
documents and identify the supplying Registry, Resource and exact Version.
A Resource URL, including one with a sticky default, does not pin a Version.
The policy does not select unpinned dependencies or fetch remote documents.
A remote Version whose bytes the deployment does not control is outside
the policy, even if it is visible through Federation.

While any retained Descriptor Version protects a Version, ordinary
operations MUST NOT delete that Version or remove or replace its document
bytes. A server MUST reject an entire ordinary delete request
that would remove a protected Version, including a request that names its
owning Resource or Group or deletes multiple entities at once.
See [Core's rules for deleting entities][Core delete].

Retention does not grant discovery or read access and does not prevent an
authorized emergency revocation. If a protected Version becomes
unavailable, the server reports the applicable exact-read failure
without substituting another Version. This policy
does not impose Registry-wide referential integrity or require reference
checks during ordinary storage. Enrollment, release, retention periods and
emergency revocation procedures are deployment policy; this section defines
no configuration or error format.

### 5.4. Versioned Reference Resolution

The resolver uses the target's trusted profile, not the referring document's
profile or the spelling of a version. [Section 1.3](#13-versioning) defines
SemVer Version assignment; [Section 5.5](#55-incremental-profile) defines
Incremental assignment and compatibility-line claims.

The following four records are informative descriptions of information already
used by the resolver. They do not define new document or Registry fields:

- **Revision:** a TD or TM revision in an authorized Resource sequence, with
  its logical identity, stored `versionid`, authored version, profile,
  `versionorigin`, compatibility line when applicable, and byte digest.
  The authored version and the stored id can differ.
- **Requirement:** what one reference asks for: its operator, target and
  any fragment, effective minimum version (floor), and explicit line if
  applicable.
- **Request:** how the caller wants to resolve the target: live selection,
  raw exact replay, or snapshot composition. Source authorization,
  prerelease policy, replay pins, and publication selection are caller inputs,
  not part of the authored requirement.
- **Result:** the exact target and the evidence used to identify it. A
  snapshot binding identifies the captured occurrence; the manifest identifies
  the publication in which the binding was verified.

#### 5.4.1. Floors and Pins

The table gives the permitted requirements for each authored occurrence.
In snapshot composition, the scope column applies to captured URI
matches. A match on `wotid` identifies a Resource.
An author MAY supply a floor, but MUST NOT supply a version range. In the
Incremental column, the line selector is `uav:compatibilityLine` and the only
permitted floor term is `uav:minVersion`.

| Authored occurrence | Target kind | Allowed target scope in snapshot composition | SemVer requirement | Incremental requirement for live selection or snapshot composition |
|---|---|---|---|---|
| `tm:extends` or `tm:submodel` link, or object containing an ordinary `tm:ref` | TM | Resource or exact Version | OPTIONAL `tm:minVersion` or `uav:minVersion`; no major cap. | Explicit line; OPTIONAL numeric floor. |
| TD link with `rel: "type"` | TM | Resource or exact Version | OPTIONAL `tm:minVersion` or `uav:minVersion`, combined with the TD's `version.model` as specified below; no major cap. | Explicit line; OPTIONAL numeric floor. `version.model` supplies no implicit floor. |
| `td:extends` or `td:subthing` link, or object containing an ordinary `td:ref` | TD | Resource or exact Version | OPTIONAL `td:minVersion` or `uav:minVersion`; the TD major cap applies only if there is a floor. | Explicit line; OPTIONAL numeric floor. |

Consumers MUST recognize floor and line members by expanded IRI under the
active [JSON-LD context][JSON-LD], including any term-scoped context. The
`uav` terms expand under `http://opcfoundation.org/UA/WoT-Binding/`. For
example, a different prefix mapped to that same namespace does not change
the expanded IRI of `uav:minVersion`. These terms do not add operators or
change the allowed locations of the WoT links and reference members.
The root is not a reference: a root line describes the containing
Incremental revision (Section 5.5.2) and is never inherited by its
dependencies. The root does not take an explicit floor. Values inside
opaque payloads such as `default` and `examples` are not reference
occurrences.

A floor MUST be a string and a line MUST be an absolute URI string.
`null` is not omission. More than one explicit floor term on an occurrence
is `invalid-floor`, even when the values agree. A floor term for the wrong
target kind is also `invalid-floor`.

- A SemVer floor MUST be a SemVer 2.0.0 string without build metadata
  and MUST NOT have the generated `0.0.0-N` form. Core's 128-character
  [id limit][Core id constraints] does not apply to floors. A line is
  not valid on a reference to a SemVer target.
- An Incremental floor MUST be a canonical positive decimal integer string
  (`[1-9][0-9]*`) in the target sequence. A generated integer is a normal
  candidate and MAY be used as a floor. An Incremental target has no
  implicit floor, major cap, or prerelease filter. A portable SemVer floor
  term is not valid for an Incremental target.

For SemVer, a Version MUST be at or above the effective floor if one is
present. A TD floor additionally requires the Version's major to equal the
floor's major, even for major zero. For example, a TD floor of `0.3.0`
admits `0.4.0` but excludes `1.0.0-rc.1` even if prereleases are allowed.
A TD reference with no floor can cross majors. A TM floor has no such cap:
a breaking TM major has a different `wotid`, not another candidate for the
same reference. Neither version field of a referring TD supplies a floor
for TD-to-TD references.

For TD type links, determine the target profiles before interpreting the
TD's `version.model`. It is an implicit floor for the SemVer-target links
only. If the TD has `version.model` and more than one SemVer-target link,
each such link MUST have an explicit floor. If one lacks it, SemVer type-link
resolution MUST report `ambiguous-floor`, even when the selected SemVer
link has its own floor. Report that ambiguity before validating individual
floor values. Otherwise use the greater of the implicit and explicit floors
by SemVer precedence, or the only floor present. Without `version.model`,
each SemVer link uses its own floor if present and omission is not
ambiguous. Incremental links independently require their own line.

A Consumer MAY retain the resolution result outside the document and later
supply a `versionid` or digest as a replay pin. A request MUST NOT supply
both. Authored references MUST NOT carry Registry replay pins.

When the resolver derives an implicit floor for a SemVer-target link from
`version.model`, a present value MUST satisfy the SemVer floor rules above.
An invalid value MUST produce `invalid-version`. Core's 128-character ID
limit does not apply to this floor.

<a id="553-reference-selection-and-replay"></a>

#### 5.4.2. Resolver Algorithm

For an external live or raw replay request, the caller MUST select an
authorized Registry and Group scope that identifies one Resource by `wotid`
([Section 5.3](#53-lookup)). If no Resource matches, the resolver MUST return
`not-found`. If several Resources match and the caller has not selected one,
the resolver MUST report that the Resource selection is ambiguous. The
resolver MUST NOT process a pin or derive requirements until it has
identified one Resource. A deprecated
Resource remains eligible; the resolver MUST NOT follow its
`deprecated.alternative` as a substitute. Compare Versions only within the
selected authoritative sequence. Live candidates MUST be Versions of a
conforming Resource of the expected target kind.

| Request | How it selects a Version | What the resolver MUST check |
|---|---|---|
| Live selection | Derive the requirement, then use the Core sticky `defaultversionid` if sticky. Otherwise select the highest eligible Version by SemVer precedence or Incremental numeric order. | Apply the target-kind and profile rules in Section 5.4.1. A sticky choice bypasses SemVer prerelease filtering only; if missing, return `not-found`, or if incompatible, return `unsatisfied`. With no sticky default and no eligible Version, return `unsatisfied`. Do not retry with another Resource or Version. |
| Raw exact replay | Use the caller's `versionid` or digest pin in the authorized Resource. If the digest matches multiple Versions, select the highest matching Version under the known target profile, irrespective of line. | Verify identity, authority and bytes, and any retained expectations used to verify the replayed revision. Do not derive or apply the authored floor or line, TD major cap, prerelease filter, or sticky default. Return `not-found` for a missing named Version or `pin-mismatch` for a digest with no match. Do not retry as live selection. |
| Snapshot composition | Open the supplied channel once, or verify the exact snapshot and its manifest. For an external occurrence, obtain the exact captured binding under Section 5.4.4 before testing acceptance. | Verify the bound revision's identity, authority and bytes. Check that revision against the authored requirement and applicable caller acceptance policy. Return `unsatisfied` if the revision fails the floor, line, major cap, or applicable prerelease policy. Do not retry with a live target, another bound revision or digest match, or another snapshot. Incomplete closure is not a successful composition. |

Ordinary Resource retrieval still serves the [Core default][Core defaults].
The resolver uses [`defaultversionsticky`][Core defaultversionsticky] for
live selection only. In manual mode the Core default need not be the highest
numeric Version. For live selection and snapshot composition, a SemVer
prerelease, including a generated id, is ineligible unless the caller sets
`allowPrerelease` or the effective floor is a prerelease. Only a sticky
default in live selection bypasses this filter. The filter does not weaken
the floor or TD major cap. An Incremental candidate MUST have an accepted claim
for the requested line and meet any numeric floor.

For `tm:ref` and `td:ref`, the resolver resolves the URI-reference
against the containing document's base URI under [RFC 3986][RFC3986].
In snapshot composition, the resolver uses the captured source base
([Section 5.4.4](#544-publication-closure)), not the URI of a local copy.
To identify a [same-document reference][RFC3986 same document], the
resolver MUST compare the resolved URI and the selected base URI as
exact strings, excluding fragments and without further normalization.
If the strings match, the resolver selects the containing revision
without a Resource lookup, pin, or substitution. For SemVer and a local
floor, the resolver uses that revision's authored `version.model` for
`tm:ref` or `version.instance` for `td:ref`. The resolver reports
`unsatisfied` if the authored value is missing and `invalid-version`
if the value is invalid.
The TD major cap still applies. For the Incremental profile, the resolver
uses the containing Version's trusted line and Version ID.

For composition, the resolver evaluates any fragment in the original
`tm:ref` or `td:ref` after selecting the Version. If the fragment is
invalid or its target is absent from the selected Version's document, the
resolver MUST fail reference resolution without trying another Version.

For example, if the base is `https://example.com/models/%7E`,
`#/properties/speed` selects the containing revision. The reference
`https://example.com/models/~#/properties/speed` instead requires
external matching; the resolver does not percent-decode `%7E` for the
same-document comparison. If the selected document has no `speed`
property, composition fails even if another Version has it.

A successful resolution MUST return `(wotid, versionid, contentdigest, origin)`.
The tuple identifies the selected Version and its stored bytes, not an
affordance selected by a fragment.
`contentdigest` is the digest of the stored bytes, not a manifest or
closure digest. `origin` is the supplying Registry's identity in the
resolver's verified source context. For a federated read, that context
is the [selected origin](../../federation/spec.md#read-operations).
For a captured Version, the checked document association supplies the
Registry identity in `originRegistry`. The `origin` result reports
provenance without authorizing endpoint access or identifying a document
location. It is distinct from the Version's `versionorigin` attribute.
This result definition does not prescribe a wire encoding for `origin`.

Raw replay does not validate the referring document. When validation or
composition uses the retrieved content, it MUST still apply the document and
reference rules for that operation. A pin cannot make invalid authored
syntax valid. Core-only storage does not establish that a document's
references are valid.

For example, a TD with `version.model: "2.3.0"` has a type link to the TM
`urn:example:pump-model:v2`. With revisions `2.2.0`, `2.3.0`, and `2.4.0`
available and no sticky default, live selection chooses `2.4.0`. A raw
pin for `2.2.0` returns that revision. Composition with a snapshot that
binds `2.2.0` rejects it as `unsatisfied`; a snapshot that binds `2.3.0`
can satisfy the requirement without replacing it with `2.4.0`.

#### 5.4.3. Errors

| Error | Meaning |
|---|---|
| `not-found` | Resource, pinned Version, or sticky default is absent. |
| `pin-mismatch` | No Version matches the caller's replay digest. |
| `unsatisfied` | No live candidate is eligible, or the selected, containing, or bound revision fails an applicable floor, line, major cap, or prerelease check. |
| `ambiguous-floor` | A TD has `version.model` and more than one SemVer-target type link, at least one without its own floor. |
| `invalid-floor` | Competing floor terms appear on one occurrence, or the term is not valid for the target kind or profile. |
| `invalid-line` | A line is not a valid absolute URI string, is not valid at that location, or is supplied for SemVer. |
| `compatibility-required` | An Incremental reference checked by live selection or snapshot composition lacks an explicit line. |
| `unknown-profile` | Trusted metadata does not establish a recognized target profile for live selection, snapshot acceptance, or ranking multiple replay digest matches. |
| `version-mismatch` | A supplied publication `versionid` disagrees with the authored or generated assignment. |
| `invalid-version` | A floor, local authored version, or publication version violates the applicable version rules. |
| `inconsistent-publication` | The root line and authorized Version metadata disagree, or trusted publication data identifies conflicting bytes or fixed metadata for the same source revision. |
| `closure-incomplete` | The manifest digest does not match, or necessary closure data, a binding, or bound content is absent or unsupported. |

These names identify domain outcomes, not replacements for Core's protocol
error envelopes or its [`versionid`][Core versionid] constraints.
This table does not assign a domain outcome to fragment evaluation failures.

#### 5.4.4. Publication closure

The requirements below define WoT closure data and its reference mapping.
The xRegistry Publication working draft defines
[opening a channel](../../publication/spec.md#opening-a-channel),
[manifest and byte integrity](../../publication/spec.md#manifest-and-integrity),
and the
[domain-closure rules](../../publication/spec.md#domain-closure-and-compatibility).
The [publication design](../../publication/design/design.md#a-complete-wot-publication)
is informative. Passing the closure schema alone does not establish that a
pinned WoT view is reconstructible.

A WoT publication that claims domain-complete closure MUST include the
`http://opcfoundation.org/UA/WoT-Binding/publication-closure/1` extension as
a REQUIRED manifest extension. Its document format is
`wot-publication-closure/1`, as defined by the
[closure schema](schemas/publication-closure.schema.json). The extension does
not change the authored WoT documents or their reference semantics.

The closure's `entries` array identifies the starting Version documents.
The Producer follows the domain closure rules above to check reference
occurrences reachable from those entries. Each `entries` item, binding
`source`, and binding `target` MUST be an exact Version XID in the
captured Registry view. A target MUST identify one associated Version
document, not a Resource XID, default-Version alias, WoT identifier or URL.
The closure document does not add a target-kind field or authorize a
substitute for the bound Version.

A Producer MUST derive the closure from the captured source document bytes,
not from the binding list. Each in-scope external reference occurrence in the
closure MUST have exactly one binding to its exact target Version. The binding's
`source`, `pointer`, `operator`, and `href` MUST identify that occurrence and
preserve its authored reference. A Consumer MUST verify those values against
the captured source bytes and MUST NOT resolve a missing binding against a
live Registry, select a default Version, or replace the target with a newer
Version.

The binding key MUST be `(source, pointer)`. Source identity follows Core's
XID rules; pointer comparison MUST be case-sensitive. `pointer` MUST be an
RFC 6901 JSON Pointer into the original captured JSON document, not a
URI-fragment pointer or a pointer into expanded or resolved JSON-LD.
For a `links` occurrence it MUST identify the link object. For an ordinary
`tm:ref` or `td:ref` it MUST identify the object containing that member.
JSON Pointer escaping applies to the actual authored member names, including
an alternative JSON-LD prefix. Array indexes MUST use their RFC 6901 spelling.

Each reachable in-scope external occurrence MUST have exactly one binding.
A Consumer MUST reject duplicate binding keys, including duplicates with the
same target, and MUST reject bindings to local, unreachable, or nonexistent
occurrences. Two different occurrences referring to the same target remain
distinct bindings. If one pointed-to object contains several in-scope
reference members, including aliases for the same expanded member, a
Consumer MUST reject it as an ambiguous occurrence rather than choosing one.
The binding's `href` MUST equal the source reference's JSON string value,
including its fragment, without URI resolution or percent decoding.

`operator` MUST use the canonical string in the following table. These
strings are closure labels, not terms expanded through a context on the
closure document:

| Source occurrence | Canonical `operator` |
| --- | --- |
| Link with `rel: "tm:extends"` | `tm:extends` |
| Link with `rel: "tm:submodel"` | `tm:submodel` |
| Ordinary member expanding to `https://www.w3.org/2019/wot/tm#ref` | `tm:ref` |
| Link with `rel: "td:extends"` | `td:extends` |
| Link with `rel: "td:subthing"` | `td:subthing` |
| Ordinary member expanding to `https://www.w3.org/2019/wot/td#ref` | `td:ref` |
| TD link with `rel: "type"` | `type` |

A Consumer MUST compare canonical operators as exact strings and MUST reject
unknown or mismatched operators. Member names MUST be interpreted under
their captured effective JSON-LD contexts; the literal prefix alone does not
establish a member's meaning. Link relations in the table are literal `rel`
values. A prefix declaration MUST NOT turn another relation string into one
of these values. In particular, `type` is a link relation, not `@type` or an
IRI formed by appending `type` to the TD namespace. These representation rules
do not change the composition semantics of the named operators.

For example, `/properties/a~1b~0c` identifies the object under the authored
property name `a/b~c`. If that object contains an ordinary reference spelled
`model:ref`, expanding to `https://www.w3.org/2019/wot/tm#ref`, its binding
records `operator: "tm:ref"` and retains the pointer's authored spelling.
Recording `model:ref` as the binding operator is invalid. Binding `/links/0`
twice is also invalid even if both records name the same Version. Omitting
`/links/1` because it references that same Version leaves closure incomplete.

Consumers MUST use captured contexts or a supported immutable context set;
opening a publication MUST NOT fetch live contexts.

Before validating closure bindings, the Producer and Consumer MUST
establish each candidate's identity, Resource kind, and any `wotid` from
the captured Registry graph and model. The source Version's
[document association](../../publication/spec.md#registry-json-and-document-associations)
supplies `base` for resolving its relative references. A base does not
by itself establish a target document URI. `originRegistry` reports
provenance and MUST NOT be used for target matching.

Core document-view metadata omits [`documenturl`][xRegistry documenturl].
For every domain-complete WoT closure claim, the Producer MUST store the
document identity artifact as a separate exact Version document. The
Producer MUST put its byte descriptor in the manifest's `extensions`
object under the key
`http://opcfoundation.org/UA/WoT-Binding/publication-document-identities/1`.
The Producer MUST also list the extension URI in `requiredExtensions`.

The artifact's `format` is `wot-publication-document-identities/1`.
When no document URI mappings apply, the Producer supplies an empty
`identities` array. Each record in the array contains a fragment-free
absolute document `uri` and exactly one of these target fields:

| Field | Target in the captured Registry view |
| --- | --- |
| `resource` | Resource XID. The URI identifies the Resource, not a specific Version. |
| `version` | Exact Version XID. The URI identifies that Version. |

The Producer MUST obtain each original document URI and its scope from
the source's document access mapping, then record the corresponding XID
in the captured Registry view. For every resolved URI used to classify a
reachable occurrence, the Producer MUST capture all applicable document
URI mappings in that view, including mappings needed to recognize
out-of-profile targets. The Producer and Consumer MUST NOT establish
candidate identities from closure binding targets, unrecorded retrieval
locations, or live lookups during closure validation.

The Consumer MUST reject any domain-complete WoT closure claim if the
manifest omits the identity extension or does not list it in
`requiredExtensions`, even if the Consumer can match every occurrence
by `wotid`. Before matching references, the Consumer MUST verify the
artifact against the manifest's byte descriptor, validate its shape
against the
[document identity schema](schemas/publication-document-identities.schema.json),
and check that each target exists at its recorded scope in the captured
graph. In the
[document identity example](samples/publication-document-identities.json),
the Resource URL identifies `base`, while the exact Version URL identifies
only Version `7` of that Resource. Neither record authorizes retrieval
from its URI.

The Producer and Consumer apply the same-document check in
[Section 5.4.2](#542-resolver-algorithm) to `tm:ref` and `td:ref` before
external matching. For each external reference occurrence, they MUST
resolve the authored `href` against the source document's captured base
and remove its fragment before comparing URI strings exactly, without
further normalization. The matched identity establishes whether the
target is a Resource or an exact Version. The Producer MUST bind only
targets that match both the allowed scope and the Resource kind in
[Section 5.4.1](#541-floors-and-pins). The Consumer MUST reject a binding
if the matched target's scope or Resource kind is not permitted for that
operator.
For a Resource-level match, the bound Version MUST belong to that Resource.
For an exact-Version match, the binding MUST name that Version. If no
mapping is defined for the reference kind, the Consumer MUST reject the
binding. Having established the exact bound Version, the Consumer MUST
check it under the snapshot composition row of Section 5.4.2. Neither a
Resource-level match nor an exact-Version URI waives this check.

For an ordinary `tm:ref`, one unique identity match to a Thing Model Resource
classifies the occurrence as an in-scope dependency. One unique match to a
Schema Resource classifies it as a Schema reference outside this WoT closure
profile; that occurrence MUST NOT have a closure binding. A match to another
Resource kind is invalid. This classification uses captured model and URI
identities, not a binding target. The Schema document itself is not thereby
included in WoT closure or validated by this profile.

A `links` occurrence with `rel: "describedby"` that identifies a Schema
Resource is also outside this profile and MUST NOT have a closure binding.

For example, a `type` link can identify a Thing Model Resource by
`wotid` or its captured document URI, or identify an exact Thing Model
Version by that Version's captured document URI. A captured document
URI is usable only at its recorded Resource or Version scope. If the
resolved URI matches multiple distinct targets, the mapping is ambiguous.
A Resource and one of its Versions are distinct targets even if they
share a URI. Duplicate records for the same target do not create ambiguity.

If no captured identity matches or the match is ambiguous, the Producer MUST
NOT claim domain-complete closure and the Consumer MUST reject such a claim.
The binding list cannot resolve the ambiguity. This profile does not include
Schema Resource documents or OPC UA `uav:dataTypeDefinitions` materialization
references; another closure profile is needed to cover those dependencies.

The [closure schema](schemas/publication-closure.schema.json) checks
closure-record structure. Reference coverage and correct Version binding
are subject to the semantic validation rules above.

#### 5.4.5. Payload Schema Capture

A Publisher MAY include a payload schema in a WoT snapshot for
replay under an accepted publication profile. This option uses the
[captured Registry JSON and document associations](../../publication/spec.md#registry-json-and-document-associations).
It does not extend the closure bindings in Section 5.4.4 or make payload
schemas part of baseline WoT closure.

The Publisher and Consumer MUST apply the same immutable profile. The
profile MUST identify the supported schema format and the authorized
source Registry contexts, and specify when to use each selection below.
The caller identifies the exact captured Version that supplies the
reference. One reference source does not serve as a fallback for another.

- **Descriptor entry.** When a CloudEvent does not supply `dataschema`,
  the Publisher and Consumer select the `schema` entry from the selected
  Descriptor Version's captured metadata using the
  [CloudEvents WoT profile][CE WoT schema selection]. They use that
  entry's `url`. The Descriptor is metadata in the checked Registry
  JSON; it does not acquire a Version document. An event with `dataschema`
  uses that attribute as the sole schema input under the CloudEvents WoT
  profile. Capturing an event's `dataschema` is outside this option.
- **TD Form member.** The profile identifies a Form for the operation in
  one exact captured TD Version and names the schema URI member by its
  expanded IRI. For example, a binding profile can recognize a message
  schema URI in a Form for subscribing to one event. The profile MUST
  define how to select exactly one Form in the original TD, whether the
  member is REQUIRED, and how to determine its reference base. The
  Publisher and Consumer read the member from the verified TD bytes
  using captured or supported immutable contexts. The member's value
  MUST be a single URI-reference string. For a relative reference, they
  use the original TD base under [WoT-TD 1.1][WoT-TD-1.1]: the TD's
  `base`, or the TD document association's `base` if the TD omits it.
  If the profile defines a Form-specific base derived from captured
  data, they use that base instead. They resolve the URI-reference
  under [RFC 3986][RFC3986]. A Form's `href` is not the reference base
  unless the profile says to use it. The Publisher and Consumer MUST NOT
  use the snapshot's retrieval URL as the reference base.

The resulting URL MUST be fragment-free and identify the exact HTTP
document URL of a non-alias [Schema Resource Version][xRegistry Schema].
No default Version URL or metadata URL qualifies. In the captured Registry
view, the Publisher and Consumer MUST find exactly one Schema Version
whose document association identifies that source. They compare the
resolved URL string exactly with the explicit Version document URL string.
That Version URL uses the association's `originVersion` at the authorized
HTTP Registry root named in the profile for the association's
`originRegistry`. Neither an origin identifier nor a reference occurrence
is an instruction to fetch content.

The Publisher MUST include the schema's exact bytes through that
association's [byte descriptor](../../publication/spec.md#byte-descriptors).
The Consumer MUST verify those bytes and use the association's `base` for
relative references. This option supports only schemas whose references
can be resolved within the verified schema document under the selected
format. It does not cover other Descriptor classes, unrecognized TD
members, or chains of references to other schema documents.

Replay MUST fail if the selected Form or the reference base needed to
resolve its schema URI is missing, selection is invalid or ambiguous, or
the profile requires a schema and none is selected. If a schema is selected,
replay MUST fail unless there is one matching captured Version, its bytes
pass verification, and the Consumer supports the profile's schema
interpretation. Replay MUST NOT fetch a live reference URL, use a bundled
substitute, or fall back to a default Version. Authorization and retrieval
limits still apply to captured content.

### 5.5. Incremental Profile

#### 5.5.1. Publication

The incremental model uses Core `versionmode: manual` and
`singleversionroot: false`. Core lineage and default retrieval do not
define compatibility or numeric ordering. A Registry MUST NOT change its
versioning profile in place after publishing Versions.

A Version ID is a string matching `[1-9][0-9]*` and fitting Core's
128-character limit. The publishing authority MUST maintain a durable
high-water mark for each authoritative Resource sequence, including
deleted Versions. It MUST assign the ID as follows:

1. If TM `version.model` or TD `version.instance` is a canonical
   positive integer string, use that value and set `versionorigin` to
   `authored`. Reject it if oversized or not greater than the mark.
2. Otherwise preserve the authored field, including absence, assign
   the mark plus one, and set `versionorigin` to `generated`. If no ID
   fits, reject publication.
3. If the caller supplied a Version ID, reject invalid syntax as
   `invalid-version` or a different assignment as `version-mismatch`.
4. Commit the bytes, metadata and new mark atomically. Failed writes
   MUST NOT expose a Version or change the mark.

The mark starts at zero for a fresh sequence. Deleting a Resource or
restoring a backup MUST NOT permit reuse under the same authoritative
sequence identity. Migration uses a separate endpoint, with explicit
old-to-new mappings if numbering changes. A resolver MUST NOT compare
numbers from independent sequences. It MAY compare replica results
only against verified original sequence identity and numbering.

#### 5.5.2. Compatibility Line

A compatibility line is an absolute URI compared exactly. A publisher that
assigns a later Version to a line asserts that the Version can substitute for
every earlier Version of that Resource in the same line under the publisher's
documented public interface. Neither shared ancestry nor a larger ID
proves compatibility. The SemVer rule requiring a TM major in `wotid`
does not apply. A breaking update to the same logical document can
start a different line without changing `wotid`.

An authorized Producer MAY author `uav:compatibilityLine` in the document
root or supply `compatibilityline` separately as Version metadata.
Supplying metadata does not change the document bytes. If both values are
present they MUST agree exactly, or publication fails as
`inconsistent-publication`. A value, when supplied, MUST be an
absolute URI; null or an empty string is not omission. Creation fixes
the effective value, including absence. Changing it requires a new
Version. Replacing the document bytes also requires a new Version.
A missing line MUST NOT be inferred from `wotid`, a digest or
the Version ID.

The publisher MUST bind a claim to the profile, authoritative Resource
sequence, exact Version and content digest. A Consumer MUST accept it
only from an authorized publisher or configured trusted provider acting
for that sequence. A Version without an accepted claim MAY be fetched
directly but MUST NOT satisfy compatibility-line selection. The
incremental model does not assert Core Resource-wide backward
compatibility across different lines.

## 6. Relationships and Cross-References

Sections [6.1](#61-thing-description-to-thing-model),
[6.3](#63-thing-description-to-endpoint-registry), and
[6.4](#64-thing-description-to-schema-registry) describe relationships
informatively. [Section 6.2](#62-thing-description-to-thing-description)
identifies the proposed TD-to-TD mechanisms covered by the resolution
rules in [Section 5.4](#54-versioned-reference-resolution). Those rules do
not require a Registry to resolve references during ordinary storage.
[Section 6.5](#65-affordance-grouping) is normative.

### 6.1. Thing Description to Thing Model

A WoT-TD 1.1 document can declare that it conforms to one or more Thing
Models using the `links` member ([WoT-TD 1.1 §6.3.8][WoT-TD-1.1]) with
`"rel": "type"`, the convention specified in
[WoT-TD 1.1 §9.4, Derivation of Thing Description Instances][WoT-TD-1.1].

When the referenced Thing Model resides in the same WoT Registry, the
link's `href` can use the Thing Model's
[`documenturl`][xRegistry documenturl] or, when enabled, its
[`shortself`][xRegistry shortself]. A link carrying
`"type": "application/tm+json"` is expected to dereference to the TM
document itself and not to xRegistry metadata
([Section 1.4](#14-document-store)).

Because
[Section 5.2](#52-preserving-customer-documents) forbids rewriting, a document
that already carries an `href` in the WoT identifier space keeps it. The
Producer can record the target's `wotid` in `derivedfrom` without modifying
the link.

An absolute document URL in `href` keeps the target unchanged if the TD
is copied to another Registry. A registry-relative path can resolve to
a different target after the copy. The Registry preserves existing links
as authored under [Section 5.2](#52-preserving-customer-documents).

For example:

```json
{
  "@context": "https://www.w3.org/2022/wot/td/v1.1",
  "@type": "Thing",
  "title": "Lamp #42",
  "links": [
    {
      "rel": "type",
      "href": "https://example.com/thingmodelgroups/Fabrikam.Lighting/thingmodels/urn.fabrikam.lamp.v1",
      "type": "application/tm+json"
    }
  ]
}
```

A Thing Description and the Thing Model it derives from are two distinct
Resources with independent lifecycles, so this relationship is expressed
through the TD document's `links` member rather than through the xRegistry
[`xref`][xRegistry xref] attribute, which exists to surface the *same*
Resource under more than one Group.

### 6.2. Thing Description to Thing Description

For `td:extends`, `td:subthing`, and `td:ref`,
[Section 5.4](#54-versioned-reference-resolution) defines how a resolver
identifies the TD revision supplied to the composition operator. It does
not change the operator's inheritance, child-relationship, or
definition-reference semantics. Other TD links are outside this rule.

### 6.3. Thing Description to Endpoint Registry

A WoT-TD 1.1 `forms` entry binds an interaction affordance to a network
endpoint.

When a Thing Description shares an endpoint independently managed by an
xRegistry [Endpoint Registry][xRegistry Endpoint], implementations typically
correlate the TD's `forms[].href` with a protocol binding documented by
the corresponding `endpoint` Resource. The `href` addresses the Thing
interface, not the Registry Resource that describes it.

This specification does not require an `endpoint` Resource to exist for every
`forms` entry, nor does it require any specific naming or correlation
mechanism. Implementations are free to define their own conventions to
correlate the two.

### 6.4. Thing Description to Schema Registry

A WoT-TD 1.1 property, action, or event affordance can reference an external
data schema rather than declaring its data schema inline.

When the referenced
schema is managed by an xRegistry [Schema Registry][xRegistry Schema],
implementations typically express the reference using the WoT
[`tm:ref`][WoT-TM-1.1] mechanism (in TMs) or a `links` entry with
`"rel": "describedby"` (in TDs). The `tm:ref` value or the link's `href`,
respectively, refers to the `schema` Resource Version's
[`documenturl`][xRegistry documenturl].

### 6.5. Affordance Grouping

A Thing Description declares its properties, actions, and events in the
`properties`, `actions`, and `events` members of a single document, as defined
by [WoT-TD 1.1][WoT-TD-1.1]. This specification requires nothing more:

- A registry MUST accept and serve a valid TD whose affordances are all
  declared in one document, with no grouping construct of any kind.
- A registry MUST NOT require an affordance to belong to a group before the
  registry stores, retrieves, or references it.
- Nothing in this specification — Resource layout, identity, versioning, or
  cross-referencing — depends on affordances being partitioned.

Proposals to sub-divide a large TD's affordances, such as a `td:submodel`
grouping member, are being discussed in the W3C WoT community. Were such a
mechanism to be standardized, a WoT Registry would store a TD that uses it
exactly as it stores any other TD, since the grouping is a member of the
document rather than the registry model. Interpreting the grouping is
OPTIONAL. A registry that does not understand the mechanism MUST still
store and serve the document unchanged, as specified in
[Section 5.2](#52-preserving-customer-documents).

Documents authored outside the Registry routinely contain no grouping
construct. They MUST remain fully supported.

## 7. Security

Like [xRegistry Core][xRegistry Core], this specification does not specify how
to authenticate users, what access levels to grant them, or how to secure the
APIs.

Implementations are expected to use authentication and authorization
suited to the application domain and deployment environment. These
mechanisms MAY include OAuth 2.0, OpenID Connect, API keys, or other options
suited to the use case.

A deployment can use `thingdescriptiongroup` and `thingmodelgroup` as
authorization boundaries, granting users access to specific Groups and the
Things or Thing Models they contain. It can also restrict access to specific
Versions of `thingdescription` and `thingmodel` Resources.

Operators of a WoT Registry SHOULD be aware that Thing Descriptions can
expose detailed information about deployed devices, including network
locations, operational endpoints, and security schemes. The
[WoT Security and Privacy Considerations][WoT-Security] document gives
additional guidance.

The document-preservation and selection rules introduce the following risks:

- **Composition can retrieve external documents.** A Thing Model composes
  other Thing Models through `tm:extends` and `tm:ref`, and a Thing Description
  names network endpoints through `links[].href` and `forms[].href`. These
  are authored strings taken verbatim from a document the registry did not
  write ([Section 5.2](#52-preserving-customer-documents)). Looking up a
  Registry identity is not the same as fetching an authored URL or invoking
  the Thing operation named by a form. When a resolver fetches a URL, it
  uses its own network position and credentials, not the author's.

  A Consumer or Registry that resolves authored references or follows
  `thingdescriptionurl` or `thingmodelurl` SHOULD confine resolution to the
  Registry and its declared federation links. When it dereferences one of
  these URLs, it SHOULD:

  - Restrict the scheme to `https`,
  - Reject targets that resolve to loopback, link-local, or other internal
    address ranges,
  - Decline to follow cross-origin redirects, and
  - Bound both the depth and the total size of the composition closure.

  A document retrieved through `thingdescriptionurl` or `thingmodelurl`
  can come from a location outside the Registry's control. This specification
  defines no integrity check for those bytes.

- **Provenance metadata is self-asserted.** `license`, `publisher`,
  `standardsbody`, `canonicalurl`, and `maturity` are supplied by the
  writer of each Version. This specification mandates no verification of
  these claims
  ([Section 4.6](#46-provenance-and-selection-metadata)).

  The same `wotid` MAY appear in more than one Group
  ([Section 5.3](#53-lookup)). A writer with access to any Group within a
  Registry-wide query's scope can therefore publish a document carrying another
  party's `wotid` and use `maturity` or `standardsbody` to raise its rank. A
  Consumer selecting on those attributes alone would compose the attacker's
  Thing Model and bind its affordances to that model's endpoints.

  Selection MUST therefore be scoped to writers the Consumer already trusts.

- **Serving stored documents from the Registry UI's origin adds risk.** The
  Registry serves the stored bytes under a client-supplied `contenttype`
  ([Section 5.2](#52-preserving-customer-documents)).
  [Section 4.2](#42-thing-description-resources) constrains which media types
  a registry will serve it under. Format validation does not help here: a
  document can be valid JSON-LD 1.1 and still execute as script if served as
  `text/html`.

---

[Core versionmode]: https://github.com/xregistry/spec/blob/4966096b16828f590ac3b3b8cb4c07515a796a88/core/model.md#groupsstringresourcesstringversionmode
[Core singleversionroot]: https://github.com/xregistry/spec/blob/4966096b16828f590ac3b3b8cb4c07515a796a88/core/model.md#groupsstringresourcesstringsingleversionroot
[Core ancestorid]: https://github.com/xregistry/spec/blob/4966096b16828f590ac3b3b8cb4c07515a796a88/core/spec.md#ancestorid-attribute
[Core id constraints]: https://github.com/xregistry/spec/blob/4966096b16828f590ac3b3b8cb4c07515a796a88/core/spec.md#singularid-id-attribute
[Core XID]: https://github.com/xregistry/spec/blob/4966096b16828f590ac3b3b8cb4c07515a796a88/core/spec.md#xid-attribute
[Core versionid]: https://github.com/xregistry/spec/blob/4966096b16828f590ac3b3b8cb4c07515a796a88/core/spec.md#versionid-attribute
[Core Version IDs]: https://github.com/xregistry/spec/blob/4966096b16828f590ac3b3b8cb4c07515a796a88/core/spec.md#version-ids
[Core read-only rules]: https://github.com/xregistry/spec/blob/4966096b16828f590ac3b3b8cb4c07515a796a88/core/spec.md#read-only-changed
[Core compatibility]: https://github.com/xregistry/spec/blob/4966096b16828f590ac3b3b8cb4c07515a796a88/core/spec.md#compatibility-attribute
[Core validatecompatibility]: https://github.com/xregistry/spec/blob/4966096b16828f590ac3b3b8cb4c07515a796a88/core/model.md#groupsstringresourcesstringvalidatecompatibility
[Core strictvalidation]: https://github.com/xregistry/spec/blob/4966096b16828f590ac3b3b8cb4c07515a796a88/core/model.md#groupsstringresourcesstringstrictvalidation
[Core defaultversionsticky]: https://github.com/xregistry/spec/blob/4966096b16828f590ac3b3b8cb4c07515a796a88/core/spec.md#defaultversionsticky-attribute
[Core defaults]: https://github.com/xregistry/spec/blob/4966096b16828f590ac3b3b8cb4c07515a796a88/core/spec.md#default-version-of-a-resource
[Core filters]: https://github.com/xregistry/spec/blob/4966096b16828f590ac3b3b8cb4c07515a796a88/core/spec.md#filter-flag
[Core attributes]: https://github.com/xregistry/spec/blob/4966096b16828f590ac3b3b8cb4c07515a796a88/core/spec.md#notational-conventions
[Core delete]: https://github.com/xregistry/spec/blob/4966096b16828f590ac3b3b8cb4c07515a796a88/core/spec.md#deleting-entities
[Core document view]: https://github.com/xregistry/spec/blob/4966096b16828f590ac3b3b8cb4c07515a796a88/core/spec.md#doc-flag
[Core format]: https://github.com/xregistry/spec/blob/4966096b16828f590ac3b3b8cb4c07515a796a88/core/spec.md#format-attribute
[Core HTTP views]: https://github.com/xregistry/spec/blob/4966096b16828f590ac3b3b8cb4c07515a796a88/core/http.md#resource-metadata-vs-resource-document
[WoT-TD-1.1]: https://www.w3.org/TR/wot-thing-description11/
[WoT-TM-1.1]: https://www.w3.org/TR/wot-thing-description11#thing-model
[WoT-TD media]: https://www.w3.org/TR/wot-thing-description11#media-type-section
[WoT-TM media]: https://www.w3.org/TR/wot-thing-description11#media-type-section-tm
[JSON-LD]: https://www.w3.org/TR/json-ld11/
[SemVer]: https://semver.org/spec/v2.0.0.html
[Schema.org manufacturer]: https://schema.org/manufacturer
[Schema.org model]: https://schema.org/model
[CE WoT profile]: https://github.com/cloudevents/spec/blob/278dcbde5f51b65e62863c5d0d144c7f366fec74/cloudevents/extensions/wot.md
[CE WoT schema selection]: https://github.com/cloudevents/spec/blob/278dcbde5f51b65e62863c5d0d144c7f366fec74/cloudevents/extensions/wot.md#dataschema-and-datacontenttype
[WoT-Discovery]: https://www.w3.org/TR/wot-discovery/
[WoT-Security]: https://www.w3.org/TR/wot-security/
[RFC3986]: https://www.rfc-editor.org/rfc/rfc3986
[RFC3986 same document]: https://www.rfc-editor.org/rfc/rfc3986.html#section-4.4
[SPDX]: https://spdx.org/licenses/
[OpenUSD Draft]: ../openusd/spec.md
[xRegistry Core]: https://github.com/xregistry/spec/blob/4966096b16828f590ac3b3b8cb4c07515a796a88/core/spec.md
[xRegistry Endpoint]: https://xregistry.io/xreg/xregistryspecs/endpoint-v1/docs/spec.html
[xRegistry Message]: https://xregistry.io/xreg/xregistryspecs/message-v1/docs/spec.html
[xRegistry Schema]: https://xregistry.io/xreg/xregistryspecs/schema-v1/docs/spec.html
[xRegistry self]: https://github.com/xregistry/spec/blob/4966096b16828f590ac3b3b8cb4c07515a796a88/core/spec.md#self-attribute
[xRegistry documenturl]: https://github.com/xregistry/spec/blob/4966096b16828f590ac3b3b8cb4c07515a796a88/core/spec.md#documenturl-attribute
[xRegistry shortself]: https://github.com/xregistry/spec/blob/4966096b16828f590ac3b3b8cb4c07515a796a88/core/spec.md#shortself-attribute
[xRegistry compatibility]: https://github.com/xregistry/spec/blob/4966096b16828f590ac3b3b8cb4c07515a796a88/core/spec.md#compatibility-attribute
[xRegistry ancestorid]: https://github.com/xregistry/spec/blob/4966096b16828f590ac3b3b8cb4c07515a796a88/core/spec.md#ancestorid-attribute
[xRegistry deprecated]: https://github.com/xregistry/spec/blob/4966096b16828f590ac3b3b8cb4c07515a796a88/core/spec.md#deprecated-attribute
[xRegistry matchversions]: https://github.com/xregistry/spec/blob/4966096b16828f590ac3b3b8cb4c07515a796a88/core/model.md#attributesstringmatchversions
[xRegistry version-ids]: https://github.com/xregistry/spec/blob/4966096b16828f590ac3b3b8cb4c07515a796a88/core/spec.md#version-ids
[xRegistry hasdocument]: https://github.com/xregistry/spec/blob/4966096b16828f590ac3b3b8cb4c07515a796a88/core/model.md#groupsstringresourcesstringhasdocument
[xRegistry xref]: https://github.com/xregistry/spec/blob/4966096b16828f590ac3b3b8cb4c07515a796a88/core/spec.md#xref-attribute
