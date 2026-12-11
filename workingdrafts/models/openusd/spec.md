# OpenUSD Artifact Registry Service - Version 1.0-rc4

<!-- words: OpenUSD usd usda usdc usdz usdi AOUSD MaterialX mtlx OpenVDB -->
<!-- words: Alembic Omniverse prim prims sublayer sublayers subLayers -->
<!-- words: payload payloads referenced resolver resolvers usdasset retargeting -->
<!-- words: usdassets usdassetid usdasseturl usdassetbase64 usdassetsurl -->
<!-- words: usdassetscount usdassetbase usdassetgroup usdassetgroups -->
<!-- words: usdassetgroupid usdassetgroupsurl usdassetgroupscount -->
<!-- words: usdschemaplugingroup usdschemaplugingroups -->
<!-- words: usdschemaplugingroupid usdschemaplugingroupsurl -->
<!-- words: usdschemaplugingroupscount assetidentifier assetkind dependson -->
<!-- words: digestalg rootlayer plugInfo generatedSchema materialx codeless -->
<!-- words: plugin plugins schemas hasdocument formatvalidated -->
<!-- words: compatibilityvalidated formatvalidatedreason -->
<!-- words: compatibilityvalidatedreason fabrikam contoso pumps robotics -->
<!-- words: plant turbine addressspace assetcontainergroups disambiguator -->
<!-- words: federatable interoperate opc schemaplugin schemaplugingroups ua -->
<!-- words: subpaths unversioned userinfo documenturl namespace utils -->

## Abstract

This specification extends the xRegistry document format and API
[specification][xRegistry Core] with an OpenUSD Artifact Registry. The
registry stores, manages, discovers, and federates [OpenUSD][OpenUSD]
(Universal Scene Description) artifacts. These include layers, packages,
textures, MaterialX documents, volumes, and schema plugins used to compose and
render a scene. OpenUSD calls the composed scene a *stage*.

## Table of Contents

- [OpenUSD Artifact Registry Service - Version 1.0-rc4](#openusd-artifact-registry-service---version-10-rc4)
  - [Abstract](#abstract)
  - [Table of Contents](#table-of-contents)
  - [1. Overview](#1-overview)
    - [1.1. Artifacts and Asset Containers](#11-artifacts-and-asset-containers)
    - [1.2. Relationship to Other xRegistry Specs](#12-relationship-to-other-xregistry-specs)
    - [1.3. Versioning](#13-versioning)
    - [1.4. Document Store](#14-document-store)
  - [2. Notations and Terminology](#2-notations-and-terminology)
    - [2.1. Notational Conventions](#21-notational-conventions)
    - [2.2. Terminology](#22-terminology)
      - [2.2.1. USD Asset](#221-usd-asset)
      - [2.2.2. Asset Identifier](#222-asset-identifier)
      - [2.2.3. Schema Plugin](#223-schema-plugin)
      - [2.2.4. Consumer and Producer](#224-consumer-and-producer)
    - [2.3. Asset Container Group](#23-asset-container-group)
    - [2.4. Schema Plugin Group](#24-schema-plugin-group)
  - [3. OpenUSD Registry Model](#3-openusd-registry-model)
  - [4. OpenUSD Registry](#4-openusd-registry)
    - [4.1. Asset Container Groups](#41-asset-container-groups)
    - [4.2. USD Asset Resources](#42-usd-asset-resources)
    - [4.3. Schema Plugin Groups](#43-schema-plugin-groups)
    - [4.4. Schema Plugin Resources](#44-schema-plugin-resources)
    - [4.5. Formats](#45-formats)
      - [4.5.1. USD Layer](#451-usd-layer)
      - [4.5.2. USD Package](#452-usd-package)
      - [4.5.3. MaterialX Document](#453-materialx-document)
      - [4.5.4. USD Plugin Manifest](#454-usd-plugin-manifest)
      - [4.5.5. USD Generated Schema](#455-usd-generated-schema)
      - [4.5.6. Opaque](#456-opaque)
  - [5. Relationships and Cross-References](#5-relationships-and-cross-references)
    - [5.1. Asset Identifiers and `xid`s](#51-asset-identifiers-and-xids)
      - [5.1.1. The Symbolic Identifier Construction](#511-the-symbolic-identifier-construction)
    - [5.2. The Dependency Closure](#52-the-dependency-closure)
    - [5.3. Federation](#53-federation)
    - [5.4. Asset Resolution](#54-asset-resolution)
    - [5.5. OpenUSD Registry to Schema Registry](#55-openusd-registry-to-schema-registry)
    - [5.6. OpenUSD Registry to Endpoint Registry](#56-openusd-registry-to-endpoint-registry)
  - [6. Security](#6-security)

## 1. Overview

An OpenUSD Artifact Registry is a repository for the artifacts that make up an
[OpenUSD][OpenUSD] scene:

- Layers (`.usda`, `.usdc`, `.usd`),
- Packages (`.usdz`),
- The textures, MaterialX documents, and volumes those layers reference,
- The schema plugins that define vendor-specific types of scene elements,
  called *prims* in OpenUSD.

USD does not prescribe where assets are stored. A layer refers to another
asset by writing an asset identifier between `@` characters, for example
`@./pump.usda@`. An asset resolver turns that string into retrievable bytes.
Deployments can store those bytes in a file share, an object store, a
version-control checkout, or a vendor asset service.

This specification defines a common description of asset dependencies,
integrity, and revisions across those locations. A Consumer can discover the
artifacts that make up a scene, verify that their bytes match what the Producer
intended, and identify each revision and its predecessors. A Registry can
also identify another Registry that hosts an artifact, such as a texture it
does not host itself.

The Registry exposes artifact bytes at document URLs. A USD asset resolver
that supports a document URL can retrieve its bytes directly. To resolve
authored names against a Registry without changing the scene, use a resolver
plugin with the appropriate container context. See
[Section 5.4](#54-asset-resolution).

### 1.1. Artifacts and Asset Containers

A USD artifact is a single retrievable document, such as a layer, package,
texture, MaterialX document, or plugin manifest.

A stage is opened against one root layer. That layer references other layers
through composition arcs: sublayers, references, and payloads. Those layers
in turn reference textures and materials. The transitive set of artifacts is
the dependency closure. If a member is missing, a Consumer cannot compose the
scene correctly: USD can fail to open the layer or compose the scene without
some of the authored scene data.

An asset container groups a root layer with everything reachable from it in a
named collection. It is the unit a Producer curates, a Consumer retrieves, and
an authorization policy protects.

### 1.2. Relationship to Other xRegistry Specs

An OpenUSD Artifact Registry is complementary to the xRegistry
[Schema][xRegistry Schema] and [Endpoint][xRegistry Endpoint] registries:

- A schema plugin's generated schema declares USD prim types. Where those
  types are also described in an xRegistry Schema Registry, the two MAY be
  cross-referenced. See [Section 5.5](#55-openusd-registry-to-schema-registry).
- A scene whose attributes are driven by live data has that data delivered by
  some endpoint, which MAY be managed by an xRegistry Endpoint Registry. See
  [Section 5.6](#56-openusd-registry-to-endpoint-registry).

These cross-references are informative. An implementation MAY validate them,
but this specification does not require every reference to resolve. This
specification defines no separate mapping to the [Message][xRegistry Message]
registry.

An externally defined OPC Unified Architecture (OPC UA) projection represents
the same model in an OPC UA AddressSpace and retrieves each artifact through
the OPC UA file-transfer interface. This specification is its wire-format
peer. Both projections use the
[identifier rules in Section 5.1](#51-asset-identifiers-and-xids).
A Consumer can reuse collection names, attribute names, and model
identifiers across projections. The Consumer uses the selected binding's
access context and document retrieval mechanism. This specification does
not depend on the OPC UA projection.

### 1.3. Versioning

A USD layer has no intrinsic version member: nothing in a `.usda` file states
which revision it is. The document supplies no value for an implementation
to reflect into [`versionid`][xRegistry version-ids]. The
xRegistry Core rules for Version-ID assignment, `ancestorid` lineage, and
default-Version selection apply unchanged.

An asset identifier identifies a Resource rather than a Version. All Versions
of one `usdasset` share one `assetidentifier` and one `usdassetid`; their
`versionid` values distinguish revisions. When a Producer publishes a new
Version, an authored `@...@` reference continues to identify the same
Resource. Version selection follows the Core rules described below.

A `usdassetid` MUST NOT be derived from the artifact's bytes. Such an id would
change with each revision and create a separate Resource for each Version of
one logical artifact.

The `digest` ([Section 4.2](#42-usd-asset-resources)) records a Version's
content hash. The candidate Resource ID and its only collision fallback
derive from the Version-invariant `assetidentifier`, not the artifact bytes.
[Section 5.1.1](#511-the-symbolic-identifier-construction) defines both IDs.

The assigned id reflects the sibling reservations at first publication and
remains stable thereafter
([Section 5.1.1](#511-the-symbolic-identifier-construction)).

A Consumer that does not select a Version explicitly MUST receive the
Resource's [default Version][xRegistry default version]. An `xid` that
addresses a specific Version MUST NOT be used as an asset identifier.

A Producer that publishes a change incompatible with the Resource's
[`compatibility`][xRegistry compatibility] policy MUST publish it as a new
Resource, not as a new Version of the existing Resource. When Core requires
the Registry to validate that policy, it rejects a violating write with
[`compatibility_violation`][xRegistry compatibility violation]; it does not
create a replacement Resource. The new Resource MUST satisfy the
identifier assignment rules: it cannot bind the same `assetidentifier` in
the same Group while the existing binding remains.

For example, a Producer can keep `pump.usda` in a Group and publish an
incompatible layer as a separate Resource with the authored identifier
`pump-v2.usda`. A Consumer whose layer still refers to `@pump.usda@` selects
the original Resource. A layer that adopts the successor refers to
`@pump-v2.usda@`. The new layer can introduce dependencies absent from the
previous layer's closure.

### 1.4. Document Store

The OpenUSD Artifact Registry is a document store: the `usdassets` Resources
are defined with the Core [`hasdocument` model property][xRegistry hasdocument]
set to `true`. Core distinguishes the Resource's metadata from its
domain-specific document in
[Resource Metadata vs Resource Document][xRegistry resource metadata and
document].

A GET against the Version's document URL, without `$details`,
returns the artifact bytes. A [`self`][xRegistry self] URL ending in
`$details` identifies metadata, not an artifact path.

The HTTP document response uses Core's
[`Content-Type` rules][xRegistry HTTP contenttype] and carries Resource
metadata in HTTP headers. [Section 4.5](#45-formats) gives media type
recommendations for USD layers and packages. Clients can also retrieve
metadata using the `$details` suffix.

USD tooling can use a Resource Version's document URL directly if its
resolver supports that URL. For an authored name, a Registry-aware plugin
checks at most two Resource metadata locations in the selected Group as
described in [Section 5.1.1](#511-the-symbolic-identifier-construction).
It retrieves the document only after verifying the authoritative identifier.
A `.usdz` package retrieved from a Registry is byte-for-byte the package the
Producer produced.

## 2. Notations and Terminology

### 2.1. Notational Conventions

The key words "MUST", "MUST NOT", "REQUIRED", "SHALL", "SHALL NOT", "SHOULD",
"SHOULD NOT", "RECOMMENDED", "MAY", and "OPTIONAL" in this document are to be
interpreted as described in [RFC 2119](https://tools.ietf.org/html/rfc2119).

Clients can omit OPTIONAL attributes.
[Core's attribute and extension rules][xRegistry attributes] govern when
the server stores supplied attributes or rejects the write.

In the pseudo JSON format snippets `?` means the preceding attribute is
OPTIONAL, `*` means the preceding attribute MAY appear zero or more times,
and `+` means the preceding attribute MUST appear at least once. Text after
`#` on a line is a comment.
Whitespace characters in the JSON snippets are used for readability and are
not normative.

### 2.2. Terminology

This specification defines the following terms:

#### 2.2.1. USD Asset

This specification uses USD asset (or `usdasset` Resource) for a logical
grouping of one or more USD Asset Versions. Each Version holds a concrete
document representing an iteration of the same logical artifact: a layer,
package, texture, MaterialX document, volume, plugin manifest, or generated
schema.

If a USD asset Resource specifies
[`compatibility`][xRegistry compatibility], all its Versions MUST adhere
to that policy. A Producer MUST publish a breaking change as a new USD
asset Resource, as described in [Section 1.3](#13-versioning).

#### 2.2.2. Asset Identifier

An authored asset identifier is the string between the `@` delimiters of a
USD layer reference to another artifact, as defined by
[OpenUSD][OpenUSD]. It identifies the requested artifact independently of its
storage location. An asset resolver produces a retrievable path from it.

The Registry's `assetidentifier` holds the Group-relative normalized
identifier, not the assigned `usdassetid`. For a layer-relative reference,
anchor the path to the authoring layer in the Group's logical layout before
expressing it relative to the Group. Use
[OpenUSD's layer-relative path rules][OpenUSD layer anchor]; do not use
the layer's retrieval URL or cache location as the Group namespace.
Normalization removes a leading `./` and preserves subpaths and
package-relative selectors. For example, from a layer at the Group root,
`@./pump.usda@` yields `pump.usda`.
`@textures/albedo.png@` yields `textures/albedo.png`. `@pkg.usdz[tex/a.png]@`
yields `pkg.usdz[tex/a.png]`. The same `@./pump.usda@` yields
`east/pump.usda` from `east/assembly.usda` and `west/pump.usda` from
`west/assembly.usda`.

#### 2.2.3. Schema Plugin

A schema plugin is a set of files that declares USD prim types to a Consumer
at runtime. This specification covers codeless schema plugins, which contain
no compiled code. To register a codeless schema plugin, a Consumer needs both
the plugin manifest and the generated schema. After retrieving and registering
both documents, the Consumer can browse and author the vendor's declared prim
types rather than treating them as untyped prims.

#### 2.2.4. Consumer and Producer

A Consumer is the party that retrieves artifacts from an OpenUSD Artifact
Registry and composes or renders them. A Producer is the party that
publishes artifacts to that registry.

Capitalized role names in this specification denote these defined roles.

### 2.3. Asset Container Group

An Asset Container Group is a container for the USD assets that make up one
composable unit: a root layer together with the sublayers, references,
payloads, textures, MaterialX documents, and volumes reachable from it.

Composition determines membership of an Asset Container Group, rather than an
arbitrary application-defined grouping. See
[Section 5.2](#52-the-dependency-closure).

### 2.4. Schema Plugin Group

A Schema Plugin Group is a container for the files of exactly one codeless
USD schema plugin. The Group's `name` preserves the plugin name. A Consumer
that has that name can look up the Group by the candidate and, where
applicable, its sole fallback under `usdschemaplugingroups`. See
[Section 5.1.1](#511-the-symbolic-identifier-construction).

## 3. OpenUSD Registry Model

The [model.json](model.json) file contains the authoritative xRegistry
extension model for the OpenUSD Artifact Registry.

The following abbreviated pseudo-JSON shows the Registry shape. Comments
and ellipses stand for omitted Core attributes and expanded collections.
The OPTIONAL `versions` member shown here controls inlining; its absence
does not change Version management.

```yaml
{
  "specversion": "<STRING>",                       # xRegistry core attributes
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

  "usdassetgroupsurl": "<URL>",                    # AssetContainerGroups collection
  "usdassetgroupscount": <UINTEGER>,
  "usdassetgroups": {
    "KEY": {                                       # usdassetgroupid
      "usdassetgroupid": "<STRING>",               # xRegistry core attributes
      "self": "<URL>",
      "xid": "<XID>",
      "epoch": <UINTEGER>,
      "name": "<STRING>",
      "description": "<STRING>", ?
      "documentation": "<URL>", ?
      "labels": { "<STRING>": "<STRING>" * }, ?
      "createdat": "<TIMESTAMP>",
      "modifiedat": "<TIMESTAMP>",
      "deprecated": { ... }, ?

      "rootlayer": "<STRING>", ?                   # OpenUSD extension attribute

      "usdassetsurl": "<URL>",                     # UsdAssets collection
      "usdassetscount": <UINTEGER>,
      "usdassets": {
        "KEY": {                                   # usdassetid
          "usdassetid": "<STRING>",                # xRegistry core attributes
          "versionid": "<STRING>",
          "self": "<URL>",
          "xid": "<XID>",

          #  Start of default Version's attributes
          "epoch": <UINTEGER>,
          "name": "<STRING>",
          "description": "<STRING>", ?
          "documentation": "<URL>", ?
          "labels": { "<STRING>": "<STRING>" * }, ?
          "createdat": "<TIMESTAMP>",
          "modifiedat": "<TIMESTAMP>",
          "ancestorid": "<STRING>",
          "contenttype": "<STRING>", ?             # e.g. model/vnd.usda
          "format": "<STRING>",                    # see section 4.5
          "formatvalidated": <BOOLEAN>, ?
          "formatvalidatedreason": "<STRING>", ?
          "compatibilityvalidated": <BOOLEAN>, ?
          "compatibilityvalidatedreason": "<STRING>", ?

          "assetidentifier": "<STRING>",           # OpenUSD extension attributes
          "assetkind": "<STRING>",
          "dependson": [ "<STRING>" * ], ?
          "digest": "<STRING>", ?
          "digestalg": "<STRING>", ?

          "usdasseturl": "<URL>", ?
          "usdasset": <ANY>, ?                     # the artifact document
          "usdassetbase64": "<STRING>", ?
          "documenturl": "<URL>",
          #  End of default Version's attributes

          "metaurl": "<URL>",
          "meta": { ... }, ?

          "versionsurl": "<URL>",
          "versionscount": <UINTEGER>,
          "versions": { ... } ?
        } *
      } ?
    } *
  }, ?

  "usdschemaplugingroupsurl": "<URL>",             # SchemaPluginGroups collection
  "usdschemaplugingroupscount": <UINTEGER>,
  "usdschemaplugingroups": {
    "KEY": {                                       # usdschemaplugingroupid
      "usdschemaplugingroupid": "<STRING>",
      # ... xRegistry Group-level attributes ...

      "usdassetsurl": "<URL>",                     # UsdAssets collection
      "usdassetscount": <UINTEGER>,
      "usdassets": {
        "KEY": {                                   # usdassetid
          "usdassetid": "<STRING>",
          "versionid": "<STRING>",
          # ... xRegistry Resource and default-Version attributes ...

          "format": "<STRING>",                    # USD-PlugInfo/1.0 or
                                                   # USD-GeneratedSchema/1.0
          "assetidentifier": "<STRING>",
          "assetkind": "<STRING>",                 # SchemaPlugin or GeneratedSchema
          "usdasseturl": "<URL>", ?
          "usdasset": <ANY>, ?
          "usdassetbase64": "<STRING>", ?
          "documenturl": "<URL>",

          "versions": { ... } ?
        } *
      } ?
    } *
  } ?
}
```

## 4. OpenUSD Registry

The OpenUSD Artifact Registry organizes USD artifact documents and their
Version metadata into Asset Container Groups and Schema Plugin Groups.

Implementations of this specification MAY include additional extension
attributes, including the `*` attribute of type `any`.

Groups, Resources, and Versions inherit their Core attributes from the
[xRegistry specification][xRegistry Core].

### 4.1. Asset Container Groups

An Asset Container Group is a collection of USD assets that together compose
one scene unit. Its Group (`<GROUP>`) name is `usdassetgroup` (singular), and
its collection name is `usdassetgroups`.

Every USD asset (the `usdasset` Resource) MUST reside inside either an Asset
Container Group or a Schema Plugin Group.

The `usdassetgroupid` addresses the Group. It MUST contain the original asset
container identifier if that is a legal Core ID, or its assigned symbolic
identifier otherwise
([Section 5.1.1](#511-the-symbolic-identifier-construction)).
This specification defines no additional domain attribute for the container
identifier. An implementation MUST NOT treat the Group ID as a prefix of
its members' `assetidentifier` values: member identifiers are already
normalized relative to the Group.

Already legal Core container IDs remain verbatim. An implementation MUST reject
a case-insensitive collision for such an ID, and MUST NOT repair it by
switching it to a symbolic ID.
The sibling assignment rules apply where symbolic construction is needed.

The Producer MUST set the Group's Core [`name`][xRegistry Core] attribute to
the asset container identifier verbatim. This preserves the identifier's
exact spelling after id normalization in Registry listings, including in
generic third-party tools that display only the id and name.

An Asset Container Group has one extension attribute:

- **`rootlayer`** — OPTIONAL, type `string`. The `assetidentifier` of this
  container's single `RootLayer` USD asset (see
  [Section 4.2](#42-usd-asset-resources)). When present, its value MUST equal
  the `assetidentifier` of a `usdasset` in this Group whose `assetkind` is
  `RootLayer`. This attribute lets a Consumer find the composition entry point
  without enumerating and inspecting the whole collection. If `rootlayer` is
  absent, the Consumer can find the entry point by its `RootLayer` kind.

Example:

```yaml
{
  "specversion": "1.0",
  # other xRegistry top-level attributes excluded for brevity

  "usdassetgroupsurl": "https://example.com/usdassetgroups",
  "usdassetgroupscount": 1,
  "usdassetgroups": {
    "fabrikam.plant-01": {
      "usdassetgroupid": "fabrikam.plant-01",
      "rootlayer": "Plant.usda",
      # other xRegistry Group-level attributes excluded for brevity

      "usdassetsurl": "https://example.com/usdassetgroups/fabrikam.plant-01/usdassets",
      "usdassetscount": 3
    }
  }
}
```

### 4.2. USD Asset Resources

A USD asset Resource groups one or more `versions`, each holding one concrete
artifact document. Within Asset Container Groups, its Resource (`<RESOURCE>`)
name is `usdasset` and its collection name is `usdassets`. Each `usdasset`
represents one logical artifact.

The `usdassetid` MUST be the assigned symbolic identifier of the Resource's
`assetidentifier`. See [Section 5.1](#51-asset-identifiers-and-xids). The
`assetidentifier`, not the ID, is authoritative and REQUIRED. A Consumer
compares the normalized identifier from an authored `@...@` reference with
that field.

A `usdasset` MUST set the Core [`name`][xRegistry Core] attribute to its
`assetidentifier` verbatim. Registry listings then show the normalized
asset identifier rather than the symbolic ID, even in generic third-party
tools that display only the ID and name.

A `usdasset` has the following extension attributes:

- **`assetidentifier`** — REQUIRED, type `string`. In an Asset Container
  Group, the Producer MUST use the identifier from an authored USD layer
  reference, normalized relative to the Group as defined in
  [Section 2.2.2](#222-asset-identifier). Schema Plugin Groups use the fixed
  identifiers in [Section 4.4](#44-schema-plugin-resources) instead.

- **`assetkind`** — REQUIRED, type `string`, one of `RootLayer`, `SubLayer`,
  `Reference`, `Payload`, `Texture`, `Package`, `MaterialX`, `Volume`,
  `SchemaPlugin`, `GeneratedSchema`, or `Manifest`. It records the artifact's
  role in the composition closure, which is independent of its document
  format: a `SubLayer` and a `Reference` can both be USD layers.

  An Asset Container Group MUST contain exactly one `usdasset` whose
  `assetkind` is `RootLayer`.

- **`dependson`** — OPTIONAL, type `array` of `string`. The `assetidentifier`
  values of the Resources that supply this Version's direct dependencies,
  in authored reference order. For an embedded member without a separate
  Resource, the entry identifies the containing package.
  See [Section 5.2](#52-the-dependency-closure).

- **`digest`** — OPTIONAL, type `string`. The lower-case hexadecimal digest of
  the exact document bytes a Consumer retrieves. When a `usdasset` is served by
  reference (`usdasseturl`) the digest covers the bytes at that URL. When both
  a package and its members are present, a member's `digest` covers the
  extracted member bytes, not the package.

- **`digestalg`** — OPTIONAL, type `string`, one of `Sha256`, `Sha384`, or
  `Sha512`. A Producer that supplies `digest` MUST also supply `digestalg`.
  A Consumer that receives a `digest` without `digestalg` MUST interpret the
  digest as `Sha256`. This read rule is not a model default. Verification
  applies only when a digest is declared.

A Consumer that has retrieved an artifact for which a `digest` is declared
MUST verify it. A Consumer MUST NOT use an artifact whose digest does not
match. A digest establishes integrity, not authenticity: it proves that the
bytes match the Registry's description, not that the Registry is entitled to
describe them.

The media type of the document is carried by the Core
[`contenttype`][xRegistry Core] attribute — for example `model/vnd.usda`,
`model/vnd.usdc`, `model/vnd.usdz+zip`, `image/png`. This specification
defines no separate media-type attribute.

All Versions of a single `usdasset` MUST adhere to the semantic rules of the
Resource's [`compatibility`][xRegistry compatibility] attribute, if specified.
Implementations SHOULD use the [Core default algorithm][xRegistry version-ids]
for generating `versionid` values and Core's ordering rules for identifying
the latest Version. Core's
[default-Version rules][xRegistry default version] determine what a
Consumer receives when it does not request an exact Version.

### 4.3. Schema Plugin Groups

A Schema Plugin Group holds the files of one codeless schema plugin. Its Group
name is `usdschemaplugingroup` (singular), and its collection name is
`usdschemaplugingroups`. It has no specific extension attributes.

The `usdschemaplugingroupid` MUST be the assigned symbolic identifier of the
plugin name in the Group's `SchemaPlugin` manifest
([Section 4.5.4](#454-usd-plugin-manifest)). An implementation MUST reject a
Group whose ID does not match that assignment.

A Schema Plugin Group MUST set the Core [`name`][xRegistry Core] attribute to
the nonempty plugin name verbatim.

A Schema Plugin Group SHOULD contain exactly two `usdasset` Resources: one
whose `assetkind` is `SchemaPlugin` and one whose `assetkind` is
`GeneratedSchema`. The recommendation concerns Group membership. A Consumer
needs both documents to register the schema.

### 4.4. Schema Plugin Resources

The Resource inside Schema Plugin Groups is also named `usdasset`, with
collection name `usdassets`. It is the same Resource type as in
[Section 4.2](#42-usd-asset-resources). Plugin manifests and generated schemas
use that type's attributes and its retrieval, versioning and verification
rules.

Each document MUST use the values in the following table:

| Document | `assetidentifier` | `assetkind` | `format` |
| --- | --- | --- | --- |
| Plugin manifest | `plugInfo.json` | `SchemaPlugin` | `USD-PlugInfo/1.0` |
| Generated schema | `generatedSchema.usda` | `GeneratedSchema` | `USD-GeneratedSchema/1.0` |

In a Schema Plugin Group, the Producer takes `assetidentifier` directly
from the table and chooses the document's storage path independently.
The Producer derives `usdassetid` and Core `name` from `assetidentifier`
as in [Section 5.1](#51-asset-identifiers-and-xids) and
[Section 4.2](#42-usd-asset-resources), respectively.

`rootlayer` is not defined for Schema Plugin Groups, and a Schema Plugin Group
MUST NOT contain a `usdasset` whose `assetkind` is `RootLayer`: a schema plugin
is not composed, it is registered.

### 4.5. Formats

This specification refines the
[core specification's `format`](https://xregistry.io/xreg/xregistryspecs/core-v1/docs/spec.html#format-attribute)
for use in an OpenUSD Artifact Registry by defining the format identifiers such
a registry MUST recognize. Implementations MAY define extension format
identifiers for other artifact classes, but MUST NOT use the identifiers below
for any document that is not conformant with the corresponding specification.

`format` describes the document, while `assetkind` describes the artifact's
role. For example, a `SubLayer`, a `Reference`, and a `Payload` can all use
the same `OpenUSD/1.0` layer format. A `Reference` might instead point to a
package or a MaterialX document.

#### 4.5.1. USD Layer

- Format identifier: `OpenUSD/1.0`
- Document: a USD layer in any of the crate (`.usdc`), ASCII (`.usda`), or
  generic (`.usd`) serializations, conformant with [OpenUSD][OpenUSD].
- `contenttype` SHOULD be `model/vnd.usda` for the ASCII serialization,
  `model/vnd.usdc` for crate, or `model/vnd.usd` for the generic `.usd` form.

#### 4.5.2. USD Package

- Format identifier: `USDZ/1.0`
- Document: a `.usdz` package conformant with the
  [USDZ specification][USDZ].
- `contenttype` SHOULD be `model/vnd.usdz+zip`.
- A package-relative identifier such as `pkg.usdz[textures/albedo.png]` is an
  `assetidentifier` like any other. See
  [Section 5.2](#52-the-dependency-closure) for how packages interact with the
  closure.

#### 4.5.3. MaterialX Document

- Format identifier: `MaterialX/1.39`
- Document: a MaterialX document (`.mtlx`) conformant with
  [MaterialX 1.39][MaterialX].
- Where this draft does not recommend a media type, use Core's
  [`contenttype` rules][xRegistry contenttype].

#### 4.5.4. USD Plugin Manifest

- Format identifier: `USD-PlugInfo/1.0`
- Document: a USD [`plugInfo.json` plugin manifest][OpenUSD plugins].
- The containing Group's `usdschemaplugingroupid` MUST be the symbolic
  identifier of the manifest's `Plugins[0].Name`
  ([Section 5.1.1](#511-the-symbolic-identifier-construction)), and the Group's
  `name` MUST be that plugin name verbatim.

#### 4.5.5. USD Generated Schema

- Format identifier: `USD-GeneratedSchema/1.0`
- Document: a USD `generatedSchema.usda` carrying
  [codeless schema definitions][OpenUSD schemas].
- Although a generated schema is syntactically a USD layer, a Producer MUST
  publish it with this format identifier rather than `OpenUSD/1.0`, because it
  is registered rather than composed.

#### 4.5.6. Opaque

- Format identifier: `Opaque/1.0`
- Document: any artifact whose internal structure this specification does not
  describe — textures, volume caches, geometry caches, sidecar manifests.
- `contenttype` distinguishes the types of these artifacts,
  and an implementation MUST NOT attempt format validation on them.

## 5. Relationships and Cross-References

### 5.1. Asset Identifiers and `xid`s

xRegistry defines an [`xid`][xRegistry Core] as the stable path of an entity
within its registry, independent of the hosting endpoint. xRegistry also
constrains each entity id to [RFC 3986][RFC3986] `unreserved` characters plus
`:` and `@`, starting with a letter, a digit, or `_`, at most 128 characters
long, and unique case-insensitively within its parent.

A USD asset identifier is the stable, location-independent name a layer
authors. It serves a similar purpose but follows a different grammar:
`./pump.usda`, from `@./pump.usda@`, is not an `xid`.
An identifier such as `textures/albedo.png` cannot appear in an id at all.

The Producer derives a candidate Registry identifier from the authoritative
`assetidentifier` using a bounded, one-way construction and assigns a stable
identifier within the containing Group:

> In an Asset Container Group, a `usdasset`'s `assetidentifier` MUST be its
> authored USD asset identifier, normalized relative to its Group. A
> Schema Plugin Group uses the fixed values in
> [Section 4.4](#44-schema-plugin-resources) instead. In either Group,
> `usdassetid` MUST be the **assigned symbolic identifier** of that
> `assetidentifier` (Section 5.1.1). Core forms
> the `xid` under the containing Group. In an Asset Container Group the path is
> `/usdassetgroups/<usdassetgroupid>/usdassets/<usdassetid>`; in a Schema
> Plugin Group it is
> `/usdschemaplugingroups/<usdschemaplugingroupid>/usdassets/<usdassetid>`.
> The `assetidentifier` attribute is REQUIRED on every `usdasset` and is the
> authority: an implementation MUST NOT recover an asset identifier by
> attempting to invert the construction.

#### 5.1.1. The Symbolic Identifier Construction

A symbolic candidate is a dot-separated token derived from a source string.
Its alphabet, `A-Z a-z 0-9 _ . -`, is a strict subset of the characters
xRegistry permits in an ID. A deployment that uses IDs in shell arguments
or file names still applies the escaping and path rules of its environment.
See the [file-system representation][xRegistry primer].

1. Split the source into an *authority* and a *path*. For an absolute URI with
   an authority component the authority is the host together with its port when
   present, and the path segments are the URI path split on `/`. Discard the
   scheme, userinfo, query, and fragment. For a URN the authority is empty and
   the path segments are the URN split on `:`. Otherwise, the authority is
   empty and the path segments are the source split on `/`.
2. Reverse the host's `.`-separated labels (`contoso.org` becomes `org`,
   `contoso`). Append the port, if present, as a further label.
3. Percent-decode each path segment and discard the empty ones.
4. Normalize each label: replace every run of characters outside
   `A-Z a-z 0-9 _ . -` with a single `-`. Collapse runs of `-` and runs of `.`.
   Strip leading and trailing `-` and `.`. Discard a label that becomes empty.
   Letter case is preserved.
5. Join the surviving labels with `.`. If no label survives, the identifier is
   `_`.
6. If the result is longer than 128 characters, drop trailing labels — never
   the first — until it is at most 119 characters long. If that first label is
   itself longer than 119 characters, truncate it to 119 and strip any trailing
   `-` or `.`. Then append the disambiguator of step 7.
7. The disambiguator is `.` followed by the first eight lower-case hexadecimal
   characters of the SHA-256 of the UTF-8 encoding of the **exact source
   string**. The disambiguator is a function of the identifier, not of any
   document, so it does not change when a new Version is written.

**Candidate and sole fallback.** Let `C` be the candidate above, including a
suffix only when step 6 needed shortening. Results of at most 128 characters
MUST remain unchanged as `C`. A Producer MUST NOT unconditionally suffix them.

Let `F` be the sole collision fallback. It uses the same normalized source
labels from steps 1-5, reduced by the step-6 dropping/truncation rules to at
most 119 characters before adding the suffix.

The suffix space is reserved whenever a suffix is needed, including
collision-only results of 120 through 128 characters.

An implementation MUST NOT split a normalized label again at its
literal dots. An already shortened candidate has no additional fallback:
`F` equals `C`, not `C` with another suffix.

For a Resource, the source is its already normalized `assetidentifier`. The
hash input is not a decoded path, extracted package member, canonicalized URI,
Document, or candidate ID. For a symbolically named Group, the source is its
exact mandatory `name`. Section 4.1's exception for legal Core container IDs is
unchanged.

**Stable assignment.** The policy is deterministic for a fixed sibling state,
not for a source string alone. Sibling state includes published bindings and
explicit reservations for other sources in the same collection and transaction.
Core ID collisions are compared case-insensitively. Source strings are compared
exactly, without case folding or another decoding step.

1. A Producer MUST retain an existing binding for the same exact source,
   even if the sibling that caused the collision is later deleted. It MUST NOT
   rename an existing entity to make room, and MUST NOT rebind an existing ID
   to another source.

   An existing source-to-ID binding remains stable across Versions and
   restarts.
   A retained symbolic binding MUST use that source's exact `C`
   or `F`. A Producer MUST reject inconsistent bindings rather than repair them
   by renaming.

   When a Resource is represented by a one-hop alias, retargeting MUST
   preserve its exact `assetidentifier` too.
2. For a source without an existing binding, reserve `C` if it does not
   collide. Otherwise reserve `F` if it is distinct and does not collide.
   The Producer supplies explicit reservations for the publication. The
   implementation that publishes the bindings MUST check the final
   reservations and prior bindings atomically and MUST reject duplicate
   exact-source bindings in the same collection. JSON member enumeration
   order is not a tie-breaker. Publication order can determine which source
   first owns `C`, but MUST NOT reshuffle already published IDs.
3. A Producer MUST reject the assignment if the sole fallback also collides.
   It MUST NOT append another suffix, overwrite a sibling, or choose a random
   discriminator. Eight hexadecimal characters are a finite discriminator,
   not a uniqueness guarantee. A concurrent reservation conflict requires a
   new consistent sibling state, not an overwrite.

These rules constrain the publication result. They do not define a
reservation exchange or a new binding error code.

For example, each row below starts with the stated sibling bindings:

| Source | Existing `id -> exact source` | Candidate `C` | Assigned ID or outcome |
|---|---|---|---|
| `a/b` | none | `a.b` | `a.b` |
| `a.b` | `a.b -> a/b` | `a.b` | `a.b.2e7336dc` |
| `a/b` | `a.b -> a.b` | `a.b` | `a.b.c14cddc0` |
| `pump` | `Pump -> Pump` | `pump` | `pump.0b203c46` |
| `a.b` | `a.b.2e7336dc -> a.b` | `a.b` | `a.b.2e7336dc` (retained) |
| `a.b` | `a.b -> a/b; a.b.2e7336dc -> a.b.2e7336dc` | `a.b` | reject |

The last row is a secondary collision with another source's ordinary candidate.
It requires no hash collision. For a collision-only source consisting of 120
copies of `a`, `F` is 119 copies of `a` followed by `.2f3d3354`, not a
129-character ID. For 128 copies it is 119 copies followed by `.6836cf13`,
not a 137-character ID. Without a collision those 120- and 128-character
candidates remain unchanged.

Actual hash-prefix collisions also exist. The exact sources
`https://example.test/asset?i=184995` and
`https://example.test/asset?i=191756` both have `C` equal to
`test.example.asset` and `F` equal to `test.example.asset.df41192b`. If `C`
belongs to another source and the first source already owns `F`, the second
assignment MUST fail.

**Bounded forward resolution.** A Consumer uses at most two distinct metadata
locations within one selected Group and consistent Registry context:

1. Derive the Group-relative identifier from the authored identifier and its
   layer context under [Section 2.2.2](#222-asset-identifier), then compute
   `C`. Read the Resource's metadata at `C`, using the binding's metadata
   representation (for example HTTP `$details`), not an artifact acquisition
   inferred from the source string.
2. A response MUST identify the addressed `usdassetid` with the exact case
   Core requires for lookup and contain a nonempty, normalized
   `assetidentifier`. A response with a different `usdassetid`, even one
   differing only in case, does not establish absence at the addressed ID.
   If the Resource is a Core alias, the addressed ID is the alias's Resource
   ID, not its target's. The
   Consumer MUST compare the returned `assetidentifier` exactly with the
   normalized authored identifier.
   Only a match establishes the intended Resource. Neither `name` nor an
   attempted inverse of the symbolic ID establishes that identity.
3. If `C` is established to be absent, or its well-formed identity metadata
   belongs to a different source, compute and probe `F` if distinct. This is
   needed even when `C` is absent: a retained fallback can outlive its
   original competitor. For example, a sibling with ID `Pump` collides with
   candidate `pump` at assignment, but does not match a case-sensitive
   lookup of `pump`. A match at `F` is validated the same way.
4. If neither permitted location matches, resolution fails. An already
   shortened source has just one distinct location. A Consumer MUST NOT try
   a third suffix or report a match from an incomplete search. It MUST NOT
   treat authorization, transport, malformed metadata, incomplete reads, or
   exhausted limits as absence.

**Figure 1 — Bounded symbolic-identifier lookup.** This diagram is an
informative summary of the preceding algorithm. Established absence can lead
to the sole fallback. Acquisition or validation errors do not.

```mermaid
flowchart TD
  Start["Normalize in selected Group;<br/>compute candidate C"] --> Read["Read metadata at current candidate"]
  Read --> Result{"Read result"}
  Result -- "authorization, transport or limit error" --> Error["Resolution error"]
  Result -- "absent" --> Next{"F distinct and not yet tried?"}
  Result -- "metadata" --> Check["Validate addressed ID and normalized assetidentifier"]
  Check -- "exact identity match" --> Identity["Identity established"]
  Check -- "well-formed different identity" --> Next
  Check -- "malformed or incomplete metadata" --> Error
  Next -- "yes: compute F from exact identifier;<br/>probe once" --> Read
  Next -- "no" --> Missing["No match"]
  Identity --> Retrieve["Retrieve document;<br/>verify declared digest, if present"]
```

Consumers MUST apply finite limits to source bytes, total metadata bytes,
and parsing work over the lookup, including both candidate locations when
used. Consumers MUST support cancellation. Neither a cancelled lookup nor
one that exceeds a limit establishes absence.

When metadata acquisition is needed, it MUST be explicitly authorized for the
selected Registry context. Computing a candidate does not implicitly acquire
metadata or an artifact.

Artifact retrieval follows successful identity resolution and the applicable
authorization and integrity rules. For a symbolically named Group, the
analogous bounded lookup compares the Group's exact `name`. A legal Core
container ID has only its verbatim location.

The construction is lossy, so only the forward direction is defined:

| Direction | Operation |
|---|---|
| authored `@X@` in a layer of a selected container → Registry location | normalize `X` relative to the Group, probe the candidate and, if permitted, its sole fallback under `/usdassetgroups/<usdassetgroupid>/usdassets/`, and validate the returned `assetidentifier` |
| `usdassetid` → asset identifier | read the Resource's `assetidentifier` attribute |

For example, in container `fabrikam.plant-01`, assume each candidate is free
and none of these sources has an existing binding:

| Authored | `assetidentifier` | `usdassetid` | `name` |
|---|---|---|---|
| `@./pump.usda@` | `pump.usda` | `pump.usda` | `pump.usda` |
| `@textures/albedo.png@` | `textures/albedo.png` | `textures.albedo.png` | `textures/albedo.png` |
| `@pkg.usdz[tex/a.png]@` | `pkg.usdz[tex/a.png]` | `pkg.usdz-tex.a.png` | `pkg.usdz[tex/a.png]` |

Conflating the identifier with the ID would break relative resolution. For
example, a local cache that preserves the authored layout lets `@./pump.usda@`
resolve from the sibling layer; naming the file by `usdassetid` instead does
not preserve that layout in general. This approach assumes that each cached
identifier can be mapped to a supported relative path confined to the cache.
An absolute URI or a package-relative selector is not a literal cache path;
the applicable resolver or USDZ package rules interpret it.

### 5.2. The Dependency Closure

Composition determines an Asset Container Group's membership.
A Group SHOULD contain the unique `RootLayer` Resource together
with every artifact transitively reachable from it. This includes every
sublayer, referenced layer, payload, texture, MaterialX document, and volume.
A complete Group describes the artifacts needed for composition; a Consumer
can retrieve their bytes from another location when necessary.

Where `dependson` is present it MUST be consistent with that closure: every
identifier it lists MUST resolve, by `assetidentifier`, to a `usdasset` in the
same Group. The entries describe one Version's direct references and do not
pin the target Versions. Unversioned document reads still use Core's default
Version for each selected Resource; this does not establish a consistent
snapshot across those Resources.

Packages and separately published members contribute to the closure as follows:

- **A package is canonical.** Where an artifact is a `Package`, serving the
  package alone satisfies the closure for everything inside it. A Consumer
  MUST NOT treat the absence of a separate Resource for an embedded member as
  a missing entry. If a Producer supplies `dependson` for a reference to an
  embedded member without a separate Resource, it MUST list the containing
  package's `assetidentifier`. The authored reference retains the member
  selector. For example, `@pkg.usdz[tex/a.png]@` contributes `pkg.usdz` to
  `dependson` when only the package is published. Individually published
  members let a Consumer retrieve one texture without retrieving the whole
  package.
- **A member published without its package** is an ordinary artifact and is
  subject to the ordinary closure rule.

Some composition arcs are not discoverable by inspecting the artifacts. A
Producer can compose a scene by authoring references at runtime, in which case
no stored layer contains the corresponding `@...@` string. Where `dependson`
records those references, it is authoritative for them. Scanning the stored
documents alone cannot establish closure for references authored at runtime.

### 5.3. Federation

A registry need not host every artifact it knows about. A `usdasseturl` can
name an external domain document instead of an inline document. It does not
import the remote Resource's metadata or Versions.

[`xref`][xRegistry xref] has a different purpose: it aliases a Resource of
the same Resource model type within the same Registry. It is not a remote
URL and is not followed transitively. The
[federation working draft][Federation] defines the common behavior through
its [selection][Federation selection], [identity][Federation identity], and
[read][Federation reads] clauses.

The identifier rules of [Section 5.1](#51-asset-identifiers-and-xids) let a
plant-level registry describe a turbine supplied by a vendor and delegate
the bytes to the vendor's own registry. It does so without copying the vendor's
content, and without either party re-authoring the scene. The authored
`@turbine.usda@` resolves to the same `assetidentifier` in both registries, and
only the hosting changes.

Consequently:

- An `assetidentifier` MUST be stable across federated registries. A federating
  registry MUST NOT rewrite the identifiers of artifacts it delegates, because
  a rewritten identifier no longer matches the normalized reference.
- A `dependson` entry is satisfied by a matching Resource in the same Group
  that describes the delegated artifact. The closure rule in
  [Section 5.2](#52-the-dependency-closure) does not require that Resource to
  host the bytes. Access to the Group does not itself authorize retrieval from
  the external host.
- A delegated artifact carries no `digest` unless the delegating Registry has
  verified the bytes at its document URL. A later change at that URL can
  cause the digest check to fail. As with other artifacts, a Consumer MUST
  NOT use bytes that fail the declared digest check.

After selecting the Resource and Version, the Consumer follows its declared
`usdasseturl`, subject to authorization, to retrieve the delegated bytes.
Selecting a Registry as a federation source instead uses the federation
[read rules][Federation reads]. Neither operation follows a chain of local
`xref`s. A Consumer MAY stop once the requested artifact resolves.

### 5.4. Asset Resolution

The Registry is an addressable asset resolver backend under Sections
[5.1](#51-asset-identifiers-and-xids) through [5.3](#53-federation).

A USD asset resolver plugin with a container context resolves an authored
`@...@` reference using the bounded forward procedure in Section 5.1.1. It
normalizes the identifier, computes the candidate and sole fallback, and
validates the returned authoritative metadata. Only then does it retrieve
bytes from the matched Resource, as [Section 1.4](#14-document-store)
describes. This requires neither inverse mapping nor all-sibling enumeration,
and the authored scene needs no knowledge of xRegistry.

A Consumer composing a scene from a registry SHOULD:

1. Read the Group's `rootlayer`, or find the `usdasset` whose `assetkind` is
   `RootLayer`.
2. Check the dependencies described by the stored documents and their
   `dependson` metadata. Verify closure completeness when those inputs cover
   all references used in composition. Scanning stored documents alone does
   not verify references authored at runtime.
3. Retrieve each artifact. If the selected Version declares `digest`, the
   Consumer MUST verify the retrieved bytes against it before using the
   artifact.
4. If composing from locally cached artifacts, preserve the authored layout
   using paths that the cache can safely represent. For other identifiers,
   use the applicable resolver rather than treating the identifier as a path.
5. Open the root layer.

### 5.5. OpenUSD Registry to Schema Registry

This section is informative.

A generated schema declares USD prim types. Where the same types are also
described in an xRegistry [Schema Registry][xRegistry Schema], they can be
cross-referenced through deployment-defined metadata, such as a `links`
entry or another extension attribute on the `usdasset`. For example, the
types might be derived from a data model published there. This specification
does not define a `links` attribute or an interoperable lookup for it.

This specification does not require such a correspondence to exist. A codeless
schema plugin is self-sufficient: a Consumer registers it and reads the scene.

### 5.6. OpenUSD Registry to Endpoint Registry

This section is informative.

A USD scene is often static geometry whose attributes are driven by live data
at runtime. Where that data is delivered by an endpoint managed by an xRegistry
[Endpoint Registry][xRegistry Endpoint], a deployment can correlate the two
to help a Consumer find the data that drives the scene. This specification
defines no correlation or discovery mechanism.

## 6. Security

Deployments define authorization levels and choose authentication and API
protection mechanisms suited to their application domain and environment.
Examples include OAuth 2.0, OpenID Connect, and API keys.

Users can be granted access to particular `usdassetgroup` and
`usdschemaplugingroup` Groups and their artifacts. For an Asset Container
Group, this covers the artifacts needed to compose one scene unit.

Operators SHOULD be aware of three domain-specific considerations:

- **Artifacts are intellectual property.** A USD layer is engineering data:
  geometry, tolerances, materials, and plant topology. Read access can disclose
  that data even when write access is restricted.
- **A digest is integrity, not authenticity.** Verifying a `digest` proves the
  bytes match what the registry described. It does not establish who authored
  the artifact. Deployments needing provenance SHOULD carry a signature
  alongside, out of band of this specification.
- **Composition can follow external references.** A Consumer that opens a
  retrieved root layer will follow its composition arcs, and a maliciously
  authored layer can direct a resolver at unintended locations. A Consumer
  SHOULD confine resolution to the Registry, its declared document URLs, and
  its configured federation sources, rather than allowing arbitrary
  resolution from authored strings.

---

[OpenUSD]: https://openusd.org/release/index.html
[OpenUSD layer anchor]: https://openusd.org/release/api/layer_utils_8h.html#a855f23ef600c8cbd45687743e1f165ab
[OpenUSD plugins]: https://openusd.org/release/api/class_plug_registry.html
[OpenUSD schemas]: https://openusd.org/release/api/_usd__page__generating_schemas.html
[USDZ]: https://openusd.org/release/spec_usdz.html
[MaterialX]: https://materialx.org/Specification.html
[xRegistry Core]: https://xregistry.io/xreg/xregistryspecs/core-v1/docs/spec.html
[xRegistry attributes]: ../../../core/spec.md#notational-conventions
[xRegistry contenttype]: ../../../core/spec.md#contenttype-attribute
[xRegistry HTTP contenttype]: ../../../core/http.md#contenttype-attribute
[xRegistry primer]: https://xregistry.io/xreg/xregistryspecs/core-v1/docs/primer.html
[RFC3986]: https://datatracker.ietf.org/doc/html/rfc3986#section-2.3
[xRegistry Endpoint]: https://xregistry.io/xreg/xregistryspecs/endpoint-v1/docs/spec.html
[xRegistry Message]: https://xregistry.io/xreg/xregistryspecs/message-v1/docs/spec.html
[xRegistry Schema]: https://xregistry.io/xreg/xregistryspecs/schema-v1/docs/spec.html
[xRegistry self]: https://xregistry.io/xreg/xregistryspecs/core-v1/docs/spec.html#self-attribute
[xRegistry compatibility]: https://xregistry.io/xreg/xregistryspecs/core-v1/docs/spec.html#compatibility-attribute
[xRegistry compatibility violation]: ../../../core/spec.md#compatibility_violation
[xRegistry version-ids]: https://xregistry.io/xreg/xregistryspecs/core-v1/docs/spec.html#version-ids
[xRegistry hasdocument]: ../../../core/model.md#groupsstringresourcesstringhasdocument
[xRegistry default version]: ../../../core/spec.md#default-version-of-a-resource
[xRegistry resource metadata and document]: ../../../core/spec.md#resource-metadata-vs-resource-document
[xRegistry xref]: https://xregistry.io/xreg/xregistryspecs/core-v1/docs/spec.html#xref-attribute
[Federation]: ../../federation/spec.md
[Federation selection]: ../../federation/spec.md#discovery-and-binding-selection
[Federation identity]: ../../federation/spec.md#identity-and-references
[Federation reads]: ../../federation/spec.md#read-operations
