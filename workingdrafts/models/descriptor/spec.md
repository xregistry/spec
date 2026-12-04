# Descriptor Registry Service - Version 1.0-rc4

<!-- words: descriptorgroup descriptorgroups descriptorgroupid -->
<!-- words: descriptorgroupsurl descriptorgroupscount descriptorid -->
<!-- words: descriptorsurl descriptorscount entityid entitytype -->
<!-- words: describedby matchversions -->
<!-- words: thingdescription thingdescriptiongroups thingdescriptions -->
<!-- words: usdasset usdassetgroups usdassets opcua standalone -->
<!-- words: opcuapublisherid opcuadatasetwriterid opcuadatasetwritername -->
<!-- words: UInt16 affordanceselector processData thingmodel -->
<!-- words: descriptorurl ETags OpenUSD -->
<!-- words: ECLASS IEC namespace opc ua -->

## Abstract

This specification defines a Descriptor Registry extension to the xRegistry
document format and API [specification][Core]. It exposes portable
Descriptor fields as native Resource Version metadata. The CloudEvents
[Descriptor Reference extension][Descriptor format] defines the portable
Descriptor document and `endpoint` property. The [WoT profile],
[OPC UA profile] and [OpenUSD profile] define their own properties.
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

The portable representation is defined by CloudEvents and can be served
without xRegistry. This domain maps those fields directly to native Version
metadata. An ordinary GET returns them together with Core bookkeeping;
there is no translation adapter or separate portable view.

An Actor description identifies a participant independently of its
conversation roles. Publisher, Producer and Consumer denote responsibilities
that a participant can combine. A Processing Descriptor supplies shared
interpretation inputs. It does not describe an observed execution: a
property or endpoint description establishes neither message delivery nor
successful processing.

CloudEvents owns the common `describedby` contract and failure boundary.
Applicable profiles own property definitions, `source` and `subject`
interpretation, schema selection and native metadata conveyance. This
domain owns their native storage and Core operation semantics.

## 2. Notations and Terminology

The key words "MUST", "MUST NOT", "REQUIRED", "SHALL", "SHALL NOT", "SHOULD",
"SHOULD NOT", "RECOMMENDED", "MAY", and "OPTIONAL" are interpreted as
described in [RFC 2119](https://www.rfc-editor.org/rfc/rfc2119).

| Term | Meaning |
| --- | --- |
| Descriptor | A metadata-only `descriptor` Resource. Its default Version fields appear at the Resource URL. |
| Publisher | A client that stores and publishes Descriptors and makes their REQUIRED representations available. |
| Consumer | A client that retrieves a Descriptor or uses its properties. |
| Processing Descriptor | A Descriptor selected by a message binding to supply processing inputs. |
| Publication profile | The rules that Producers and Consumers use for an event stream, as defined by the applicable CloudEvents extension. They select named objects in Descriptor properties and can declare that `source` identifies the described entity. |

In pseudo-JSON, `?` denotes an OPTIONAL attribute, `*` permits zero or more
map entries, and `+` denotes one or more array items. Ellipses denote
omissions. Concrete `json` examples are valid JSON. Core's extension
support, omission, validation and resource limits
apply to metadata writes.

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

`hasdocument` is `false`. Ordinary Resource or Version retrieval returns
metadata without `$details`. The Core document attributes `descriptor`,
`descriptorurl` and `descriptorbase64` are not defined for this Resource.

Generated schemas describe the native structure. They do not replace
validation against the applicable portable property definitions.

## 4. Descriptor Registry

Groups, Resources, Versions and operations inherit their behavior from
[Core][Core]. Implementations MAY define Core-compatible metadata extensions.
Core-only properties describe the Registry entity. Consumers MUST NOT use them to
replace REQUIRED profile inputs.

### 4.1. Descriptor Groups

The Group Type is `descriptorgroup`, with collection name `descriptorgroups`.
Every Descriptor Resource MUST reside in a Descriptor Group.

Group organization is application-defined. Names such as `devices`,
`actors` and `streams` do not establish classifications. Consumers MUST NOT
infer entry semantics, participant identity or permissions from Group or
Resource names.

### 4.2. Descriptor Resources

The Resource Type is `descriptor`, with collection name `descriptors`.
It permits unlimited Versions (`maxversions: 0`) and client-specified
Version IDs (`setversionid: true`).

`descriptorid` and `versionid` are Core IDs. Core validates their supplied
values and determines the addressed Version. A Resource URL selects its
default Version. Consumers
requiring a fixed interpretation SHOULD select a specific Version URL.

### 4.3. Descriptor Properties

The Version model uses `*` of type `any` for extension-owned properties.
They appear at the root beside `descriptorid`, `versionid`, `self`, `xid`
and other Registry metadata. The CloudEvents
[Descriptor Reference extension][Descriptor format] and the [WoT profile],
[OPC UA profile] and [OpenUSD profile] define the following values:

| Property | Value |
| --- | --- |
| `endpoint` | A string containing the absolute HTTP(S) URL of xRegistry Endpoint Group metadata. |
| `opcua` | One object. |
| `thingdescription`, `thingmodel`, `usdasset` | An object whose members are named objects. |

Other extensions can define values of any JSON type, including scalars such
as `age: 18`. This model defines no wrapper or class discriminator.
Profiles determine which properties a Consumer needs and how to interpret
them. For example, `opcua` supplies one object rather than a map of named
objects.

Root extension attribute names MUST satisfy Core's [attribute and extension
rules][Core extensions] and MUST NOT collide with Registry attributes.
Core's rules for values under `any` still apply. A Registry can declare a
concrete type for a property when needed for Core operations, without
changing the shape defined by its extension. These Registry constraints
do not apply to a standalone CloudEvents Descriptor.

### 4.4. `entityid` and `entitytype` Attributes

`entityid` is OPTIONAL and identifies the described entity, independently
of Core `descriptorid`. Its value MUST be a nonempty RFC 3986 URI with a
scheme and no fragment. Comparison MUST be exact, without normalization.
URNs are permitted. The model declares scalar `entityid` with
`matchversions: true`; its presence and value MUST agree across retained
Versions.

When a CloudEvents publication profile explicitly declares that `source`
identifies the described entity, the event's `source` MUST match the
`entityid` in that entity's description exactly, without normalization.
The event's `describedby`, not `source`, selects the description used for
the event. This profile rule does not change Core behavior or require the
Processing Descriptor to carry `entityid`.

`entitytype` is OPTIONAL xRegistry metadata describing the entity's type
under an applicable vocabulary. It requires a non-null `entityid` and a
URI with a scheme. A fragment MAY identify an ontology class. Its comparison
MUST be exact. It does not select a property.

Examples of entity identity include `https://assets.example/devices/pump7`
and `urn:example:asset:pump7`. Type examples include
`https://models.example/ontologies/devices.owl#Device` and
`https://models.example/classes/software-actor`.

Changing or adding an entity association requires a new Descriptor Resource.
The Publisher MUST NOT repurpose a published Resource URL for another
entity, including after deletion. Updating the sole Version or every
retained Version together does not bypass this history rule.

### 4.5. `identifiers` Attribute

`identifiers` is OPTIONAL xRegistry metadata that lists identifiers other
systems assign to the entity named by `entityid`, such as a serial number,
a site asset tag or a device ID issued by a provisioning service. It
requires a non-null `entityid`.

When present, `identifiers` MUST be a non-empty array. Each item MUST be an
object with exactly these two members:

| Member | Meaning |
| --- | --- |
| `scheme` | REQUIRED. An absolute URI that names the system or namespace that assigns `value` and defines its scope. |
| `value` | REQUIRED. The non-empty identifier assigned under `scheme`, as a string even when it contains only digits. |

Two items match only if both `scheme` and `value` match exactly.
Publishers and Consumers MUST NOT normalize either string, including by
changing case or percent-encoding. An array MUST NOT contain two matching
items.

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

Core `epoch`, `createdat`, `modifiedat`, `ancestorid`, `self`, `xid`,
default-Version selection and other bookkeeping describe the Registry
entity. They follow Core unchanged and MAY accompany the portable fields.
An ordinary Version response needs no conversion to expose those fields.

Core `matchversions` compares retained Versions; it does not preserve deleted
history or implement publication retention. Epochs and ETags have different
roles: a Registry epoch does not validate remotely referenced content.

## 5. Retrieval and Publication

### 5.1. Ordinary Retrieval

A Consumer requests the selected Descriptor URL unchanged:

```http
GET /descriptorgroups/streams/descriptors/pump7-telemetry/versions/1 HTTP/1.1
Host: registry.example
Accept: application/json
```

The response contains one native metadata object as `application/json`.
The Consumer MUST check status, media type and shape, then apply the
profiles needed for its operation. Consumers use linked URLs as supplied,
subject to retrieval policy. This domain defines no bundled representation
or bundle negotiation.

For catalog discovery on a server that supports the [HTTP `filter`
flag][HTTP filter], the following requests search the `devices` Group in
the [sample](samples/descriptor.json) by `entityid`, by asset `url`, and
by an identifier from another system, respectively.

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
GET /descriptorgroups/devices/descriptors?filter=identifiers[*].value=PUMP-007 HTTP/1.1
Host: registry.example
Accept: application/json
```

These queries filter the default Version fields exposed in Resource metadata,
not the `/meta` entity or all retained Versions. With the sample's Version `1`
as the default, all three responses include the `pump7` Descriptor. The URL
filter matches `usdasset.geometry.url`. The `*` in `usdasset.*.url` searches
across asset names, and `[*]` matches any array item. The responses contain
matching Descriptors, not the matched assets or identifier items.

Core filters compare strings, URIs and URLs without regard to case and support
`*` wildcards in filter values. For a literal `*` in a value, escape it as `\*`
before URL encoding (`%5C%2A` in the request). Compare each returned
`entityid`, asset `url`, or identifier pair to the sought value exactly,
without normalization. Filters combined with AND apply to the whole
Descriptor, so `identifiers[*].scheme` and `identifiers[*].value` can match
different items. Before using a result, verify that both strings match in
one returned item. No lookup establishes uniqueness, so do not select the
first result.
A linked URL is a retrieval location, not an entity identifier.

To search retained Versions of a known Descriptor, apply the filter to its
`versionsurl`. To check a specific Version, use that Version's URL and
verify the value there. Neither lookup replaces the event's `describedby`.

### 5.2. Writes and Null Values

Publishers use ordinary Core metadata operations to create or update a
Descriptor. This separate example stores a scalar defined by a deployment
extension:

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

Core validates IDs and types and applies
[HTTP metadata write semantics][HTTP processing]. PUT and POST replace
specified entities; PATCH updates explicitly supplied attributes. A supplied
complex attribute replaces its previous value under Core's rules; PATCH does
not recursively merge its members. At the root, `null` follows Core deletion
or reset semantics. The applicable extension defines the meaning and validity
of nested values. Core write semantics do not apply to standalone Descriptors.

### 5.3. Publication and Identity Stability

Once published for use, the Publisher MUST preserve a Version's
processing-significant properties and entity identity. Semantic changes
require a new Version. Making a description available to catalog readers
counts as publication for use, independently of whether an event has
carried its URL.

Publisher permissions and retained history enforce the no-reassignment
rule in [Section 4.4](#44-entityid-and-entitytype-attributes), including cases
that retained-Version comparison cannot detect. Core bookkeeping retains
its Core behavior.

Publishers MUST keep REQUIRED linked representations stable and available
for the intended processing and replay period. A Version URL does not
independently guarantee retention, byte integrity or authorization.

A Resource URL can select a new default Version. Consumers SHOULD bound
cache freshness when using that alias. If a selected historical Version is
unavailable, Consumers MUST report the missing input and MUST NOT silently
substitute the current Version.

### 5.4. Publication Within and Across Registries

Core root publication can include Descriptors and linked resources in one
request when the Registry supports the relevant Group types and operation.
The [sample](samples/descriptor.json) contains ordinary Core create/update
inputs. Atomic write processing does not prove that external URLs
resolve or satisfy their declared profiles.

Across Registries, the Publisher MUST make REQUIRED representations
available and verify them before publishing the Descriptor for use.
A failed prerequisite stops publication for use. This domain adds no
cross-registry transaction or runtime admission service.

## 6. Examples

The response to the Version GET in [Section 5.1](#51-ordinary-retrieval)
includes the following properties. Other Core metadata is omitted for
brevity. The CloudEvents publication profile selects the `pump7` Thing
Description and reads the inline writer identity.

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

The [sample](samples/descriptor.json) is a Core write input. It contains the
same telemetry properties and separate descriptions for an asset and an actor.

## 7. Validation and Failure Handling

Before publication for use, Publishers MUST validate native metadata and
check conformance to the applicable profiles, including any profile JSON
Schemas and REQUIRED dependencies. Core model validation alone does not
establish all profile requirements.

Consumers MUST validate the applicable portable properties before
interpretation. Consumers MUST report invalid or unavailable REQUIRED
inputs and MUST NOT report successful interpretation in that case.

Core HTTP errors, conditional writes and extension handling retain their
Core definitions. The generic model permits extension properties under `*`
without enforcing their profile semantics. This domain adds no
Core error codes, attribute types or profile-specific selection rules.

## 8. Security

Deployments authenticate and authorize Registry operations under Core.
Access to a Descriptor does not grant access to linked documents or
permission to invoke an operation. Entity identity and property names
do not establish authenticated origin or ownership.

Linked URLs and profile values are untrusted input. Before retrieving or
using a linked representation, Consumers MUST apply caller-specific
authorization, outbound request and content-validation policies.

Access controls MUST account for the entire response, including inline
properties and Core metadata. Documents and metadata can disclose participant
identities, network locations and operational information. Observations
and provenance retain their own evidence and disclosure rules; publishing
a description does not establish execution evidence.

[Core]: ../../../core/spec.md
[Core extensions]: ../../../core/spec.md#extensions
[HTTP filter]: ../../../core/http.md#filter-flag
[HTTP processing]: ../../../core/http.md#creating-or-updating-entities
[Descriptor format]: https://github.com/cloudevents/spec/pull/1406
[WoT profile]: https://github.com/cloudevents/spec/pull/1420
[OPC UA profile]: https://github.com/cloudevents/spec/pull/1419
[OpenUSD profile]: https://github.com/cloudevents/spec/pull/1421
