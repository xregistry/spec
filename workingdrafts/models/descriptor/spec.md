# Descriptor Registry Service - Version 1.0-rc4

<!-- words: descriptorgroup descriptorgroups descriptorgroupid -->
<!-- words: descriptorgroupsurl descriptorgroupscount descriptorid -->
<!-- words: descriptorsurl descriptorscount entityid entitytype -->
<!-- words: describedby matchversions -->
<!-- words: thingdescription thingdescriptiongroups thingdescriptions -->
<!-- words: usdasset usdassetgroups usdassets opcua -->
<!-- words: opcuapublisherid opcuadatasetwriterid opcuadatasetwritername -->
<!-- words: UInt16 affordanceselector processData thingmodel -->
<!-- words: OpenUSD -->
<!-- words: opc ua -->

## Abstract

This specification defines a Descriptor Registry extension to the xRegistry
document format and API [specification][Core]. It exposes portable
Descriptor fields as native Resource Version metadata. The CloudEvents
[Descriptor Reference extension][Descriptor format] defines the portable
Descriptor document and its `endpoint` and `message` properties. The
[WoT extension], [OPC UA extension] and [OpenUSD extension] define their own
properties.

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
- [5. Retrieval and Publication](#5-retrieval-and-publication)
  - [5.1. Ordinary Retrieval](#51-ordinary-retrieval)
  - [5.2. Writes](#52-writes)
  - [5.3. Publication and Identity Stability](#53-publication-and-identity-stability)
  - [5.4. Publishing Descriptors and Linked Resources](#54-publishing-descriptors-and-linked-resources)
- [6. Examples](#6-examples)
- [7. Validation and Failure Handling](#7-validation-and-failure-handling)
- [8. Security](#8-security)

## 1. Overview

A Descriptor holds properties used to describe an entity or interpret
messages. A property can reference other resources by URL or carry
information inline. The extension that defines the property specifies its
value and any selection rules.

The CloudEvents Descriptor Reference extension defines the portable
document, which a server can expose without xRegistry. A Descriptor Registry
returns the portable properties alongside Core metadata in one JSON object.

An actor description identifies a participant independently of the roles the
participant takes in a conversation. One participant can publish Descriptors,
produce CloudEvents and consume them. A Descriptor document can also supply
shared inputs for interpreting events.

CloudEvents defines the `describedby` contract and Descriptor document.
Other CloudEvents or xRegistry extensions can define Descriptor properties
and rules for interpreting `source` and `subject`, selecting schemas and
conveying domain metadata through Descriptor properties. This specification
maps Descriptor properties to Registry metadata and operations.

## 2. Notations and Terminology

The key words "MUST", "MUST NOT", "REQUIRED", "SHALL", "SHALL NOT", "SHOULD",
"SHOULD NOT", "RECOMMENDED", "MAY", and "OPTIONAL" are interpreted as
described in [RFC 2119](https://www.rfc-editor.org/rfc/rfc2119).

| Term | Meaning |
| --- | --- |
| Descriptor document | The JSON object defined by the [CloudEvents Descriptor Reference extension][Descriptor format]. |
| Descriptor Resource | A metadata-only `descriptor` Resource. Its [default Version][Core default Version] fields appear at its Resource URL. Unless qualified, “Descriptor” in Registry operations means a Descriptor Resource. |
| Publisher | A client that stores and publishes Descriptors and makes their REQUIRED representations available. |
| Producer | A participant that emits CloudEvents. |
| Consumer | A client that retrieves a Descriptor or uses its properties. |
| Event stream rules | The rules Producers and Consumers use for an event stream, including rules defined by applicable extensions and choices agreed for the stream. These rules can select named objects in Descriptor properties or enable `source` matching under [Section 4.4](#44-entityid-and-entitytype-attributes). |

In pseudo-JSON, `?` denotes an OPTIONAL attribute and `*` permits zero or more
map entries. Ellipses denote omissions. Concrete `json` examples are valid
JSON.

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

## 4. Descriptor Registry

Descriptor Groups, Resources and [Versions][Core Version] follow [Core][Core].
Core properties describe the Registry entity. Consumers MUST NOT
substitute Core metadata for a REQUIRED extension input.

### 4.1. Descriptor Groups

The Group Type is `descriptorgroup`, with collection name `descriptorgroups`.
Every Descriptor Resource MUST reside in a Descriptor Group.

Applications can organize Descriptors into Groups such as `devices`,
`actors` and `streams`. Consumers MUST NOT infer property semantics,
participant identity or permissions from Group or Resource names.

### 4.2. Descriptor Resources

The Resource Type is `descriptor`, with collection name `descriptors`.
The model sets [`maxversions`][Core maxversions] to `0` and
[`setversionid`][Core setversionid] to `true`.

The Registry applies Core's [identifier rules][Core ID] to `descriptorid`
and `versionid`. Consumers requiring a fixed interpretation SHOULD use a
specific Version URL. A Producer MUST use a fixed Descriptor Version URL
when the event's `describedby` points to a Descriptor that supplies stream
metadata under the [OPC UA extension].

### 4.3. Descriptor Properties

The Version model uses `*` of type `any` for extension-owned properties.
They appear at the root beside `descriptorid`, `versionid`, `self`, `xid`
and other Registry metadata. The CloudEvents
[Descriptor Reference extension][Descriptor format] and the [WoT extension],
[OPC UA extension] and [OpenUSD extension] define the following values:

| Property | Value |
| --- | --- |
| `endpoint` | A string containing the absolute, fragment-free HTTP(S) URL of xRegistry Endpoint Group metadata. |
| `message` | A string containing the absolute, fragment-free HTTP(S) URL of an xRegistry Message Definition for the CloudEvent. |
| `opcua` | One object. |
| `thingdescription`, `thingmodel`, `usdasset` | An object whose members are named objects. |

Other extensions can define values of any JSON type, including scalars such
as `age: 18`.
Applicable extensions define how Consumers interpret their properties.
For example, `opcua` supplies one object rather than a map of named objects.

Core's [attribute and extension rules][Core attributes] apply. A Registry
can declare a concrete type for a property when needed for Core operations
without changing the shape defined by its extension.

### 4.4. `entityid` and `entitytype` Attributes

The Version's OPTIONAL `entityid` identifies the described entity.
Its value MUST be a nonempty absolute [RFC 3986] URI
without a fragment. URNs are permitted. The Registry applies Core's
[`matchversions` check][Core matchversions] to the Version's `entityid`.
Before publication, the Publisher MUST verify that `entityid` is absent
from every retained Version of the Resource or is present with the same
decoded string in each. The Publisher MUST NOT normalize the string
before comparison.

When the event stream rules explicitly declare that `source` identifies the
described entity, those rules MUST identify which Descriptor supplies
`entityid` for the comparison. This can be the Descriptor selected by
`describedby` or a separate Descriptor. The event's
`source` MUST match the designated Descriptor's `entityid` exactly. The
Producer and Consumer compare the decoded strings without normalization.
The event's `describedby` identifies the Descriptor document used to
interpret the event, independently of this comparison.

For diagnostics (informative), a Consumer can distinguish an unavailable
or invalid Descriptor, a missing or invalid `entityid`, or an invalid
`source` from a mismatch between two valid values. Diagnostic reporting
and whether processing continues are matters for the applicable extension
or the Consumer.

The Version's OPTIONAL `entitytype` describes the entity's type under an
applicable vocabulary. If `entitytype` is present, the same Version MUST
have a non-null `entityid`. `entitytype` MUST be a URI with a scheme. A
fragment MAY identify an ontology class. Publishers and Consumers MUST
compare the complete decoded string, including any fragment, without
normalization.

Examples of entity identity include `https://assets.example/devices/pump7`
and `urn:example:asset:pump7`. Type examples include
`https://models.example/ontologies/devices.owl#Device` and
`https://models.example/classes/software-actor`.

To change or add an entity association, the Publisher MUST publish a new
Descriptor Resource.
The Publisher MUST NOT repurpose a published Resource URL for another
entity, including after deletion. Updating the sole Version or every
retained Version together does not bypass this history rule.

## 5. Retrieval and Publication

### 5.1. Ordinary Retrieval

A Consumer requests the selected Descriptor URL unchanged. For example:

```http
GET /descriptorgroups/streams/descriptors/pump7-telemetry/versions/1 HTTP/1.1
Host: registry.example
Accept: application/json
```

On success, the Registry returns one metadata object as `application/json`,
as shown in [Section 6](#6-examples). Before applying the event stream
rules, the Consumer MUST check the response as described in
[Section 7](#7-validation-and-failure-handling). Consumers use linked URLs
as supplied, subject to retrieval policy.

For catalog discovery on a server that supports the [HTTP `filter`
flag][HTTP filter], the following requests search the `devices` Group by the
default Version's `entityid` and by an asset reference's `url`, respectively.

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

These queries filter the default Version fields exposed in Resource
metadata. With `1` as the default Version of the `pump7` Descriptor
Resource, both responses include that Resource. The URL filter matches
`usdasset.geometry.url`. The `*` in `usdasset.*.url` searches across asset
names.

Core defines [filter comparisons and wildcard escaping][Core filter].
The Consumer MUST verify the decoded `entityid` or asset `url` exactly,
without normalization. The Consumer MUST NOT treat the first result as a
unique match based solely on its position in the response.
A linked URL is a retrieval location, not an entity identifier.

If the Registry supports the `filter` flag, a Consumer MAY apply the
filter to the Descriptor Resource's `versionsurl` to search retained
Versions. A Consumer that already knows the Version MAY retrieve it
directly and compare the corresponding field in the Version metadata.
Catalog lookups do not replace the event's `describedby`.

### 5.2. Writes

Publishers create or update a Descriptor under the
[Core HTTP write rules][HTTP processing]. The Registry reports failures
under [Core HTTP error processing][HTTP errors].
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

The extension defines the meaning and validity of nested values.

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
for the intended processing and replay period. The Registry's Version
retention follows Core's [`maxversions` rules][Core maxversions].

Consumers SHOULD bound cache freshness when using a Descriptor Resource
URL. If a selected historical Version is unavailable, Consumers MUST
report that the Version could not be retrieved and MUST NOT substitute
the current Version.

### 5.4. Publishing Descriptors and Linked Resources

When publishing the Descriptor and its linked Resources in the same
Registry, the Publisher MAY include them in one [Core root request][HTTP root
publication] if the Registry supports the relevant Group types and operation.
The Publisher verifies REQUIRED linked representations separately from
the Registry write, as described in [Section 7](#7-validation-and-failure-handling).

If the Descriptor links to Resources in other Registries, the Publisher
MUST make the REQUIRED representations available and verify them before
publishing the Descriptor for use. If the Publisher cannot verify a
REQUIRED representation, the Publisher MUST NOT publish the Descriptor
for use. Each Registry processes writes independently.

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
including the [identity rules](#44-entityid-and-entitytype-attributes).
The Publisher MUST check the Descriptor properties against the applicable
extension rules and JSON Schemas and verify REQUIRED linked representations.

When a Consumer uses a Descriptor document to interpret an event, the
Consumer MUST check the retrieval status, media type and document shape,
then validate the properties and linked representations needed by the
applicable extensions. The Consumer MUST report an unsuccessful retrieval
separately from a retrieved but invalid response. The Consumer MUST also
distinguish an unavailable REQUIRED linked input from one that is present
but invalid. In either case, the Consumer MUST NOT report successful
interpretation. The opt-in `source` comparison is defined separately in
[Section 4.4](#44-entityid-and-entitytype-attributes).

## 8. Security

Deployments define authentication and authorization policy for Registry
operations.
Access to a Descriptor does not grant access to linked documents or
permission to invoke an operation. Entity identity and property names
do not establish authenticated origin or ownership.

Linked URLs and Descriptor property values are untrusted input. Before
retrieving or using a linked representation, Consumers MUST apply caller-specific
authorization, outbound request and content-validation policies.

When authorizing a Descriptor read, the Registry MUST account for the
complete response, including inline properties and Core metadata. Documents
and metadata can disclose participant identities, network locations and
operational information.

[Core]: ../../../core/spec.md
[Core attributes]: ../../../core/spec.md#attributes-and-extensions
[Core hasdocument]: ../../../core/model.md#groupsstringresourcesstringhasdocument
[Core maxversions]: ../../../core/model.md#groupsstringresourcesstringmaxversions
[Core setversionid]: ../../../core/model.md#groupsstringresourcesstringsetversionid
[Core ID]: ../../../core/spec.md#singularid-id-attribute
[Core default Version]: ../../../core/spec.md#default-version-of-a-resource
[Core matchversions]: ../../../core/model.md#attributesstringmatchversions
[Core Version]: ../../../core/spec.md#version-entity
[Core filter]: ../../../core/spec.md#filter-flag
[HTTP filter]: ../../../core/http.md#filter-flag
[HTTP processing]: ../../../core/http.md#creating-or-updating-entities
[HTTP errors]: ../../../core/http.md#error-processing
[HTTP root publication]: ../../../core/http.md#post-
[RFC 3986]: https://www.rfc-editor.org/rfc/rfc3986
[Descriptor format]: https://github.com/cloudevents/spec/pull/1406
[WoT extension]: https://github.com/cloudevents/spec/pull/1420
[OPC UA extension]: https://github.com/cloudevents/spec/pull/1419
[OpenUSD extension]: https://github.com/cloudevents/spec/pull/1421
