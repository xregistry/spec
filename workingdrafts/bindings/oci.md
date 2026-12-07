# xRegistry OCI Binding - Working Draft

<!-- words: OCI DAG DAGs artifactType mediaType schemaVersion -->
<!-- words: modelresolved formatversion hasdocument ximportresources -->
<!-- words: offline-complete bytewise config configs shards sharding -->
<!-- words: unsharded referrers sha256 xref xid xids jsonschema -->
<!-- words: compatibilityvalidated docx federationerror federationprofiles fileid formatvalidated imagelayoutversion namespace opencontainers py readme reparse reserialized standalone symlink -->
<!-- words: resolvedmodelsource -->
<!-- words: registryconfig registrymetadata sequencediagram versionconfig -->
<!-- words: dockerfile emptygroups prebuilt tarball workflow workflows -->

## Abstract

This working draft defines version 1 of an Open Container Initiative (OCI)
snapshot format and a native,
read-only federation binding for xRegistry. It supplements
[Core](../../core/spec.md), the [model language](../../core/model.md) and
the [shared federation contract](../federation/spec.md). The format is an
unreleased proposal, not a released Core feature or a container image format.

One OCI image index identifies the selected complete Registry snapshot.
Nested standard image indexes describe its Registry, Group, Resource and
collection containment. Image manifests reference portable metadata configs
and independently addressable Version document blobs. Ordinary OCI
descriptor edges reach all REQUIRED content. A descriptor names a child
object by its media type, digest, and byte length. It is not the child
object itself.

## Table of Contents

- [1. Scope and Notation](#1-scope-and-notation)
  - [1.1. Motivation and Example](#11-motivation-and-example)
- [2. Advertisement and Root Selection](#2-advertisement-and-root-selection)
- [3. Media Types and Descriptor Rules](#3-media-types-and-descriptor-rules)
- [4. Containment and Range Shards](#4-containment-and-range-shards)
- [5. Metadata and Documents](#5-metadata-and-documents)
- [6. Native Read Operations](#6-native-read-operations)
  - [Example: Retrieve One Version](#example-retrieve-one-version)
- [7. Production and Publication](#7-production-and-publication)
- [8. Errors and Security](#8-errors-and-security)
- [9. Conformance and Examples](#9-conformance-and-examples)
  - [Example Inventory and Pins](#example-inventory-and-pins)
- [10. References](#10-references)

## 1. Scope and Notation

The key words "MUST", "MUST NOT", "REQUIRED", "SHALL", "SHALL NOT",
"SHOULD", "SHOULD NOT", "RECOMMENDED", "MAY", and "OPTIONAL" are to be
interpreted as described in [RFC 2119][rfc2119].

This profile uses OCI Image Specification **v1.1.1** and Distribution
Specification **v1.1.1**. The Image Specification states that implementations
SHOULD support nested indexes. Within this profile, producers, resolvers,
and copy tools MUST support them. This requirement does not imply
support for the format in every OCI client or container runtime.

An OCI registry service stores artifacts; it is not the xRegistry Registry
entity. One OCI repository can hold many snapshots, including snapshots
from different Registries. An xRegistry `versionid`, an OCI tag, a Version
manifest digest, and the snapshot root digest identify different things.
They are not interchangeable, and an XID alone does not identify an entity
across Registries.

Consuming a Package is read-only. Constructing and publishing a Package are
separate operations. This binding does not define write-through,
replication, synchronization, delta replay, arbitrary domain-document
dependency discovery or conflict resolution. An xRegistry HTTP facade is
OPTIONAL and MUST separately conform to [the HTTP binding](../../core/http.md).

### 1.1. Motivation and Example

OCI artifact stores distribute immutable, content-addressed data. This
binding represents a Registry as an ordinary OCI descriptor graph. A
publisher can copy and distribute its metadata and documents together.
A consumer follows that graph to retrieve one Version without downloading
every payload.

For example, `oci://registry.example.org/team/catalog` with
`reference: "release-1"` selects a Registry snapshot. The resolver looks up
that tag once, pins the root digest and walks the typed path for
`/dirs/main/files/sample/versions/v1`. Metadata comes from the Version
manifest's config. The document bytes come from its separate layer.

A consumer can read the OCI snapshot directly, or a federating API server
can read it as a source for its consumer-facing API. Both arrangements
follow the [shared hosting models](../federation/spec.md#design-hosting-models).
The repository locates the snapshot without defining the Registry's XID
namespace. A pinned read is unaffected by new publications.

The following figure separates the index hierarchy from metadata configs
and document blobs. The hierarchy box includes the Group, Resource,
collection-directory and range-shard indexes described in Section 4, along
with their metadata manifests.

```mermaid
flowchart TD
    Root["Registry snapshot root (OCI index)"]
    RegistryMetadata["Registry metadata manifest"]
    RegistryConfig["Config blob: Registry metadata and model"]
    Hierarchy["Index hierarchy: Groups, Resources and Versions"]
    Version["Selected Version manifest"]
    VersionConfig["Config blob: Version metadata"]
    Document["Layer blob: exact document bytes"]
    Root --> RegistryMetadata
    RegistryMetadata --> RegistryConfig
    Root --> Hierarchy
    Hierarchy --> Version
    Version --> VersionConfig
    Version --> Document
```

Figure 1 (informative): the snapshot's descriptor edges connect metadata
and document bytes. The layer is not a nested container image.

## 2. Advertisement and Root Selection

An advertisement uses the shared `federationprofiles` entry shape:

```json
{
  "binding": "oci",
  "endpoint": "oci://registry.example.org/team/catalog",
  "priority": 10,
  "parameters": {
    "reference": "release-1"
  }
}
```

`endpoint` MUST have the form `oci://host/repository`, with an OPTIONAL
port on the host. This is an advertisement locator, not an HTTP API URL.
The repository name MUST be nonempty and obey the Distribution repository
grammar. The endpoint MUST NOT contain credentials, a tag, an `@digest`,
a query, or a fragment.

`parameters.reference` is REQUIRED and MUST be either a Distribution tag
(at most 128 characters) or
`sha256:` followed by exactly 64 lowercase hexadecimal digits.

Version 1 defines no other parameters. Unknown parameters on a selected
entry produce `unsupported_operation`.

The [advertisement schema](schemas/oci-profile.schema.json) supplements
the shared advertisement rules. URI authority and security checks remain
necessary. Priority and caller selection use the shared contract.

### 2.1. Distribution selection

The advertised locator maps to the HTTPS Distribution repository
`https://registry.example.org/v2/team/catalog`. The following rules use
Distribution API paths; Section 2.2 defines selection from a local OCI
layout.

The resolver MUST request the selected reference at
`/v2/<repository>/manifests/<reference>` using the `Accept` rules in
[Section 6](#6-native-read-operations). The returned object MUST be a
Registry index as defined in Section 4, not a flat inventory, Version manifest,
layout index, or collection index.

The resolver MUST compute SHA-256 over the exact returned bytes. If the
reference is a digest, the resolver MUST compare the computed digest with
it. If the reference is a tag, the resolver MUST retain the computed digest
as the snapshot pin before traversing any child.

All subsequent requests in the operation MUST use descriptor digests
without resolving the tag again. The selected state remains unchanged if
the tag moves. A missing descendant MUST NOT trigger a retry at a newer
root.

If the response includes a SHA-256 `Docker-Content-Digest` header, its value
MUST agree with the bytes. The resolver still computes the digest itself;
the header does not replace that check. An absent header is not an error.
A different supported digest algorithm in the header is verified
independently and does not replace the profile's SHA-256 pin.

### 2.2. Image layout selection

A local layout uses OCI's `oci-layout`, `index.json` and
`blobs/sha256/<hex>` paths. `imageLayoutVersion` MUST be `1.0.0`.
The layout's `index.json` provides an entry point rather than the Registry
snapshot itself. It MAY list several roots and unrelated OCI artifacts.
Every index, including this entry point, MUST satisfy the bounds in
Section 4. The entry point need not list every blob stored in the layout.

To advertise a snapshot root for tag or unqualified selection, a layout
entry descriptor MUST use the standard index media type and
`artifactType: application/vnd.xregistry.registry.v1+json`. Its OPTIONAL
`org.opencontainers.image.ref.name` annotation supplies its tag. This
annotation MUST NOT be used as Version identity or on internal edges.
Profile-specific edge annotations are not REQUIRED on layout entries.

A tag selects among only the entries with that tag, the standard index
media type, and the Registry `artifactType` specified above. No eligible
entry produces `not_found`. More than one eligible entry produces
`ambiguous`, even if the entries name the same digest. The resolver MUST
select the sole eligible entry and MUST NOT try another entry if that
entry fails byte verification or Registry index kind checks. A digest can
select a stored Registry index directly, including one not advertised in
`index.json`.

If an interactive tool offers unqualified selection, it MUST select only
when exactly one distinct eligible Registry root digest is advertised.
Zero is `not_found`, and more than one is `ambiguous`. Advertisements
themselves always have an explicit reference.

After selection, the resolver MUST verify the root's bytes and Registry
index kind and retain its digest. This check is not a full closure audit.
It MUST NOT merge different roots. Extra blobs and other roots are outside
the selected root's closure. These rules also govern the File binding's
`layout: oci-layout` mode.

## 3. Media Types and Descriptor Rules

The following identifiers are proposed by this unreleased draft. Their
use here does not claim IANA registration.

| Object | `mediaType` | `artifactType` |
| --- | --- | --- |
| Registry index | `application/vnd.oci.image.index.v1+json` | `application/vnd.xregistry.registry.v1+json` |
| Group index | Same standard index type | `application/vnd.xregistry.group.v1+json` |
| Resource index | Same standard index type | `application/vnd.xregistry.resource.v1+json` |
| Collection directory index | Same standard index type | `application/vnd.xregistry.collections.v1+json` |
| Collection index | Same standard index type | `application/vnd.xregistry.collection.v1+json` |
| Metadata manifest | `application/vnd.oci.image.manifest.v1+json` | `application/vnd.xregistry.metadata.v1+json` |
| Version manifest | Same standard manifest type | `application/vnd.xregistry.version.v1+json` |
| Entity config blob | `application/vnd.xregistry.entity.v1+json` | Not applicable |
| Opaque document blob | `application/vnd.xregistry.document.v1` | Not applicable |
| Unused layer placeholder | `application/vnd.oci.empty.v1+json` | Not applicable |

All indexes and manifests in the selected Registry graph MUST set
`schemaVersion: 2`, the indicated
`mediaType`, and the indicated `artifactType`. Their annotations MUST
include `io.xregistry.oci.version: "1"`, `io.xregistry.oci.kind`, and
`io.xregistry.oci.xid`. The kind is `registry`, `group`, `resource`,
`collections`, `collection`, `meta`, or `version`, as appropriate.
Metadata manifests use the kind of the entity they describe.

Every internal descriptor MUST contain `mediaType`, `digest`, `size`,
and string-valued annotations `io.xregistry.oci.role` and
`io.xregistry.oci.xid`. The XID is the target entity or collection path.
For collection directories it is the owning entity's XID. A shard
retains its routing index's XID. A config, document, or empty layer
descriptor retains its owning entity's XID.

Internal descriptors MUST use SHA-256 and the exact byte length, including
JSON whitespace and any final newline. They MUST NOT use `urls`, `data`,
or `platform`. Blobs MUST be available in the same repository or layout,
even for tiny placeholders. An OPTIONAL descriptor `artifactType` MUST
agree with the referenced index or manifest.
Consumers MUST verify both size and digest before interpreting content.

Descriptor roles have these exact meanings:

| Role | Edge and target |
| --- | --- |
| `metadata` | Entity index to its metadata manifest |
| `meta` | Resource index to its Meta metadata manifest |
| `collections` | Entity index to its collection directory |
| `collection` | Directory leaf to one collection index |
| `entity` | Collection leaf to Group/Resource index or Version manifest |
| `shard` | Routing branch to a range shard of the same routing kind |
| `config` | Manifest to the portable entity config |
| `document` | Version manifest to the exact domain-document bytes |
| `empty` | Manifest to the unused-layer placeholder |

`root` MAY annotate a layout entry, but is not an internal containment
role. A descriptor's role, media
type, XID, and target kind MUST agree. An unknown internal role is an
invalid role, not an edge that a reader can elect to skip.

Only the seven annotation suffixes `version`, `kind`, `xid`, `role`,
`mode`, `lower`, and `upper` are defined in `io.xregistry.oci.`.
A consumer MUST reject unknown keys in that namespace in version 1.

Other OCI annotations MAY be included but MUST NOT carry REQUIRED
containment, model, labels, or other authoritative entity metadata. Configs
store the full metadata; stringified JSON annotation values do not replace
them. Annotation keys and string values also follow OCI's annotation rules.

OCI's `subject` descriptor associates an artifact with another object;
it does not express a containment edge. `subject` MUST NOT be used in the
REQUIRED snapshot graph. OPTIONAL
provenance and signatures can be separate artifacts associated with the
root through `subject` and referrers. They are not prerequisites for
enumerating or reading the snapshot and are not automatically copied
with ordinary containment.

## 4. Containment and Range Shards

The following structure shows one path to an embedded Version document.
The surrounding rules also cover empty collections, aliases that store no
Version subtree, and manifests with a placeholder instead of document bytes.

```text
Registry index
  metadata -> Registry metadata manifest -> config
  collections -> directory index [possibly range-sharded]
    collection -> Group collection index [possibly range-sharded]
      entity -> Group index
        metadata -> Group metadata manifest -> config
        collections -> directory index [possibly range-sharded]
          collection -> Resource collection index [possibly range-sharded]
            entity -> Resource index
              metadata -> Resource metadata manifest -> config
              meta -> Meta metadata manifest -> config
              collections -> directory index
                collection -> versions index [possibly range-sharded]
                  entity -> Version manifest
                    config -> Version metadata config
                    document -> exact bytes
```

Each arrow represents a standard OCI `manifests[]`, `config` or `layers[]`
descriptor edge. Storing a digest in a custom JSON field does not create
such an edge. A manifest MUST NOT hide child manifests inside its data
layers.

A Registry or Group index MUST contain, in order, exactly one `metadata`
descriptor and one `collections` descriptor. A Resource index MUST
contain, in order, `metadata`, `meta`, and `collections`. Thus entity
indexes remain constant-sized even when the model defines many child
collection types. Configs store all metadata for these entities.

A directory has kind `collections`. Its leaf entries use role
`collection` and are keyed by full collection paths. Registry directories
contain exactly the Group collections in the model. Group directories
contain exactly the Resource collections in the resolved model, including
imports and empty collections.

A normal Resource directory contains exactly its `versions` collection.
An `xref` Resource has an empty directory because its target's Versions
are not stored again under the source identity.

A collection has kind `collection`. Its leaf entries use role `entity`.
All are immediate children of that collection's typed path. For example,
`/dirs/main/files` contains Resource indexes, while
`/dirs/main/files/report/versions` contains Version manifests. There MUST
be exactly one entry per entity. Paths retain type names as well as IDs.
Neither ID-only keys nor case-folded keys are sufficient.

### 4.1. Bounds and ordering

**Every index MUST have at most 256 `manifests` descriptors and at most
1,048,576 encoded JSON bytes. Both limits apply independently.** The
descriptor count includes metadata and control descriptors as well as entity
entries. Both limits apply to routing indexes and the layout entry-point
index. The byte limit applies to the exact UTF-8 representation used for
the digest, including whitespace, annotations and any final newline.
A character count or reserialized estimate cannot replace that measurement.

A producer MUST split a routing index before exceeding either limit.
It MAY also shard smaller indexes. If an individual entry or fixed entity
index cannot fit, the outcome is `limit_exceeded`; data cannot be silently
dropped. The 256-descriptor limit does not cap collection size. Additional
routing levels support arbitrarily large finite collections. A consumer
MAY impose separately reported depth, total-byte or object-count policy
limits.

Routing keys are complete Core XIDs or collection paths in the canonical
encoding below. Once encoded, compare them case-sensitively and
lexicographically over UTF-8 bytes, without further decoding, Unicode
normalization, or locale collation. In the referenced
Core version, the ID grammar makes these keys ASCII. Consequently, `A`
precedes `a` and `v10` precedes `v2`. Labels do not determine routing keys.

Before this byte comparison, the serialized keys MUST use the following
canonical URI-component encoding. Validate percent escapes and decode each
component exactly once as strict UTF-8, then validate the decoded Core type,
identifier and hierarchy.

Emit ASCII unreserved characters literally and percent-encode every other
allowed component character using uppercase
hexadecimal. Under the current Core ID grammar, `:` is therefore `%3A` and
`@` is `%40`. Type names and the fixed `meta` and `versions` components are
emitted literally. Case-sensitive entity identity MUST be preserved. No
case folding, a second decoding pass, or Unicode normalization is permitted.

This encoding is REQUIRED for every `io.xregistry.oci.xid` on an internal
descriptor, index or manifest, and every finite `lower` or `upper` boundary.
A consumer MUST reject a consumed noncanonical annotation as `invalid_package`,
not probe alternative serialized spellings or rewrite the verified object.

A caller's XID selector MUST be validated and canonicalized once before
routing, retaining the original requested identity separately from the
selected config's serialization. URI-equivalent selectors then follow the
same one-interval-per-level lookup.

Portable config `entity.xid` and Meta `xref` MAY retain another valid,
URI-equivalent spelling. The decoded `entity.xid` MUST agree with the
config's canonical descriptor identity. A Meta's `xref` identifies the
target Resource, not the Meta's own descriptor. Original config bytes
determine its digest and MUST NOT be rewritten during a read.

JSON map keys and document-local pointers use decoded IDs. Producers MUST
reject duplicate decoded sibling identities, including Core's case-insensitive
sibling collisions. Domain URLs, document base/origin and domain-document
bytes are not subject to this routing-key encoding.

A layout containing noncanonical graph annotations requires explicit migration
or regeneration, with new digests propagated to its root. A producer MUST NOT
relabel it as conforming. The original layout can be retained as migration
evidence. The encoding does not prescribe a canonical JSON serialization or a
unique placement of shard boundaries.

For example, the following routing comparison is independent of JSON
serialization:

| Input or stored value | Result |
| --- | --- |
| Caller selects `/dirs/main/files/a:b` | Route with canonical key `/dirs/main/files/a%3Ab`. |
| A consumed `io.xregistry.oci.xid` contains `/dirs/main/files/a:b` | `invalid_package`, not an in-place rewrite of the hashed object. |
| Config `entity.xid` uses the URI-equivalent `/dirs/main/files/a:b` | Preserve the config bytes. Compare its decoded identity with the canonical descriptor key. |

### 4.2. Exact range representation

Every directory, collection and shard MUST carry these annotations:

| Annotation | Meaning |
| --- | --- |
| `io.xregistry.oci.mode` | `leaf` or `branch` |
| `io.xregistry.oci.lower` | Inclusive lower key. `""` means negative infinity |
| `io.xregistry.oci.upper` | Exclusive upper key. `""` means positive infinity |

The top directory or collection has range `["", "")`, meaning the whole
key space in this notation, not an empty interval. Other nonempty bounds
MUST themselves be valid keys in the routing scope. A finite lower bound
MUST be strictly less than a finite upper bound.

A **leaf** has only the appropriate `collection` or `entity` descriptors,
strictly sorted by XID. Each key MUST be at least the lower bound and
strictly below the upper bound. Duplicates are invalid even when their
descriptors are identical. An empty collection or directory MUST be an
unsharded leaf with zero descriptors and the whole-space range.

A **branch** has at least two `shard` descriptors. Every shard descriptor
MUST have `lower` and `upper` annotations equal to those on its target
index. Target kind and XID MUST equal the parent's.

The first lower bound MUST equal the parent's lower bound. The last upper bound
MUST equal the parent's upper bound. Every intervening upper bound MUST equal
the next lower bound, and MUST be finite. The descriptors MUST be ordered
by these bounds.

All shards MUST contain at least one eventual entry.
Branch and leaf entry roles MUST NOT be mixed.

For example, these two adjacent intervals route key `/dirs/m` to the
second shard:

```json
[
  {"lower": "", "upper": "/dirs/m"},
  {"lower": "/dirs/m", "upper": ""}
]
```

A boundary MAY fall between existing entity IDs. Gaps in the set of entity IDs
are ordinary. Gaps or overlaps in routing intervals are invalid. A producer
can choose each split boundary as the first key in the right-hand shard.
Split choice is not globally canonical.

A lookup follows exactly one containing interval at each level and then
selects the exact key in a leaf. If a well-formed leaf lacks the key, the
result is `not_found`. Missing shards, conflicting bounds, duplicate keys
and overlapping entries instead produce `invalid_package`.

A full validator MUST verify the complete partition and closure, rather than
only one successful lookup path. A selective reader validates the path it
consumes and cannot establish that unvisited shards are well formed or
that their objects exist and are consistent. Reporting conformance or absence
across all serialized representations requires full validation. A selective
`not_found` result covers only the canonical routed lookup.

## 5. Metadata and Documents

### 5.1. Portable entity configs

Each metadata or Version manifest has one config conforming to
[the record schema](schemas/oci-record.schema.json). This is a portable
decomposition of Core metadata, not an independent Core API response.

```json
{
  "formatversion": 1,
  "kind": "resource",
  "entity": {
    "fileid": "report",
    "xid": "/dirs/main/files/report"
  }
}
```

The `kind` MUST agree with the containing manifest and structural path.
`entity` MUST preserve Core attributes and model-defined extensions,
including nested extension values, timestamps, epochs, label maps, IDs,
Version ancestry and explicitly selected defaults.

The following storage decomposition is REQUIRED:

- `xid` and the model's singular ID attribute are present on every entity.
  A Version also has `versionid`, `ancestorid`, `isdefault`, `epoch`,
  `createdat` and `modifiedat`. A Registry or Group has `epoch`,
  `createdat` and `modifiedat`.
- A normal Meta has `epoch`, `createdat`, `modifiedat`, `readonly`,
  `defaultversionid` and `defaultversionsticky`. Its default names an
  existing Version, and `isdefault` on every Version agrees with it.
- A Resource record contains its own ID and XID, not a duplicate of the
  default Version attributes. Its Meta and Versions are separate leaves.
- Computed `self`, `shortself`, `metaurl`, `defaultversionurl`, and
  collection `url`/`count` fields are absent from records. Nested Core
  collections and `meta` are absent, since their containment is expressed
  by descriptors. These rules do not delete similarly named properties
  inside extension objects.
- `formatvalidated` and `compatibilityvalidated` are absent, as in Core
  document view. For Resource types with `hasdocument: true`, domain Documents
  are detached and MUST NOT be duplicated in the `<RESOURCE>` or
  `<RESOURCE>base64` fields of configs.

  For Resource types with `hasdocument: false`, model-admitted attributes
  with these spellings, or
  `<RESOURCE>url`, are ordinary metadata. Consumers MUST preserve and
  validate them according to their model definitions. Consumers MUST NOT drop
  them or interpret them as Document content or locators.

The config schema defines storage constraints alongside the Core model.
It does not define a separate, hand-maintained full Resource schema.
Semantic validation is needed for Core-required attributes, dynamic
singular names, model constraints and consistency with descriptors; JSON
Schema alone does not establish them.

### 5.2. Model preservation

The Registry config MUST also contain `snapshot` with value
`linked` or `offline-complete`, and `modelresolved`. Its `entity` MUST
include `specversion`, `registryid`, `model`, `modelsource` and
`capabilities`.

Capabilities MUST describe access to this read-only snapshot, not advertise
the source server's write operations or unsupported
HTTP flags as native OCI features. Other Registry metadata preserves the
captured identity and state. Capability mapping does not change its XIDs.

The config's capabilities carry the shared
[resolution-owner signal](../federation/spec.md#signaling-who-performs-resolution).
A combined view declares `federation.resolution: "producer"` so consumers read
it directly instead of repeating catalog resolution. An absent signal
defaults to `consumer`. This value describes the supplied view, independently
of the root digest and linked/offline-complete class.

`entity.model` contains the full resolved Core model, including Core
attributes. `entity.modelsource` preserves the original model-source value.
The separate `modelresolved` value captures the source after
[Core `$include`/`$includes` processing](../../core/model.md#includes-in-the-xregistry-model-data)
but **before** expansion of `ximportresources` or addition of implicit Core
aspects. This value uses the existing Core model-source language and MUST
retain Resource type-sharing provenance.

`modelresolved` MUST NOT contain unresolved include directives. The full
model MUST reflect the same resolved definitions and imports. A consumer
can therefore interpret the snapshot without fetching a mutable remote
model, while the original source remains available for inspection.

Includes are resolved at capture time using Core precedence, JSON Pointer,
cycle detection and the original containing document's URI base.
An original include URI is provenance, not a consumption-time instruction.

Two independently defined Resource types are not equivalent merely because
their expanded schemas are structurally equal. Use the retained
[`ximportresources` graph](../../core/model.md#reuse-of-resource-definitions)
when checking Core `xref` type identity.

### 5.3. Version documents and placeholders

A Version config MUST have a `document` object containing `mode`:

| Mode | Meaning and Version manifest layer |
| --- | --- |
| `embedded` | One `document` layer with exact bytes, possibly zero bytes |
| `external` | One `empty` layer. Core `<RESOURCE>url` names uncaptured content |
| `metadata-only` | One `empty` layer. Resource model has `hasdocument: false` |

An external URL MUST be absolute and credential-free. When capturing an
external document locator, the producer MUST resolve a relative locator
against its original retrieval base, never against an OCI repository,
XID, or config blob path.

A captured copy of an externally stored document uses `embedded`. Its
original locator MAY be retained as `document.origin`,
not as a misleading Core `<RESOURCE>url`.

Embedded content MAY also retain an absolute `document.base` for resolving
relative references inside the domain document. A resolver MUST preserve
this base when returning the bytes. It MUST NOT substitute the OCI
repository or config path.

Both OPTIONAL fields MUST be credential-free absolute URIs and MUST appear
only in `embedded` mode. Reads obtain the pinned bytes from the selected
snapshot rather than fetching the original locator again.

`metadata-only` MUST agree with `hasdocument: false`. Such Versions MUST
NOT carry a domain Document or a Document locator. Ordinary model-admitted
metadata attributes named `<RESOURCE>`, `<RESOURCE>base64` or `<RESOURCE>url`
do not constitute Document content or a locator. Consumers MUST NOT decode,
fetch, drop or reject them merely because of their names.

All other modes require `hasdocument` to be true. Among document-capable
Versions, only `external` has the Core `<RESOURCE>url` Document locator.

An `external` Version has no domain-document layer. Missing an expected
`embedded` blob is an invalid package, not an empty document. Core requires
a document-capable Version to have a document, even if its length is zero.
That Version cannot represent an absent document as a successful state.

The OCI layer uses the same opaque document media type for every domain
format. This prevents a document containing OCI JSON from being interpreted
as a nested manifest. The bytes receive no tar wrapper, compression,
newline conversion or JSON reformatting. Core `contenttype`, when present,
preserves the domain response media type and its parameters. If it is
absent, the response uses `application/octet-stream` without adding the
absent metadata.

All metadata manifests and non-embedded Version manifests MUST have one
`empty` layer. Its media type is `application/vnd.oci.empty.v1+json`,
its content is exactly the two bytes `{}`, its size is 2, and its digest
is `sha256:44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a`.
This follows OCI's portability guidance for an unused layer. It is not a
domain document.

An actual empty domain document has size 0 and digest
`sha256:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`.
Consumers MUST NOT replace one with the other.

### 5.4. Snapshot completeness

Both snapshot classes MUST contain the complete internal descriptor
closure: all structural indexes, metadata manifests, configs, embedded
documents and placeholders. OCI layout's general allowance for missing
blobs does not relax this profile.

A `linked` snapshot MAY have `external` documents. An `offline-complete`
snapshot MUST NOT: every document declared to exist in its captured
scope has embedded bytes. `metadata-only` explicitly declares no domain
document and does not invalidate offline completeness. Declaring a snapshot
offline-complete does not guarantee that a domain document is available for
every document request.

These are the shared
[snapshot completeness classes](../federation/spec.md#snapshots-and-completeness).
Neither class establishes that a selective read verified the entire graph.

Completeness covers the single selected Registry snapshot. It does not
recursively capture external federation advertisements, descriptive
relationships, documentation URLs, original model-source include URLs or
arbitrary links inside domain documents. Mentioning another Registry in
metadata does not bring it into scope.

### 5.5. Core document-view results and local references

A config record stores metadata but is not itself an API entity. A native
metadata operation MUST assemble a
[Core document-view result](../../core/spec.md#doc-flag) from the records.
The baseline view inlines the requested metadata subtree, including Meta
and Version metadata, recreates collection counts and navigation fields,
and excludes domain-document bytes.

In the baseline view, `self` and navigation URLs MUST be valid `#`-prefixed
[JSON Pointers][rfc6901] into the returned document. `#` denotes the empty
pointer to the document root.
Transport endpoint and snapshot pin are separate result context.

For standalone Meta retrieval, the owning Resource is the root of the
returned metadata document, and `/meta` selects the Meta entity.
An ordinary Resource includes its Version metadata; an alias does not.
For an ordinary Resource, this supplies a real in-document target for
`defaultversionurl` without inventing an OCI API URL.

For collection retrieval the document is the Core ID-keyed collection map.

An implementation offering a different partial view MUST provide actual
retrievable, Core-conforming absolute URLs for non-inlined navigation, or
report `unsupported_operation`. A resolver MUST NOT present an arbitrary
implementation-defined `oci:` URI as a conforming `self` URL.

An [`xref` Resource](../../core/spec.md#cross-referencing-resources) and
Meta store only their source ID, XID, and, on
Meta, `xref`. Their metadata result keeps source identity and excludes
target metadata and Versions, exactly as Core document view requires.
Metadata requests for their Versions or Versions collection produce
`unsupported_operation` corresponding to Core
[`cannot_doc_xref`](../../core/spec.md#cannot_doc_xref).

Dangling references and targets that are themselves aliases retain this
unexpanded serialization. They are not invalid packages.

A domain-document operation is not the Core `doc` metadata flag. It MAY
resolve the source Resource's default, or an explicit Version's bytes,
through one local `xref` hop.

A resolver supporting this operation MUST verify same-Registry and same
Resource model type. It MUST NOT chase a second hop. It MUST retain the
original requested XID separately from the resolved target Version XID.
A dangling or
alias target has no retrievable document.
Absolute remote `xref` values or wrong Resource model types are invalid.

For a Resource type with `hasdocument: true`, Core `<RESOURCE>url` is a
Document locator, never a metadata alias. A model-admitted same-spelled
attribute on a `hasdocument: false` type remains ordinary metadata and
creates neither a locator nor an alias.

## 6. Native Read Operations

The following operations implement the shared abstract read contract through
OCI Distribution. Their names do not define additional HTTP routes.

| Requested data | Resolution |
| --- | --- |
| Registry metadata | Root `metadata` config, then its metadata subtree |
| `model`, target `/` | Full `model`, original `modelsource`, and stored `modelresolved` returned as `resolvedmodelsource` |
| `capabilities`, target `/` | Registry config capabilities |
| Group or Resource metadata | Typed directory/collection path, then metadata leaves |
| Meta | Resource `meta` leaf, assembled with its Resource context |
| Collection enumeration | All leaves of that typed collection |
| Explicit Version metadata | One Version manifest and its config |
| Default document | Resource Meta's `defaultversionid`, then that Version |
| Explicit Version document | The exact Version; its document mode determines the result below |

Indexes and manifests use
`GET /v2/<repository>/manifests/<digest>`. Config, document and placeholder
blobs use `GET /v2/<repository>/blobs/<digest>`. Clients MUST NOT use the
blob endpoint for an index merely because a local layout stores all
objects below `blobs`. Nor is the document layer's XID a Distribution URL.

Requests to `/manifests/`, including root selection, MUST advertise both
standard index and image-manifest media types in `Accept`. The response's
media type, ignoring HTTP parameters, MUST agree with the JSON `mediaType`
and with the selecting descriptor when one is available.
`HEAD` MAY be used for existence checks but does not replace byte
verification. Unsupported REQUIRED artifact kinds or format versions
are reported explicitly rather than mistaken for empty collections.

A direct Version lookup reads the routing path, the selected Version manifest
and its config. It reads the payload only for a document operation and
MUST NOT require unrelated Version documents or the whole Registry's
metadata. It can read model and capabilities bootstrap data and the Resource
Meta needed to check default consistency.

Full closure validation is a separate, potentially exhaustive operation.

Label selection is scoped to a named collection. It uses the shared
Core case-insensitive string comparison on the named label's literal
value. The key is not an implicit language key. Absent labels do not
match. Empty strings are valid values. There is no forced Unicode
normalization or wildcard interpretation.

A Resource's selection metadata uses the default Version's labels, with
Core one-hop `xref` rules, before document-view serialization removes
that projection. A Group or Version uses its own labels.

The resolver MUST examine every necessary shard before asserting uniqueness.
Zero matches are `not_found`. Multiple matches are `ambiguous`, including a
match in another shard. OPTIONAL acceleration MUST NOT alter this result
or hide missing content. Version documents need not be fetched to select
by label.

For `embedded`, the document result is the verified bytes and preserved
domain content type and any explicit document base. `metadata-only` is
`unsupported_operation`. Missing expected content is an invalid package.

Fetching an `external` document requires
separate caller policy and URI handling, and its mutable bytes are not
pinned by the root digest. An offline-only reader reports `unavailable`
instead of returning the placeholder as document content.

### Example: Retrieve One Version

For an embedded document at `/dirs/main/files/sample/versions/v1`, the
resolver follows only the indexes on that typed path. This sequence
summarizes the native Distribution
requests. The resolver verifies each descriptor before interpreting its
referenced bytes. Reading metadata alone stops before the document-layer
request.

```mermaid
sequenceDiagram
    participant C as Resolver
    participant O as OCI Distribution service
    C->>O: GET /v2/team/catalog/manifests/release-1
    O-->>C: Registry root index
    C->>C: Compute and retain root digest
    C->>O: Read Registry metadata manifest and config blob
    O-->>C: Model and Registry metadata
    loop Directory, collection and range indexes on the selected path
        C->>O: GET /v2/team/catalog/manifests/digest
        O-->>C: Index and child descriptors
        C->>C: Verify bytes and select the matching path or range
    end
    C->>O: Read Resource Meta if needed for Version selection
    O-->>C: Resource Meta attributes, including defaultversionid
    C->>O: GET /v2/team/catalog/manifests/version-digest
    O-->>C: Version manifest with config and document descriptors
    C->>O: GET /v2/team/catalog/blobs/config-digest
    O-->>C: Version metadata
    opt Document requested
        C->>O: GET /v2/team/catalog/blobs/document-digest
        O-->>C: Exact document bytes
    end
```

Figure 2 (informative): selective reads follow the index hierarchy and
fetch the selected document layer only when bytes were requested.

`digest`, `version-digest`, `config-digest` and `document-digest` are
placeholders for the complete digests obtained from descriptors, not literal
request values. The initial tag is not read again during this operation.
Other Versions' document layers are not needed.

For the same selected Version, the operations retrieve different data:

| Operation | Retrieved content |
| --- | --- |
| Version metadata | Routing path, permitted bootstrap metadata, selected manifest and config, without a document layer. |
| Version document | The same selected Version context plus its verified document layer. |
| Full validation | Every referenced descendant, including unrelated Version documents. |

The [example inventory](#example-inventory-and-pins) identifies the
documents that these operations can select.

## 7. Production and Publication

A producer MUST capture a coherent Registry state, including its model,
capabilities, defaults, and Version metadata. If changes to the source
prevent a coherent capture, the producer MUST report `inconsistent_snapshot`
and MUST NOT publish that capture as a complete snapshot.

Production proceeds from leaves to root:

1. Encode and digest exact config and document bytes, plus placeholders.
2. Construct Version and metadata manifests with those blob descriptors.
3. Construct collection shards, directories and entity indexes bottom-up,
   checking both index bounds against their final encoded bytes.
4. Validate model correspondence, ordering, range partitions, defaults,
   document states and complete descriptor closure.
5. Upload blobs using Distribution's blob upload protocol. Publish child
   manifests and indexes through the manifest endpoint, then the root.
6. Only after the root's closure is available, create or move a tag to it.

A publisher SHOULD use the Distribution existence and blob-mount
mechanisms to reuse content where supported. Reusing an unchanged
subtree's digest avoids rewriting its descendants. Each newly published
root still denotes a complete graph. Reading it MUST NOT require an old
snapshot, parent root, delta chain or replay log.

JSON serialization and shard grouping determine the bytes and therefore
affect digests. A producer MAY make its own output reproducible, but the
profile defines no globally canonical semantic digest. A digest verifies
exact bytes without establishing common authority or semantic equality.

Copying MUST preserve the selected root and all standard containment
descendants. A compatible artifact copier MUST support nested indexes,
typed artifact configs, opaque layers and zero-byte document blobs.
Normal containment copy does not require a referrers operation.

## 8. Errors and Security

Use the [abstract resolver outcomes](../federation/spec.md#errors) defined
by the Federation specification:

| Condition | Outcome |
| --- | --- |
| The requested root, entity key or Version does not exist | `not_found` |
| A document read through a local alias has no accessible one-hop target | `not_found` |
| A document is requested from a metadata-only Resource | `unsupported_operation` |
| More than one eligible tag entry, unqualified root digest, or label match | `ambiguous` |
| Unsupported advertised binding | `unsupported_binding` |
| Unsupported format version | `unsupported_version` |
| Unsupported operation, view or parameter | `unsupported_operation` |
| Bad digest or byte size | `integrity_error` |
| An index, manifest, config, embedded document or placeholder in the containment graph is missing | `invalid_package` |
| Invalid roles, ranges, model or identity | `invalid_package` |
| Incoherent capture or immutable state replaced during access | `inconsistent_snapshot` |
| Exceeded format or configured traversal limits | `limit_exceeded` |
| Disallowed access, unsafe URI or filesystem escape | `policy_denied` |
| Network or storage access fails | `unavailable` |
| External document content cannot be retrieved through the selected access method | `unavailable` |

Consumers MUST reject duplicate JSON keys, invalid UTF-8 and non-JSON
numbers.

Consumers MUST detect cycles and impose finite resource budgets. Exhausting
a budget causes failure, not successful enumeration of a truncated result.
Verifying the selected path does not establish that unvisited shards are
well formed.

Use authenticated HTTPS and repository-scoped credentials under caller
policy. OCI metadata MUST NOT contain credentials. Redirect destinations,
external document URLs, and filesystem roots require independent policy
checks. Opening a local layout does not authorize an external request.
A layout reader making a separately authorized HTTP request MUST use only
credentials scoped to its destination.

A layout reader MUST prevent path traversal and symlink or reparse-point
escape. A blob name is derived from a validated digest, never from an ID.

Untrusted document blobs are data, not executable code. Consumers MUST
NOT execute hooks or start containers. They MUST NOT extract archives or
interpret domain links merely to traverse this profile.

Integrity checks do not authorize a publisher. Trust decisions and OPTIONAL
signature checks are separate from format validation. Integrity and policy
errors MUST NOT silently trigger fallback to another
[advertisement](#2-advertisement-and-root-selection). See the
[Federation binding-selection rules](../federation/spec.md#discovery-and-binding-selection).

## 9. Conformance and Examples

A **producer** implements Sections 2 through 5 and 7. A **native resolver**
implements root pinning, metadata/document operations, range traversal,
shared selection, Core view semantics and integrity/error rules. A
**linked snapshot** and an **offline-complete snapshot** satisfy their
respective Section 5.4 requirements. A **compatible copier** preserves
the selected descriptor closure. A declaration of conformance MUST identify
which roles apply.

The [graph schema](schemas/oci-graph.schema.json) supplements the
[standard OCI schemas][oci-schemas]. Both sets apply. JSON Schema alone
does not validate exact encoded sizes, digests, sorted non-overlapping
ranges, model semantics or graph completeness.

### Example Inventory and Pins

The two Registry contexts have colliding XIDs but independent complete
containment graphs. Each root contains 44 indexes, 25 manifests and 25
entity configs. The offline root has four document blobs. The linked root
has three and one external document URL. Both include the two-byte OCI
empty-layer placeholder.

| Example reference | Class | Closure |
| --- | --- | --- |
| `offline` | `offline-complete` | 99 objects |
| `linked` | `linked` | 98 objects |

The expected root digests are:

- `offline`: `sha256:c937f902c54ca9c63e510bab3b4ec07ec3775ad338ac030ac93d916a736efba6`.
- `linked`: `sha256:dff871378d2678ee851fb7d97bae5a6b69b05c3d668f224a2f97127e8e8dee88`.

Different page sizes change the graph and its digest without changing
Registry content. JSON serialization remains a producer choice, not a
global semantic digest definition.

| XID under the offline Registry | Purpose |
| --- | --- |
| `/dirs/main/files/sample` | Two Versions, explicitly defaulting to older `v1`. |
| `/dirs/main/files/sample/versions/v1` | `{"type":"string"}` followed by one LF, with labels and nested extension metadata. |
| `/dirs/main/files/sample/versions/v2` | `{"type":"number"}` followed by one LF, read as an independent Version. |
| `/dirs/main/files/binary` | Seven exact bytes: `00 01 7f 80 ff 0d 0a`. |
| `/dirs/main/files/empty` | Zero document bytes, distinct from the OCI placeholder. |
| `/dirs/main/notes/info` | Metadata-only Resource with Version metadata. |
| `/dirs/main/files/alias` | One-hop local reference to `sample`. |
| `/imports/shared/files/alias` | Same-type reference across Group model types through `ximportresources`. |
| `/dirs/main/files/dangling` | Target Group instance does not exist. |
| `/dirs/main/files/chain` | Target is itself an alias and is not expanded transitively. |
| `/dirs/empty/files` | Empty Resource collection. |
| `/emptygroups` | Empty Group collection. |

The linked Registry leaves `v2` at
`https://documents.example.org/sample-v2.json` as an external document
locator. The layout embeds the bytes of the default Version `v1`.

An OCI copy can change the destination's layout index without changing the
pinned Registry graph. If the copied entry lacks the REQUIRED `artifactType`,
it is ineligible for tag or unqualified selection. A reader can select the
root by digest and verify the stored Registry index and its closure under
the [root selection rules](#22-image-layout-selection).

## 10. References

- [OCI image index v1.1.1][oci-index]
- [OCI image manifest and artifact usage v1.1.1][oci-manifest]
- [OCI descriptors v1.1.1][oci-descriptor]
- [OCI annotations v1.1.1][oci-annotations]
- [OCI image layout v1.1.1][oci-layout]
- [OCI Distribution v1.1.1][oci-distribution]
- [OCI schemas v1.1.1][oci-schemas]
- [Core specification](../../core/spec.md) and
  [model language](../../core/model.md), repository revision of this draft
- [JSON Pointer, RFC 6901][rfc6901]

[rfc2119]: https://www.rfc-editor.org/rfc/rfc2119
[rfc6901]: https://www.rfc-editor.org/rfc/rfc6901
[oci-index]: https://github.com/opencontainers/image-spec/blob/v1.1.1/image-index.md
[oci-manifest]: https://github.com/opencontainers/image-spec/blob/v1.1.1/manifest.md
[oci-descriptor]: https://github.com/opencontainers/image-spec/blob/v1.1.1/descriptor.md
[oci-annotations]: https://github.com/opencontainers/image-spec/blob/v1.1.1/annotations.md
[oci-layout]: https://github.com/opencontainers/image-spec/blob/v1.1.1/image-layout.md
[oci-distribution]: https://github.com/opencontainers/distribution-spec/blob/v1.1.1/spec.md
[oci-schemas]: https://github.com/opencontainers/image-spec/tree/v1.1.1/schema
