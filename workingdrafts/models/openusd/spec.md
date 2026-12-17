# OpenUSD Artifact Registry Service - Version 1.0-rc4

<!-- words: OpenUSD usd usda usdc usdz usdi AOUSD MaterialX mtlx OpenVDB -->
<!-- words: Alembic Omniverse prim prims sublayer sublayers subLayers -->
<!-- words: payload payloads referenced resolver resolvers usdasset -->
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
<!-- words: userinfo affordance documenturl ancestorid -->
<!-- words: pxr rst sdf subpaths usdfileformat utils -->
<!-- words: strictvalidation validatecompatibility validateformat -->
<!-- words: academysoftwarefoundation pixaranimationstudios -->

## Abstract

This specification defines an OpenUSD Artifact Registry extension to the
xRegistry document format and API [specification][xRegistry Core]. An OpenUSD
Artifact Registry allows for the storage, management, discovery and federation
of [OpenUSD][OpenUSD] (Universal Scene Description) artifacts — the layers,
packages, textures, MaterialX documents, volumes and schema plugins that a
Consumer needs to compose and render a USD stage.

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
    - [5.7. Descriptor Provisioning](#57-descriptor-provisioning)
  - [6. Security](#6-security)

## 1. Overview

An OpenUSD Artifact Registry provides a repository for managing the artifacts
that make up an [OpenUSD][OpenUSD] scene: **layers** (`.usda`, `.usdc`,
`.usd`), **packages** (`.usdz`), the **textures**, **MaterialX** documents and
**volumes** those layers reference, and the **schema plugins** that teach a
Consumer about vendor-defined prim types.

USD itself deliberately says nothing about where assets live. A layer refers
to another asset by writing an **asset identifier** between `@` characters
(for example `@./pump.usda@`) and delegates the job of turning that string into
retrievable bytes to an **asset resolver**. Every deployment therefore invents
its own answer: a file share, an object store, a version-control checkout, a
vendor asset service. Those answers do not interoperate, and none of them
carries the metadata a Consumer needs to know *whether it has
everything*, *whether the bytes are intact*, or *which revision it is looking
at*.

An OpenUSD Artifact Registry describes which artifacts make up a scene,
lets Consumers verify retrieved bytes and find revisions and their lineage,
and can point to artifacts hosted by another registry. Because it is an
xRegistry document store, a Consumer can retrieve an artifact by URL without
knowing xRegistry. An existing USD asset resolver can use those URLs without
changes to the authored scene.

### 1.1. Artifacts and Asset Containers

A **USD artifact** is a single retrievable document: one layer, one package,
one texture, one MaterialX document, one plugin manifest.

Artifacts are not useful in isolation. A stage is opened against a single
**root layer**, and that root layer pulls in others through composition arcs
(sublayers, references, payloads) which in turn reference textures and
materials. The transitive set is the **dependency closure**, and a Consumer
that is missing any member of it cannot compose the scene correctly: USD will
either fail to open the layer or, worse, compose a scene with silently missing
opinions.

This specification therefore groups artifacts by **asset container**: a named
collection holding a root layer together with everything reachable from it.
The asset container is the unit a Publisher curates, a Consumer retrieves, and
an authorization policy protects.

### 1.2. Relationship to Other xRegistry Specs

An OpenUSD Artifact Registry is complementary to the xRegistry
[Schema][xRegistry Schema], [Endpoint][xRegistry Endpoint] and
[Message][xRegistry Message] registries:

- A schema plugin's generated schema declares USD prim types. Where those
  types are also described in an xRegistry Schema Registry, the two MAY be
  cross-referenced; see [Section 5.5](#55-openusd-registry-to-schema-registry).
- A scene whose attributes are driven by live data has that data delivered by
  some endpoint, which MAY be managed by an xRegistry Endpoint Registry; see
  [Section 5.6](#56-openusd-registry-to-endpoint-registry).

These cross-references are informative: an implementation MAY validate them,
but this specification does not require that all referents resolve.

An OPC UA binding for this model is outside the scope of this specification.

### 1.3. Versioning

A USD layer does not supply the Registry's `versionid`. Core's
[Version IDs][xRegistry version-ids] govern assignment, and the Version's
[`ancestorid`][xRegistry ancestorid] records lineage. Increasing integer IDs
are Core's default server assignment algorithm, not a requirement for every
Version ID.

The **asset identifier binds to the Resource, not to the Version.** All
Versions of one `usdasset` share one `assetidentifier` and one `usdassetid`.
Each Version has its own `versionid`. Artifact bytes and Version metadata,
such as `digest` when present, can vary. Because the asset identity belongs
to the Resource, an authored `@...@` reference does not need to change when
the Publisher publishes a new Version of the artifact.

For the same reason a `usdassetid` MUST NOT be derived from the artifact's
bytes. A Resource is the umbrella over its Versions, so an id computed from a
document would change on every revision and split one logical artifact into a
new Resource each time. The Version records a content hash in `digest`,
when present ([Section 4.2](#42-usd-asset-resources)). The Resource's
`usdassetid` is assigned from the stable `assetidentifier` under
[Section 5.1.1](#511-the-symbolic-identifier-construction).

A Resource URL without a Version ID selects the Resource's
[default Version][xRegistry default Version], which need not be the newest.
A Consumer MUST NOT use a Version `xid` as an asset identifier.

If a change violates the Resource's Meta entity
[`compatibility`][xRegistry compatibility] policy, the Publisher MUST
publish the changed artifact under a new Resource rather than add a
Version to the old one. If the Registry detects a compatibility violation
when processing a Version write, it rejects the write under Core's
[compatibility validation rules][xRegistry validatecompatibility].

### 1.4. Document Store

The OpenUSD Artifact Registry serves artifact documents separately from their
metadata. Core's [`hasdocument` aspect][xRegistry hasdocument] is `true`
for `usdasset` Resources. The selected Version's Core
[`documenturl`][xRegistry documenturl] identifies the artifact document,
whether the Registry or another server stores the bytes. The Version's
metadata [`self`][xRegistry self] identifies the metadata view. For HTTP
retrieval, see [Core's document and metadata rules][xRegistry document views].

A USD asset resolver can use the artifact document URL without a change to
the authored scene. When the Registry serves a stored `.usdz` document, it
returns the package bytes, not an extracted member.

## 2. Notations and Terminology

### 2.1. Notational Conventions

The key words "MUST", "MUST NOT", "REQUIRED", "SHALL", "SHALL NOT", "SHOULD",
"SHOULD NOT", "RECOMMENDED", "MAY", and "OPTIONAL" in this document are to be
interpreted as described in [RFC 2119](https://tools.ietf.org/html/rfc2119).

The Registry applies [Core's attribute and extension rules][xRegistry
extensions]. An extension can appear only where the Registry model permits
it, for example under a `*` attribute. If an extension is not permitted,
the Registry reports [`unknown_attribute`][xRegistry unknown attribute].
Format and compatibility results follow [Section 4.5](#45-formats).

In the pseudo JSON format snippets `?` means the preceding attribute is
OPTIONAL, `*` means the preceding attribute MAY appear zero or more times,
and `+` means the preceding attribute MUST appear at least once. The presence
of the `#` character means the remaining portion of the line is a comment.
Whitespace characters in the JSON snippets are used for readability and are
not normative.

### 2.2. Terminology

This specification defines the following terms:

#### 2.2.1. USD Asset

A **USD Asset Resource** (`usdasset`) holds the Versions of one logical
artifact. A **USD Asset Version** holds the metadata for one concrete
artifact document, such as a layer, package or plugin manifest. The
Publisher publishes or exposes assets. The Consumer retrieves or composes
assets. The CloudEvents Producer emits events; a participant can perform
more than one of these roles.

#### 2.2.2. Asset Identifier

An authored asset identifier is the string between `@` delimiters in an
[OpenUSD][OpenUSD] layer reference. It identifies the artifact, not its
storage location. An authored identifier can be an absolute path or URI.

The Version's `assetidentifier` stores the normalized identifier in its
owning Group, not the assigned `usdassetid`. For a layer-relative reference,
apply [OpenUSD's layer-relative path rules][OpenUSD layer anchor] using the
referring layer's location in the Group's logical layout, then express the
path relative to the Group. Do not anchor it to the layer's retrieval URL
or cache location. Remove a leading `./` and preserve subpaths and
package-relative selectors.

For example, `@./pump.usda@` identifies `pump.usda` from a layer at the
Group root, `east/pump.usda` from `east/assembly.usda`, and
`west/pump.usda` from `west/assembly.usda`.

#### 2.2.3. Schema Plugin

A **schema plugin** is a set of files that declares USD prim types to a
Consumer at runtime. This specification is concerned with **codeless** schema
plugins, which require exactly two documents (a plugin manifest and a
generated schema) and no compiled code. A Consumer that retrieves and
registers both can browse and author a vendor's prim types with full fidelity
instead of degrading them to untyped prims.

### 2.3. Asset Container Group

An **Asset Container Group** is a container for the USD assets that make up one
composable unit: a root layer together with the sublayers, references,
payloads, textures, MaterialX documents and volumes reachable from it.

Unlike the Groups of some other xRegistry domains, an Asset Container Group is
**not** an arbitrary application-defined bucket. Its membership is determined by
composition: see [Section 5.2](#52-the-dependency-closure).

### 2.4. Schema Plugin Group

A **Schema Plugin Group** is a container for the files of exactly one codeless
USD schema plugin. The Group's `name` contains the plugin name verbatim.
The Registry assigns `usdschemaplugingroupid` from that name under
[Section 5.1.1](#511-the-symbolic-identifier-construction).

## 3. OpenUSD Registry Model

The authoritative xRegistry extension model of the OpenUSD Artifact Registry
resides in the [model.json](model.json) file.

For easy reference, the JSON serialization of an OpenUSD Artifact Registry
adheres to this form:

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

The OpenUSD Artifact Registry stores artifact documents and their Version
metadata.

Implementations of this specification MAY include additional extension
attributes, including the `*` attribute of type `any`.

Groups, Resources and Versions use the [Core attributes][xRegistry
attributes]. The following sections define the OpenUSD extensions.

### 4.1. Asset Container Groups

The Group (`<GROUP>`) name for asset containers is `usdassetgroup` (singular).
The plural, used as the collection name, is `usdassetgroups`.

An Asset Container Group is a collection of USD assets that together compose
one scene unit. Every USD asset (i.e. the `usdasset` Resource) MUST reside
inside either an Asset Container Group or a Schema Plugin Group.

If the original container identifier is a legal Core ID, the Registry
MUST use it verbatim as `usdassetgroupid` and MUST reject a case-insensitive
collision rather than switching to a symbolic ID. Otherwise, it MUST use
the symbolic assignment in [Section 5.1.1](#511-the-symbolic-identifier-construction).
An implementation MUST NOT treat the Group ID as a prefix for a member's
`assetidentifier`.

The Registry MUST set the Asset Container Group's
[`name`][xRegistry name] to the original container identifier verbatim.

An Asset Container Group has one extension attribute:

- `rootlayer` — OPTIONAL, type `string`. When present in an Asset Container
  Group published for composition, it MUST equal the `assetidentifier` of
  the only member default Version marked `assetkind: RootLayer`.

For example, `rootlayer` identifies `Plant.usda` as the composition entry
point. The example omits the `usdassets` collection.

```yaml
{
  "specversion": "1.0",
  # other xRegistry top-level attributes excluded for brevity

  "usdassetgroupsurl": "https://example.com/usdassetgroups",
  "usdassetgroupscount": 1,
  "usdassetgroups": {
    "fabrikam.plant-01": {
      "usdassetgroupid": "fabrikam.plant-01",
      "name": "fabrikam.plant-01",
      "rootlayer": "Plant.usda",
      # other xRegistry Group-level attributes excluded for brevity

      "usdassetsurl": "https://example.com/usdassetgroups/fabrikam.plant-01/usdassets",
      "usdassetscount": 3
    }
  }
}
```

### 4.2. USD Asset Resources

The Resource (`<RESOURCE>`) inside of Asset Container Groups is named
`usdasset`. The plural, used as the collection name, is `usdassets`. Any single
`usdasset` is a container for one or more `versions`, each of which holds one
concrete artifact document.

The Registry MUST use the `usdassetid` assigned from the exact
`assetidentifier` under [Section 5.1](#51-asset-identifiers-and-xids).
It MUST set the Resource's [`name`][xRegistry name] to that
`assetidentifier` verbatim. The Consumer establishes identity using the
stored `assetidentifier` under
[Section 5.1.1](#511-the-symbolic-identifier-construction).

A USD Asset Version has the following extension attributes:

- `assetidentifier` — REQUIRED, type `string`. The identifier in the owning
  Group, as defined in [Section 2.2.2](#222-asset-identifier). The Publisher
  MUST derive this value from the authored asset path.

- **`assetkind`** — REQUIRED, type `string`, one of `RootLayer`, `SubLayer`,
  `Reference`, `Payload`, `Texture`, `Package`, `MaterialX`, `Volume`,
  `SchemaPlugin`, `GeneratedSchema` or `Manifest`. It records the artifact's
  **role in the composition closure**, which is orthogonal to its document
  format: a `SubLayer` and a `Reference` are both USD layers.

  Before publication for composition, the Publisher MUST verify that
  exactly one Resource in the Asset Container Group has a default Version
  with `assetkind: RootLayer`, and that `rootlayer`, if supplied, identifies
  that Version. A staged Group can be incomplete.

- `dependson` — OPTIONAL, type `array` of `string`. The Group-relative
  identifiers of the Version's directly referenced artifacts, in authored
  order. Each identifier uses [Section 2.2.2](#222-asset-identifier), not
  Core `xid` syntax. See
  [Section 5.2](#52-the-dependency-closure).

- `digest` — OPTIONAL, type `string`. The lower-case hexadecimal digest
  of the exact document bytes at the Version's `documenturl`. A digest
  for an individually described package member covers the extracted member
  bytes, not the package.

- `digestalg` — OPTIONAL, type `string`, one of `Sha256`, `Sha384` or
  `Sha512`. A Publisher that supplies a Version's `digest` MUST supply
  `digestalg`. If received Version metadata supplies `digest` but has no
  `digestalg` value under Core's [attribute rules][xRegistry attributes],
  the Consumer MUST use `Sha256` for verification. A supplied value outside
  the listed algorithms is invalid, not a request to use `Sha256`.

If a Version supplies a `digest`, the Consumer MUST compute the digest
over the retrieved bytes and compare the two values. If the values differ,
the Consumer MUST NOT use the artifact. If the Version omits `digest`, no
digest verification takes place. A digest match checks integrity, not
authenticity.

The media type of the document is carried by the core
[`contenttype`][xRegistry contenttype] attribute — for example `model/vnd.usda`,
`model/vnd.usdc`, `model/vnd.usdz+zip`, `image/png`. This specification
defines no separate media-type attribute.

If the Resource's Meta entity specifies a
[`compatibility`][xRegistry compatibility] policy, its Versions MUST
conform to that policy. Servers SHOULD use Core's default algorithm to
generate `versionid` values and its [default Version][xRegistry default
Version] algorithm to choose a default when the client has not set one.

### 4.3. Schema Plugin Groups

The Group name for schema plugins is `usdschemaplugingroup` (singular), with
collection name `usdschemaplugingroups`. The Schema Plugin Group does not have
any specific extension attributes.

The Registry MUST assign `usdschemaplugingroupid` from the plugin name using
[Section 5.1.1](#511-the-symbolic-identifier-construction) and set the Group's
[`name`][xRegistry name] to that name verbatim. The manifest declares the
plugin name in `Plugins[0].Name`.

A Schema Plugin Group SHOULD contain exactly two `usdasset` Resources: one
whose default Version has `assetkind: SchemaPlugin` and one whose default
Version has `assetkind: GeneratedSchema`. Before publication for
registration, the Publisher MUST verify that both documents are available
and that the default manifest identifies the Group under the ID rules above.
If either check fails, the Publisher MUST NOT publish the Group for
registration. These checks do not reject ordinary writes to a staged Group.
A Consumer MUST NOT register the schema if either document is unavailable
or invalid, or if the manifest does not identify the Group.

### 4.4. Schema Plugin Resources

The Resource inside of Schema Plugin Groups is also named `usdasset`, with
collection name `usdassets`. It is the **same Resource type** as in
[Section 4.2](#42-usd-asset-resources), with the same attributes and the same
identifier rules, because a plugin manifest and a generated schema are USD
artifacts like any other — they are retrieved the same way, versioned the same
way, and verified the same way. The following rules constrain the
Version's `assetkind` and `format` in a Schema Plugin Group.

The `assetkind` of the plugin manifest MUST be `SchemaPlugin` and its `format`
MUST be `USD-PlugInfo/1.0`. The `assetkind` of the generated schema MUST be
`GeneratedSchema` and its `format` MUST be `USD-GeneratedSchema/1.0`.

`rootlayer` is not defined for Schema Plugin Groups, and a Schema Plugin Group
MUST NOT contain a `usdasset` whose `assetkind` is `RootLayer`: a schema plugin
is not composed, it is registered.

### 4.5. Formats

This specification refines the
[core specification's `format`](https://xregistry.io/xreg/xregistryspecs/core-v1/docs/spec.html#format-attribute)
for use in an OpenUSD Artifact Registry by defining the format identifiers such
a Registry MUST recognize. Implementations MAY define extension format
identifiers for other artifact classes, but MUST NOT use the identifiers below
for any document that is not conformant with the corresponding specification.

The model enables [format validation][xRegistry validateformat] and
[compatibility validation][xRegistry validatecompatibility] with
[`strictvalidation: false`][xRegistry strictvalidation]. The Registry
rejects a detected violation on a write as
[`format_violation`][xRegistry format violation] or
[`compatibility_violation`][xRegistry compatibility violation], respectively.
For an unsupported format or external document bytes, the Registry
reports `formatvalidated: false` with a reason and
`compatibilityvalidated: false` under Core's
[`formatvalidated` rules][xRegistry formatvalidated]. An unsupported
compatibility strategy sets `compatibilityvalidated: false` without
changing the result of the format check. A `false` status does not mean
that a check ran and failed. For opaque artifacts, see
[Section 4.5.6](#456-opaque).

`format` describes the **document**; `assetkind` describes the artifact's
**role**. The two are orthogonal and both are meaningful: a `SubLayer`, a
`Reference` and a `Payload` are all `OpenUSD/1.0` documents, while a single
`Reference` might be a layer, a package or a MaterialX document.

#### 4.5.1. USD Layer

- Format identifier: `OpenUSD/1.0`
- Document: a USD layer in any of the crate (`.usdc`), ASCII (`.usda`) or
  generic (`.usd`) serializations, as defined by the [OpenUSD 26.11.1
  USD file format][OpenUSD file format].
- `contenttype` SHOULD be `model/vnd.usda`, `model/vnd.usdc` or
  `model/vnd.usd` as appropriate.

#### 4.5.2. USD Package

- Format identifier: `USDZ/1.0`
- Document: a `.usdz` package conformant with the
  [OpenUSD 26.11.1 USDZ specification][USDZ].
- `contenttype` SHOULD be `model/vnd.usdz+zip`.
- A package-relative identifier such as `pkg.usdz[textures/albedo.png]` is an
  `assetidentifier` like any other; see
  [Section 5.2](#52-the-dependency-closure) for how packages interact with the
  closure.

#### 4.5.3. MaterialX Document

- Format identifier: `MaterialX/1.39`
- Document: a MaterialX document (`.mtlx`) conformant with
  [MaterialX 1.39][MaterialX].

#### 4.5.4. USD Plugin Manifest

- Format identifier: `USD-PlugInfo/1.0`
- Document: an OpenUSD [`plugInfo.json`][OpenUSD plugins] plugin manifest. Apply the
  [Group name and ID rules](#43-schema-plugin-groups) to the default manifest.

#### 4.5.5. USD Generated Schema

- Format identifier: `USD-GeneratedSchema/1.0`
- Document: a USD `generatedSchema.usda` carrying
  [codeless schema definitions][OpenUSD schemas].
- Although a generated schema is syntactically a USD layer, it MUST be
  published with this format identifier rather than `OpenUSD/1.0`, because it
  is registered rather than composed.

#### 4.5.6. Opaque

- Format identifier: `Opaque/1.0`
- Document: any artifact whose internal structure this specification does not
  describe — textures, volume caches, geometry caches, sidecar manifests.
- The Version's `contenttype` identifies the media type. The Registry MUST
  NOT check opaque document bytes for format conformance. It MUST report
  [`formatvalidated: false`][xRegistry formatvalidated] and explain in
  `formatvalidatedreason` that it does not validate opaque formats. With
  compatibility validation enabled, Core also requires
  `compatibilityvalidated: false`. Neither status indicates a violation.

## 5. Relationships and Cross-References

### 5.1. Asset Identifiers and `xid`s

Core's [`xid` attribute][xRegistry xid] locates an entity relative to the
Registry root. Core's [ID rules][xRegistry ID] constrain the syntax, length
and sibling uniqueness of each ID in that path. A Group-relative asset
identifier such as `textures/albedo.png` is not a legal Core ID.

The Resource's `usdassetid` is assigned from its `assetidentifier` under
[Section 5.1.1](#511-the-symbolic-identifier-construction).
Its `xid` has the form `/<GROUPS>/<GID>/usdassets/<RID>`, where
`<GROUPS>` is `usdassetgroups` or `usdschemaplugingroups`, `<GID>` is the
owning Group's ID, and `<RID>` is `usdassetid`. A Consumer MUST NOT try to
recover `assetidentifier` by reversing the symbolic ID construction.

#### 5.1.1. The Symbolic Identifier Construction

A symbolic assignment uses a candidate `C` and at most one distinct
fallback `F`. For a Resource, their source is the exact normalized
`assetidentifier` from [Section 2.2.2](#222-asset-identifier). For a Group
that uses symbolic assignment, the source is its exact mandatory `name`.

Derive the labels as follows:

1. For an absolute URI with an authority, take the host, port if present,
   and URI path split on `/`. Discard the scheme, user information, query
   and fragment. For a URN, use no authority and split the source on `:`.
   Otherwise, use no authority and split the source on `/`.
2. Reverse the host's `.`-separated labels (`example.org` becomes `org`,
   `example`), then append the port if present.
3. Percent-decode each path segment after splitting, discard empty
   segments, and append the remaining segments to the authority labels.
4. Normalize each label: replace every run of characters outside
   `A-Z a-z 0-9 _ . -` with a single `-`; collapse runs of `-` and runs of `.`;
   strip leading and trailing `-` and `.`; discard a label that becomes empty.
   Preserve letter case.
5. Join the surviving labels with `.`. If none survives, use `_` as the
   sole label.

The suffix is `.` followed by the first eight lower-case hexadecimal
characters of the SHA-256 hash of the UTF-8 bytes of the exact source
string. Do not hash the candidate ID, percent-decoded string, extracted
package member, canonicalized URI, document bytes or artifact URL.

To leave room for the suffix, drop trailing labels until the joined
result is at most 119 characters. Do not split a normalized label at its
literal dots or drop the first label. If the first label exceeds 119
characters, keep its first 119 characters and strip trailing `-` or `.`.

If the joined result of step 5 is at most 128 characters, `C` MUST be that
result unchanged. Otherwise, `C` uses the shortened labels followed by
the suffix. `F` always uses the same labels shortened to at most 119
characters followed by the suffix. This rule also applies when a collision
requires a suffix for a candidate of 120 through 128 characters. If `C`
uses the shortened form, `F` equals `C`; there is no second location.

**Stable assignment.** Compare sibling IDs case-insensitively and source
strings exactly, without case folding or further decoding. Sibling state
includes published bindings and explicit reservations for other sources in
the same collection and transaction.

1. Retain the binding for an already published exact source, even if the
   sibling that originally occupied `C` is deleted. The binding MUST remain
   stable across Versions and restarts. A retained symbolic ID MUST be that
   source's exact `C` or `F`. The Registry MUST reject inconsistent bindings
   and MUST NOT rename an existing entity to make room or rebind an existing
   ID to a different source. When a Core Resource alias changes its target,
   it MUST preserve its exact `assetidentifier`.
2. For a new source, the Publisher MUST reserve `C` if it does not collide
   and otherwise reserve `F` if distinct and free. The Registry MUST check
   the final reservations and existing bindings atomically and MUST reject
   duplicate bindings for an exact source in the same collection.
   Publication order can determine who first owns `C`. JSON member order
   MUST NOT decide the assignment or rearrange published IDs.
3. If `C` collides and there is no distinct, free `F`, the Registry MUST
   reject the assignment. It MUST NOT overwrite a sibling, append another
   suffix, or choose another ID. A conflicting concurrent reservation
   requires a new consistent sibling state before retrying.

These rules define the result of publication, not a reservation protocol or
a new error code. For example, each row starts with the specified bindings:

| Exact source | Existing `id -> source` bindings | `C` | Assignment |
|---|---|---|---|
| `a/b` | None | `a.b` | `a.b` |
| `a.b` | `a.b -> a/b` | `a.b` | `a.b.2e7336dc` |
| `a%2Fb` | `a-b -> a-b` | `a-b` | `a-b.771723a6` |
| `pump` | `Pump -> Pump` | `pump` | `pump.0b203c46` |
| `a.b` | `a.b.2e7336dc -> a.b` | `a.b` | Retain `a.b.2e7336dc` |
| `a.b` | `a.b -> a/b`; `a.b.2e7336dc -> a.b.2e7336dc` | `a.b` | Reject |

The last row shows that a fallback can collide with another source's
ordinary candidate. For a source of 120 copies of `a`, `C` contains all
120 characters; `F` contains 119 copies followed by `.2f3d3354`.

**Bounded lookup.** A Consumer resolving an authored reference MUST use
the following procedure within one selected Group and consistent Registry
context:

1. Normalize the reference in its layer context under
   [Section 2.2.2](#222-asset-identifier) and compute `C`. Read metadata
   at `C` using the binding's Resource metadata representation, such as
   HTTP `$details`. Computing an ID does not authorize or acquire metadata
   or artifact bytes. When a metadata read is needed, it MUST be explicitly
   authorized in the selected Registry context.
2. If the read returns metadata, validate that the response identifies the
   addressed `usdassetid` with its exact case and contains a nonempty,
   normalized `assetidentifier`. For a Core alias, validate the alias's
   Resource ID, not its target's.
   Compare the returned `assetidentifier` exactly with the normalized input.
   If they match, return that Resource. Neither `name` nor the ID alone
   establishes identity.
3. Only a confirmed absence at `C` or well-formed metadata at `C` for a
   different `assetidentifier` permits reading `F`, if distinct. A retained
   fallback can outlive the original occupant of `C`. A sibling with ID
   `Pump` collides with `pump` at assignment but is absent from an exact
   lookup of `pump`. A response that returns `Pump` to that lookup is
   invalid, not evidence of absence. Validate `F` as in step 2.
4. If the permitted locations are absent or identify other assets,
   resolution finds no match. A malformed or incomplete response, denied
   access, transport failure, or other read error stops resolution. The
   Consumer MUST NOT treat such a result as absence.

The Consumer MUST NOT probe any other location or search the Group for a
match. It MUST apply finite limits to source bytes, total metadata
bytes and parsing work across the lookup, including both locations if
used. It MUST support cancellation. Neither a cancelled lookup nor one
that exceeds a limit establishes absence.

An implementation MAY use an internal index if it preserves the observable
behavior of this procedure, including the order of the checks, authorization
and errors. An authored reference does not trigger Group discovery. When
addressing a symbolic Group by its original name, the analogous lookup
checks the exact Group ID and `name`. A legal Core container ID has only its
verbatim location.

| Direction | Operation |
|---|---|
| Authored `@X@` in a layer of the selected Group → Resource | Derive the Group-relative identifier and validate metadata at `C` and, if permitted, at `F` under that Group's `usdassets` collection. |
| `usdassetid` → Group-relative identifier | Read the Resource's default Version `assetidentifier` or retrieve the Version selected for the operation. |

For example, consider paths authored from the root of `fabrikam.plant-01`,
with no existing bindings and all candidates free. The last row gives the
ID for a path anchored to `models/main.usda` instead of the container root.

| Authored | `assetidentifier` | `usdassetid` | `name` |
|---|---|---|---|
| `@./pump.usda@` | `pump.usda` | `pump.usda` | `pump.usda` |
| `@textures/albedo.png@` | `textures/albedo.png` | `textures.albedo.png` | `textures/albedo.png` |
| `@pkg.usdz[tex/a.png]@` | `pkg.usdz[tex/a.png]` | `pkg.usdz-tex.a.png` | `pkg.usdz[tex/a.png]` |
| `@./pump.usda@` in `models/main.usda` | `models/pump.usda` | `models.pump.usda` | `models/pump.usda` |

Conflating the identifier with the id would break relative resolution. A
Consumer that caches artifacts locally places each one at the relative path
given by its `assetidentifier`. This lets a sibling layer resolve an authored
reference such as `@./pump.usda@`. A cache organized by `usdassetid` does not
preserve that layout.

### 5.2. The Dependency Closure

The Publisher SHOULD publish an Asset Container Group whose default
Versions make available the root layer and every artifact transitively
reachable from it. This includes sublayers, references, payloads, textures,
MaterialX documents and volumes.

If a default Version supplies `dependson`, the Publisher MUST verify
before publication that each listed identifier identifies an artifact
reachable within the same Group. For each selected Version's `dependson`
identifier, the Consumer checks for a matching Resource or an available
member inside a package in the Group. Group membership alone does not
establish that the closure is complete.

Two rules keep the closure decidable:

- If a `Package` contains a referenced member, the Consumer MUST accept the
  available member without requiring a separate Resource for the member.
  A Publisher can expose an individual member so that a Consumer can
  retrieve the member without retrieving the whole package.
- **A member published without its package** is an ordinary artifact and is
  subject to the ordinary closure rule.

Some composition arcs are not discoverable by inspecting the artifacts. A
Publisher can compose a scene by authoring references at runtime, in which case
no stored layer contains the corresponding `@...@` string. `dependson` is
authoritative in such cases, and an implementation that derives the closure by
scanning documents alone will under-report it.

### 5.3. Federation

A Publisher can reference an artifact without copying its bytes:

- Use the Resource's Meta entity [`xref`][xRegistry xref] for a same-typed
  Resource in the same Registry. The Registry resolves the target under
  Core's [cross-reference rules][xRegistry cross references]. The alias
  cannot override the target's `digest`.
- To link to bytes outside the Registry, use the Version's `usdasseturl`.
  The Consumer retrieves the bytes at the Version's `documenturl`, which
  Core sets to the external URL in this case.

Federation relies on the identifier rules in
[Section 5.1](#51-asset-identifiers-and-xids). A plant-level registry can
describe a turbine supplied by a vendor and delegate the bytes to the vendor's
own registry, without copying the vendor's content or requiring either party
to re-author the scene: the authored `@turbine.usda@`
resolves to the same `assetidentifier` in both registries, and only the hosting
changes.

Consequently:

- An `assetidentifier` MUST be stable across federated registries. A federating
  registry MUST NOT rewrite the identifiers of artifacts it delegates, because
  a rewritten identifier no longer matches what the referencing layer authored.
- A `dependson` entry that resolves to a delegated artifact is satisfied. The
  closure rule of [Section 5.2](#52-the-dependency-closure) is about
  *describability*, not about *hosting*.
- If a Publisher advertises `digest` on a Version with an external
  `usdasseturl`, the Publisher MUST verify the bytes at that URL first.

A Consumer MAY stop consulting resolvers after it resolves an artifact.
If the Consumer cannot retrieve the document bytes, it has not resolved
the artifact for composition, even if it retrieved the Version metadata.

### 5.4. Asset Resolution

For an authored reference, the Consumer uses the bounded metadata lookup in
[Section 5.1.1](#511-the-symbolic-identifier-construction) in the selected
Group. Only after establishing the Resource's identity does the Consumer
retrieve the selected Version's artifact under
[Section 1.4](#14-document-store), subject to the applicable authorization and
integrity rules. An artifact retrieval or integrity failure does not permit
another lookup at the fallback location.

A Consumer composing a scene from an Asset Container Group checks the
default Versions as follows:

1. The Consumer MUST verify that exactly one default Version has
   `assetkind: RootLayer`. If the check fails, the Consumer MUST report
   that there is no unique root and stop root selection. When the Group
   supplies no `rootlayer` value, the sole root Version supplies the root.
   If the Group supplies a `rootlayer` value but it does not identify that
   Version, the Consumer MUST report an invalid root reference and MUST
   NOT substitute another root.
2. The Consumer MUST check the closure using `dependson` where supplied
   and the package rules in [Section 5.2](#52-the-dependency-closure).
   A missing dependency prevents the Consumer from reporting a complete
   closure.
3. The Consumer SHOULD retrieve each artifact using the selected Version's
   `documenturl`. If that Version supplies a `digest`, the Consumer MUST
   verify it as specified in [Section 4.2](#42-usd-asset-resources).
4. When caching artifacts for composition, the Consumer SHOULD place each
   one at the relative path given by its `assetidentifier`, so the
   authored relative references resolve.
5. The Consumer SHOULD open the root layer using the resolved dependencies.

### 5.5. OpenUSD Registry to Schema Registry

This section is informative.

A generated schema declares USD prim types. Where the same types are also
described in an xRegistry [Schema Registry][xRegistry Schema] — for example
because they were derived from a data model published there — the two MAY be
cross-referenced by a deployment-defined extension attribute on the
`usdasset` Version, where the Registry model permits that attribute.

This specification does not require such a correspondence to exist. A codeless
schema plugin is self-sufficient: a Consumer registers it and reads the scene.

### 5.6. OpenUSD Registry to Endpoint Registry

This section is informative.

A USD scene is often static geometry whose attributes are driven by live data
at runtime. Where that data is delivered by an endpoint managed by an xRegistry
[Endpoint Registry][xRegistry Endpoint], an implementation MAY correlate the two
so that a Consumer retrieving a scene can also discover how to animate it. This
specification defines no correlation mechanism.

### 5.7. Descriptor Provisioning

The [CloudEvents OpenUSD extension] defines the portable `usdasset`
property. Producers and Consumers can agree which asset names to
use for an event stream. The [Descriptor Registry](../descriptor/spec.md)
stores and versions that metadata. This artifact registry provides the
linked asset representation.

A Publisher linking an artifact from a Descriptor MUST set the
`usdasset.<name>.url` member to the absolute, fragment-free HTTP(S) URL of
the artifact document. Use the selected asset Version's `documenturl`
when the asset comes from this Registry. The Publisher MUST make REQUIRED
linked assets available before publishing the Descriptor for use and
retain the selected representations for the intended replay period.
Descriptor and asset versioning are independent.

Consumers MUST apply their authorization and retrieval policies to the
linked assets and their dependencies. Selecting a fixed asset Version
does not select Versions of its dependencies. A Consumer reproducing the
original stage needs the dependency representations used for that stage.
If any of those representations cannot be resolved, the Consumer MUST NOT
report exact replay. Deployments can retain those representations
separately; this specification does not guarantee exact stage replay.

## 6. Security

Like the [xRegistry Core][xRegistry Core] specification, this specification
does not explicitly address authentication or authorization levels of users,
nor how to securely protect the APIs.

Implementations are expected to use authentication and authorization
mechanisms appropriate to the application domain and deployment environment.
They MAY use OAuth 2.0, OpenID Connect, API keys, or other suitable mechanisms.

For authorization, the `usdassetgroup` and `usdschemaplugingroup` concepts
provide a natural boundary, where users can be granted access to specific
Groups and therefore to the artifacts they contain. Authorization to read
an Asset Container Group does not establish that it contains a complete
dependency closure or grant access to external documents.

Operators SHOULD be aware of three domain-specific considerations:

- **Artifacts are intellectual property.** A USD layer is engineering data:
  geometry, tolerances, materials and plant topology. Read authorization
  matters at least as much as write authorization, which is the opposite of the
  emphasis in some registry domains.
- **A digest is integrity, not authenticity.** A digest match checks the
  bytes against the selected Version's `digest`. It does not establish
  who authored the artifact. Deployments needing provenance SHOULD carry a
  signature outside this specification's protocol.
- **Retrieval is composition.** A Consumer that opens a retrieved root layer
  will follow its composition arcs, and a maliciously authored layer can direct
  a resolver at unintended locations. A Consumer SHOULD confine resolution to
  the registry and its declared federation links rather than allowing arbitrary
  resolution from authored strings.

---

[OpenUSD]: https://github.com/PixarAnimationStudios/OpenUSD/blob/v26.11.1/docs/intro.rst
[OpenUSD file format]: https://github.com/PixarAnimationStudios/OpenUSD/blob/v26.11.1/pxr/usd/sdf/usdFileFormat.h
[OpenUSD layer anchor]: https://openusd.org/release/api/layer_utils_8h.html#a855f23ef600c8cbd45687743e1f165ab
[OpenUSD plugins]: https://github.com/PixarAnimationStudios/OpenUSD/blob/v26.11.1/pxr/base/plug/registry.h
[OpenUSD schemas]: https://github.com/PixarAnimationStudios/OpenUSD/blob/v26.11.1/docs/tut_generating_new_schema.rst
[USDZ]: https://github.com/PixarAnimationStudios/OpenUSD/blob/v26.11.1/docs/spec_usdz.rst
[MaterialX]: https://github.com/AcademySoftwareFoundation/MaterialX/blob/v1.39.4/documents/Specification/MaterialX.Specification.md
[xRegistry Core]: ../../../core/spec.md
[xRegistry Endpoint]: https://xregistry.io/xreg/xregistryspecs/endpoint-v1/docs/spec.html
[xRegistry Message]: https://xregistry.io/xreg/xregistryspecs/message-v1/docs/spec.html
[xRegistry Schema]: https://xregistry.io/xreg/xregistryspecs/schema-v1/docs/spec.html
[xRegistry attributes]: ../../../core/spec.md#attributes-and-extensions
[xRegistry extensions]: ../../../core/spec.md#extensions
[xRegistry ID]: ../../../core/spec.md#singularid-id-attribute
[xRegistry xid]: ../../../core/spec.md#xid-attribute
[xRegistry name]: ../../../core/spec.md#name-attribute
[xRegistry self]: ../../../core/spec.md#self-attribute
[xRegistry ancestorid]: ../../../core/spec.md#ancestorid-attribute
[xRegistry contenttype]: ../../../core/spec.md#contenttype-attribute
[xRegistry documenturl]: ../../../core/spec.md#documenturl-attribute
[xRegistry document views]: ../../../core/http.md#resource-metadata-vs-resource-document
[xRegistry compatibility]: ../../../core/spec.md#compatibility-attribute
[xRegistry version-ids]: ../../../core/spec.md#version-ids
[xRegistry default Version]: ../../../core/spec.md#default-version-of-a-resource
[xRegistry hasdocument]: ../../../core/model.md#groupsstringresourcesstringhasdocument
[xRegistry validateformat]: ../../../core/model.md#groupsstringresourcesstringvalidateformat
[xRegistry validatecompatibility]: ../../../core/model.md#groupsstringresourcesstringvalidatecompatibility
[xRegistry strictvalidation]: ../../../core/model.md#groupsstringresourcesstringstrictvalidation
[xRegistry formatvalidated]: ../../../core/spec.md#formatvalidated-attribute
[xRegistry format violation]: ../../../core/spec.md#format_violation
[xRegistry compatibility violation]: ../../../core/spec.md#compatibility_violation
[xRegistry unknown attribute]: ../../../core/spec.md#unknown_attribute
[xRegistry xref]: ../../../core/spec.md#xref-attribute
[xRegistry cross references]: ../../../core/spec.md#cross-referencing-resources
[CloudEvents OpenUSD extension]: https://github.com/cloudevents/spec/pull/1421
