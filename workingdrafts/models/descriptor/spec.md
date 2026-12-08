# Descriptor Registry Service - Version 1.0-rc4

<!-- words: descriptorgroup descriptorgroups descriptorgroupid -->
<!-- words: descriptorgroupsurl descriptorgroupscount descriptorid -->
<!-- words: descriptorsurl descriptorscount entityid entitytype -->
<!-- words: describedby matchversions -->
<!-- words: thingdescription thingdescriptiongroups thingdescriptions -->
<!-- words: usdasset usdassetgroups usdassets opcua standalone -->
<!-- words: opcuapublisherid opcuadatasetwriterid opcuadatasetwritername -->
<!-- words: UInt16 affordanceselector processData thingmodel -->
<!-- words: documenturl ETags OpenUSD -->
<!-- words: ECLASS IEC namespace opc ua -->

## Abstract

This specification defines a Descriptor Registry extension to the xRegistry
document format and API [specification][Core]. It exposes portable
Descriptor fields as native Resource Version metadata. The CloudEvents
[Descriptor Reference extension][Descriptor format] defines the portable
Descriptor document and its `endpoint` and `message` properties. The
[WoT profile], [OPC UA profile] and [OpenUSD profile] define their own
properties.
xRegistry adds Registry identity, writes, publication and Version management.

## Table of Contents

- [Abstract](#abstract)
- [Table of Contents](#table-of-contents)
- [1. Overview](#1-overview)
- [2. Notations and Terminology](#2-notations-and-terminology)
- [3. Descriptor Registry Model](#3-descriptor-registry-model)
- [4. Descriptor Registry](#4-descriptor-registry)
  - [4.1. Descriptor Groups](#41-descriptor-groups)
  - [4.2. Descriptor Resources](#42-descriptor-resources)
  - [4.3. Descriptor Properties](#43-descriptor-properties)
  - [4.4. `entityid` and `entitytype` Attributes](#44-entityid-and-entitytype-attributes)
  - [4.5. `identifiers` Attribute](#45-identifiers-attribute)
  - [4.6. Core Property Semantics](#46-core-property-semantics)
- [5. Retrieval and Publication](#5-retrieval-and-publication)
  - [5.1. Ordinary Retrieval](#51-ordinary-retrieval)
  - [5.2. Writes and Null Values](#52-writes-and-null-values)
  - [5.3. Publication and Identity Stability](#53-publication-and-identity-stability)
  - [5.4. Publication Within and Across Registries](#54-publication-within-and-across-registries)
- [6. Examples](#6-examples)
- [7. Validation and Failure Handling](#7-validation-and-failure-handling)
- [8. Security](#8-security)

## 1. Overview

A Descriptor holds properties used to describe an entity or interpret
messages. A property can link to a representation or carry information
directly. The extension that defines the property specifies its value
and any selection rules.

The CloudEvents Descriptor Reference extension defines the portable
document, which a server can expose without xRegistry. A Descriptor Registry
returns the portable properties alongside Core metadata in one JSON object.

An actor description identifies a participant independently of the roles the
participant takes in a conversation. One participant can publish Descriptors,
produce CloudEvents and consume them. A Processing Descriptor supplies
shared interpretation inputs. A description does not prove message delivery
or successful processing.

CloudEvents defines the `describedby` contract and Descriptor document.
Applicable profiles own property definitions, `source` and `subject`
interpretation, schema selection and native metadata conveyance. This
domain owns their native storage and Core operation semantics.

## 2. Notations and Terminology

The key words "MUST", "MUST NOT", "REQUIRED", "SHALL", "SHALL NOT", "SHOULD",
"SHOULD NOT", "RECOMMENDED", "MAY", and "OPTIONAL" are interpreted as
described in [RFC 2119](https://www.rfc-editor.org/rfc/rfc2119).

| Term | Meaning |
| --- | --- |
| Descriptor document | The JSON object defined by the [CloudEvents Descriptor Reference extension][Descriptor format]. |
| Descriptor Resource | A metadata-only `descriptor` Resource. Its default Version fields appear at its Resource URL. Unless qualified, “Descriptor” in Registry operations means a Descriptor Resource. |
| Publisher | A client that stores and publishes Descriptors and makes their REQUIRED representations available. |
| Producer | A participant that emits CloudEvents. |
| Consumer | A client that retrieves a Descriptor or uses its properties. |
| Processing Descriptor | The Descriptor document that supplies inputs for interpreting an event. When the Descriptor Reference extension is used, the event's `describedby` identifies that document. |
| Publication profile | The rules Producers and Consumers use for an event stream. These include rules defined by the applicable CloudEvents extensions and any choices agreed for the stream. They can select named objects in Descriptor properties or enable `source` matching under [Section 4.4](#44-entityid-and-entitytype-attributes). |

In pseudo-JSON, `?` denotes an OPTIONAL attribute, `*` permits zero or more
map entries, and `+` denotes one or more array items. Ellipses denote
omissions. Concrete `json` examples are valid JSON. Core's
[HTTP write rules][HTTP processing] apply to metadata writes.

## 3. Descriptor Registry Model

The extension model is [model.json](model.json). Its `modelversion` is `0.1`,
independent of the Registry's Core `specversion`.

```text
Registry
  descriptorgroups/{descriptorgroupid}
    descriptors/{descriptorid}
      meta
      versions/{versionid}
```

The following metadata specimen omits other Core attributes for brevity.
The Resource includes its default Version's portable fields.

```yaml
{
  "specversion": "<STRING>",
  "registryid": "<STRING>",
  "descriptorgroups": {
    "KEY": {
      "descriptorgroupid": "<STRING>",
      "descriptors": {
        "KEY": {
          "descriptorid": "<STRING>",
          "versionid": "<STRING>",
          "entityid": "<URI>", ?
          "entitytype": "<URI>", ?
          "identifiers": [ { "scheme": "<URI>", "value": "<STRING>" } + ], ?
          # Extension-owned properties appear at this level.
          "metaurl": "<URL>",
          "meta": { ... }, ?
          "versionsurl": "<URL>",
          "versionscount": <UINTEGER>,
          "versions": { ... } ?
        } *
      } ?
    } *
  } ?
}
```

The model sets Core's [`hasdocument` aspect][Core hasdocument] to `false`.
Ordinary Resource or Version retrieval returns metadata without requiring
`$details`. Core does not define a `documenturl` or domain-specific document
attributes for this Resource type.

## 4. Descriptor Registry

Groups, Resources, Versions and operations inherit their behavior from
[Core][Core]. Implementations MAY define Core-compatible metadata extensions.
Core-only properties describe the Registry entity. Consumers MUST NOT use
them to replace REQUIRED profile inputs.

### 4.1. Descriptor Groups

The Group Type is `descriptorgroup`, with collection name `descriptorgroups`.
Every Descriptor Resource MUST reside in a Descriptor Group.

Group organization is application-defined. Names such as `devices`,
`actors` and `streams` do not establish classifications. Consumers MUST NOT
infer property semantics, participant identity or permissions from Group or
Resource names.

### 4.2. Descriptor Resources

The Resource Type is `descriptor`, with collection name `descriptors`.
The model sets [`maxversions`][Core maxversions] to `0`, which declares no
numerical limit and does not guarantee retention. With
[`setversionid`][Core setversionid] set to `true`, a client MAY supply
`versionid` when creating a Version.

The Registry applies Core's [identifier rules][Core ID] to `descriptorid`
and `versionid`. A Resource URL selects the Resource's [default Version][Core
default Version]. Consumers requiring a fixed interpretation SHOULD use a
specific Version URL. A Producer MUST use a fixed Descriptor Version URL
when the event's `describedby` points to a Descriptor that supplies stream
metadata under the [OPC UA profile].

### 4.3. Descriptor Properties

The Version model uses `*` of type `any` for extension-owned properties.
They appear at the root beside `descriptorid`, `versionid`, `self`, `xid`
and other Registry metadata. The CloudEvents
[Descriptor Reference extension][Descriptor format] and the [WoT profile],
[OPC UA profile] and [OpenUSD profile] define the following values:

| Property | Value |
| --- | --- |
| `endpoint` | A string containing the absolute, fragment-free HTTP(S) URL of xRegistry Endpoint Group metadata. |
| `message` | A string containing the absolute, fragment-free HTTP(S) URL of an xRegistry Message Definition for the CloudEvent. |
| `opcua` | One object. |
| `thingdescription`, `thingmodel`, `usdasset` | An object whose members are named objects. |

Other extensions can define values of any JSON type, including scalars such
as `age: 18`. This model defines no wrapper or class discriminator.
Profiles determine which properties a Consumer needs and how to interpret
them. For example, `opcua` supplies one object rather than a map of named
objects.

Root extension attribute names MUST satisfy Core's [attribute and extension
rules][Core extensions] and MUST NOT collide with Registry attributes.
Core's [rules for values under `any`][Core attributes] apply. A Registry
can declare a concrete type for a property when needed for Core operations
without changing the shape defined by its extension. These constraints
do not apply to a standalone CloudEvents Descriptor.

### 4.4. `entityid` and `entitytype` Attributes

The Version's OPTIONAL `entityid` identifies the described entity, not the
Descriptor Resource. Its value MUST be a nonempty absolute [RFC 3986] URI
without a fragment. URNs are permitted. The Registry applies Core's
[`matchversions` check][Core matchversions] to the Version's `entityid`.
Before publication, the Publisher MUST verify that `entityid` is absent
from every retained Version of the Resource or is present with the same
decoded string in each. Do not normalize the string.

When a publication profile explicitly declares that `source`
identifies the described entity, the profile MUST identify which
Descriptor supplies the `entityid` for the comparison. This can be the
Descriptor selected by `describedby` or a separate Descriptor. The event's
`source` MUST match the designated Descriptor's `entityid` exactly. The
Producer and Consumer compare the decoded strings without normalization.
The event's `describedby` identifies the Processing Descriptor independently
of this comparison.

When checking the match, the Consumer MUST distinguish these outcomes:

| Condition | Result |
| --- | --- |
| The Consumer cannot retrieve the designated Descriptor. | Report that the comparison Descriptor is unavailable. |
| The Descriptor document or its `entityid` is invalid. | Report which Descriptor input is invalid. |
| The Consumer retrieves a valid Descriptor document, but `entityid` is absent. | Report that `entityid` is missing. |
| The CloudEvent's `source` is invalid. | Report that `source` is invalid. |
| Both inputs are valid but the decoded values differ. | Report a mismatch. |
| Both inputs are valid and the decoded values are identical. | The comparison succeeds. |

Only the last outcome is a match. The Consumer MUST NOT report a match
unless it has validated both inputs and compared their decoded values.
For an otherwise valid event, the publication profile determines whether
the Consumer continues processing after a failed comparison.

The Version's OPTIONAL `entitytype` describes the entity's type under an
applicable vocabulary. If `entitytype` is present, the same Version MUST
have a non-null `entityid`. `entitytype` MUST be a URI with a scheme. A
fragment MAY identify an ontology class. Publishers and Consumers MUST
compare the complete decoded string, including any fragment, without
normalization. `entitytype` does not select a Descriptor property.

Examples of entity identity include `https://assets.example/devices/pump7`
and `urn:example:asset:pump7`. Type examples include
`https://models.example/ontologies/devices.owl#Device` and
`https://models.example/classes/software-actor`.

To change or add an entity association, the Publisher MUST use a new
Descriptor Resource.
The Publisher MUST NOT repurpose a published Resource URL for another
entity, including after deletion. Updating the sole Version or every
retained Version together does not bypass this history rule.

### 4.5. `identifiers` Attribute

`identifiers` is OPTIONAL xRegistry metadata that lists identifiers other
systems assign to the entity named by `entityid`, such as a serial number,
a site asset tag or a device ID issued by a provisioning service. It
requires a non-null `entityid` in the same Version.

When present, `identifiers` MUST be a non-empty array. Each item MUST be an
object with exactly these two members:

| Member | Meaning |
| --- | --- |
| `scheme` | REQUIRED. An absolute URI that names the system or namespace that assigns `value` and defines its scope. |
| `value` | REQUIRED. The non-empty identifier assigned under `scheme`, as a string even when it contains only digits. |

Two items match only if their respective decoded `scheme` and `value`
strings match exactly. Publishers and Consumers MUST NOT normalize either
string, including by changing case or percent-encoding. Different JSON
escape spellings of the same decoded value do not make two items distinct.
An array MUST NOT contain two matching items.

Each item MUST identify the described entity itself. A class or dictionary
entry that can apply to many entities, such as an ECLASS or IEC Common Data
Dictionary class, is not an identifier. The entity's model and
`entitytype` describe its classes.

The Registry does not enforce uniqueness across Descriptors. Publishers
SHOULD NOT publish a matching item for different `entityid` values.
`identifiers` does not authenticate the entity or establish ownership.
A published Version keeps its `identifiers`; a change requires a new
Version (see [Section 5.3](#53-publication-and-identity-stability)).

### 4.6. Core Property Semantics

The Registry applies the [Core Version rules][Core Version] to
`epoch`, `createdat`, `modifiedat`, `ancestorid`, `self`, and `xid`.
It serializes these fields together with the Descriptor properties under
Core's metadata view rules.

Core `matchversions` compares retained Versions; it does not preserve deleted
history or implement publication retention. Epochs and ETags have different
roles: a Registry epoch does not validate remotely referenced content.

## 5. Retrieval and Publication

### 5.1. Ordinary Retrieval

A Consumer requests the selected Descriptor URL unchanged. For example:

```http
GET /descriptorgroups/streams/descriptors/pump7-telemetry/versions/1 HTTP/1.1
Host: registry.example
Accept: application/json
```

On success, the Registry returns one metadata object as `application/json`,
as shown in [Section 6](#6-examples). Before applying the publication
profile, the Consumer MUST check the response as described in
[Section 7](#7-validation-and-failure-handling). Consumers use linked URLs
as supplied, subject to retrieval policy. This domain defines no bundled
representation or bundle negotiation.

For catalog discovery on a server that supports the [HTTP `filter`
flag][HTTP filter], the following requests search the `devices` Group by the
Descriptor Version's `entityid`, an asset reference's `url`, and an item in
the Descriptor Version's `identifiers` array, respectively.

```http
GET /descriptorgroups/devices/descriptors?filter=entityid=urn%3Aexample%3Aasset%3Apump7 HTTP/1.1
Host: registry.example
Accept: application/json
```

```http
GET /descriptorgroups/devices/descriptors?filter=usdasset.*.url=https%3A%2F%2Fassets.example%2Fusdassetgroups%2Fline1%2Fusdassets%2Fpump7%2Fversions%2F2 HTTP/1.1
Host: registry.example
Accept: application/json
```

```http
GET /descriptorgroups/devices/descriptors?filter=identifiers%5B*%5D.value=PUMP-007 HTTP/1.1
Host: registry.example
Accept: application/json
```

These queries filter the default Version fields exposed in Resource metadata,
not the Meta entity at `/meta` or all retained Versions. With `1` as the
default Version of the `pump7` Descriptor Resource, all three requests
select that Resource. The URL filter matches `usdasset.geometry.url`.
The `*` in `usdasset.*.url` searches
across asset names, and `[*]` matches any array item. The responses contain
matching Descriptors, not the matched assets or identifier items.

The Core [`filter` flag][Core filter] compares strings, URIs and URLs
without regard to case. For equality and inequality filters, escape a
literal `*` as `\*` before URL encoding (`%5C%2A` in the request). The
Consumer MUST verify the decoded `entityid`, asset `url`, or identifier
pair exactly, without normalization. Filters combined with AND apply to the
whole Descriptor Resource, so `identifiers[*].scheme` and
`identifiers[*].value` can match different items. Before using a result,
the Consumer MUST verify that both strings match in one returned item.
No lookup establishes uniqueness, so do not select the
first result.
A linked URL is a retrieval location, not an entity identifier.

To search retained Versions, apply the filter to the Descriptor Resource's
`versionsurl`. To check a known Version, retrieve that Version and compare
the corresponding field in the Version metadata. Catalog lookups do not
replace the event's `describedby`.

### 5.2. Writes and Null Values

Publishers use Core metadata operations to create or update a Descriptor.
For an existing, unpublished Version, the following `PUT` replaces the
Version's mutable metadata with the supplied deployment attribute `age`,
subject to Core rules for omitted fields:

```http
PUT /descriptorgroups/devices/descriptors/pump8/versions/1 HTTP/1.1
Host: registry.example
Content-Type: application/json

{
  "descriptorid": "pump8",
  "versionid": "1",
  "age": 18
}
```

The Registry validates the request under [Core HTTP write rules][HTTP
processing]. A `POST` to a Descriptor Resource creates a Version. On `PATCH`
to a single Resource or Version, the Registry leaves omitted mutable
attributes unchanged, except where other Core rules apply. An explicit
`null` requests deletion, subject to Core's attribute rules. The Registry
replaces a supplied non-collection complex attribute as a whole; it does
not merge individual members. The extension defines the meaning and
validity of nested values.

### 5.3. Publication and Identity Stability

Once published for use, the Publisher MUST preserve a Version's
processing-significant properties and entity identity. Semantic changes
require a new Version. Making a description available to catalog readers
counts as publication for use, independently of whether an event has
carried its URL.

The Publisher MUST NOT reassign the published Resource URL, even after the
Registry prunes its Versions; see
[Section 4.4](#44-entityid-and-entitytype-attributes).

Publishers MUST keep REQUIRED linked representations stable and available
for the intended processing and replay period. A Version URL does not
independently guarantee retention, byte integrity or authorization.

A Resource URL can select a new default Version. Consumers SHOULD bound
cache freshness when using that alias. If a selected historical Version is
unavailable, Consumers MUST report that the Version could not be retrieved
and MUST NOT substitute the current Version.

### 5.4. Publication Within and Across Registries

Core root publication can include Descriptors and linked resources in one
request when the Registry supports the relevant Group types and operation.
An atomic Registry write does not establish that external URLs resolve or
that their targets satisfy the applicable profiles.

Across Registries, the Publisher MUST make REQUIRED representations
available and verify them before publishing the Descriptor for use. If the
Publisher cannot verify a REQUIRED representation, the Publisher MUST NOT
publish the Descriptor for use. This domain defines no cross-Registry
transaction.

## 6. Examples

The response to the Version GET in [Section 5.1](#51-ordinary-retrieval)
includes the following properties. Other Core metadata is omitted for
brevity. No Thing Description name is configured for this example. The WoT
Consumer uses the sole `thingdescription` object, `pump7`. The `opcua`
object supplies the publisher and writer identities.

```json
{
  "descriptorid": "pump7-telemetry",
  "versionid": "1",
  "self": "https://registry.example/descriptorgroups/streams/descriptors/pump7-telemetry/versions/1",
  "xid": "/descriptorgroups/streams/descriptors/pump7-telemetry/versions/1",
  "thingdescription": {
    "pump7": {
      "url": "https://devices.example/pump7/td.json",
      "affordanceselector": "/properties/processData"
    }
  },
  "opcua": {
    "opcuapublisherid": "UInt16:12",
    "opcuadatasetwriterid": 17
  }
}
```

## 7. Validation and Failure Handling

Before publishing, the Publisher MUST validate the Version metadata,
including the identity rules in Sections [4.4](#44-entityid-and-entitytype-attributes)
and [4.5](#45-identifiers-attribute). The Publisher MUST check the Descriptor
properties against applicable profile rules and JSON Schemas and verify
REQUIRED linked representations. These publication checks do not add
Registry write errors.

The Registry applies no updates when a write fails, as specified by the
[Core HTTP write rules][HTTP processing]. The Registry reports a malformed
value for a mutable attribute under those rules as
[`invalid_attribute`][Core invalid attribute], and a violation of the
model's `matchversions` rule as
[`mismatched_version_attribute`][Core mismatched version]. Registry errors
are distinct from Consumer interpretation results.

When an event uses a Processing Descriptor, the Consumer MUST check the
retrieval status, media type and Descriptor document shape, then validate
the properties and linked representations needed by the applicable
profiles. The Consumer
MUST report an unsuccessful retrieval separately from a retrieved but
invalid response. The Consumer MUST also distinguish an unavailable
REQUIRED linked input from one that is present but invalid. In either
case, the Consumer MUST NOT report successful interpretation. The
separate opt-in `source` comparison uses the outcomes in
[Section 4.4](#44-entityid-and-entitytype-attributes).

## 8. Security

Deployments define authentication and authorization policy for Registry
operations; Core does not define that policy.
Access to a Descriptor does not grant access to linked documents or
permission to invoke an operation. Entity identity and property names
do not establish authenticated origin or ownership.

Linked URLs and profile values are untrusted input. Before retrieving or
using a linked representation, Consumers MUST apply caller-specific
authorization, outbound request and content-validation policies.

When authorizing a Descriptor read, the Registry MUST account for the
complete response, including inline properties and Core metadata. Documents
and metadata can disclose participant identities, network locations and
operational information. Observations
and provenance retain their own evidence and disclosure rules; publishing
a description does not establish execution evidence.

[Core]: ../../../core/spec.md
[Core extensions]: ../../../core/spec.md#extensions
[Core attributes]: ../../../core/spec.md#attributes
[Core hasdocument]: ../../../core/model.md#groupsstringresourcesstringhasdocument
[Core maxversions]: ../../../core/model.md#groupsstringresourcesstringmaxversions
[Core setversionid]: ../../../core/model.md#groupsstringresourcesstringsetversionid
[Core ID]: ../../../core/spec.md#singularid-id-attribute
[Core default Version]: ../../../core/spec.md#default-version-of-a-resource
[Core matchversions]: ../../../core/model.md#attributesstringmatchversions
[Core Version]: ../../../core/spec.md#version-entity
[Core filter]: ../../../core/spec.md#filter-flag
[Core invalid attribute]: ../../../core/spec.md#invalid_attribute
[Core mismatched version]: ../../../core/spec.md#mismatched_version_attribute
[HTTP filter]: ../../../core/http.md#filter-flag
[HTTP processing]: ../../../core/http.md#creating-or-updating-entities
[RFC 3986]: https://www.rfc-editor.org/rfc/rfc3986
[Descriptor format]: https://github.com/cloudevents/spec/pull/1406
[WoT profile]: https://github.com/cloudevents/spec/pull/1420
[OPC UA profile]: https://github.com/cloudevents/spec/pull/1419
[OpenUSD profile]: https://github.com/cloudevents/spec/pull/1421
