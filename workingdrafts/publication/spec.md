# xRegistry Publications: Channels and Snapshots

<!-- words: aba bytewise cas contenttype crlf etag etags jsonld namespace -->
<!-- words: offline readonly rebase rebasing readme subtrees walkthrough -->
<!-- words: versionid versionids xids xref xregistry -->
<!-- words: channelid originregistry originversion publications -->
<!-- words: REQUIREDEXTENSIONS reserialization workflow workflows -->
<!-- words: workingdrafts -->
<!-- words: sequencediagram -->
<!-- words: viewversion publication -->
<!-- words: filetransfer filetype metaepoch nodeid nsu opc opcua registryroot ua -->
<!-- words: registryuri -->

## Abstract

This working draft defines publications for any xRegistry domain. A publication
is the set of snapshots and channels that a publisher maintains under one scope
URI. A snapshot is an immutable captured Registry view. Its manifest is an
immutable JSON document that binds the view to the exact bytes of its model,
metadata, and selected documents. A channel is a mutable name, such as `stable`,
whose `head` selects one manifest.

All captured content is stored as xRegistry Version documents. A reader
retrieves an exact Version through its selected binding and checks its bytes.
An HTTP binding uses Core document operations. An OPC UA binding reads the
Version's native file object using FileType. Publication does not require an
HTTP facade or a separate content download service.

A reader opens a channel once and retains the selected manifest identity while
the publisher advances or rolls back the channel. Pinning does not extend
retention. Compatibility is checked separately. Neither a channel nor a
snapshot asserts compatibility.

## Table of Contents

- [Overview](#overview)
- [Scope and Terminology](#scope-and-terminology)
- [Model and Placement](#model-and-placement)
  - [Responsibilities and Prepared Content](#responsibilities-and-prepared-content)
  - [Storage Boundary](#storage-boundary)
  - [Resource Types](#resource-types)
- [Manifest and Integrity](#manifest-and-integrity)
  - [Byte Descriptors](#byte-descriptors)
  - [Manifest Format](#manifest-format)
  - [Registry JSON and Document Associations](#registry-json-and-document-associations)
  - [Capture Classification](#capture-classification)
- [Publishing and Opening a Channel](#publishing-and-opening-a-channel)
  - [Publishing a Snapshot](#publishing-a-snapshot)
  - [Head Update Rules](#head-update-rules)
  - [Opening a Channel](#opening-a-channel)
- [Open Context and Discovery](#open-context-and-discovery)
  - [Open Record](#open-record)
  - [OPC UA Access](#opc-ua-access)
  - [HTTP Projection](#http-projection)
- [Export, Federation and Binding Equivalence](#export-federation-and-binding-equivalence)
  - [Export](#export)
  - [Offline Packages](#offline-packages)
  - [Reference Comparison](#reference-comparison)
  - [Binding Equivalence](#binding-equivalence)
  - [Federated Sources](#federated-sources)
- [Domain Closure and Compatibility](#domain-closure-and-compatibility)
- [Workflows and Lifecycle](#workflows-and-lifecycle)
- [Conformance](#conformance)

## Overview

Publication allows a publisher to replace a reviewed Registry state without
changing the state seen by readers that already selected it. For example, a
team can release a reviewed manual through `stable`, then publish an edit or
roll it back while a reader pages through the original state.

A live Registry serves its current state. That state is a poor release
artifact:

- Metadata and documents can change between two page requests, so a reader
  paging through a large Registry can combine two states.
- A Version ID names a Version, not its bytes. A Registry that permits
  document updates can serve other bytes under the same ID.
- Readers cannot tell a reviewed state from work in progress, and a
  publisher has no single switch to release, promote, or roll back a state.
- An offline copy of live state alone does not establish that it matches
  what the publisher released.

This extension separates preparing a state from releasing it. The publisher
stores everything a reader needs as immutable Version documents and records
their digests in a manifest. Releasing the state is one conditional update
of a channel's `head`. A reader follows `head` once, checks every byte it
reads against the manifest, and keeps using that manifest after the channel
moves, subject to the [retention rules](#workflows-and-lifecycle).

Publishing and reading involve three roles:

- The **publisher**, such as a release job, prepares content, stores the
  manifest and asks for the channel update.
- The **publication adapter** enforces the publication rules. It keeps
  snapshots immutable, retains the bytes they reference, and accepts only
  conditional updates to `head`.
- The **reader** opens a channel or an exact manifest and checks what it
  reads.

A release follows the same steps for every domain:

1. Retain the exact domain Versions immutably, or copy their bytes to
   publication object Versions.
2. Capture the Registry model and metadata as JSON and store it as a
   Version document.
3. Write a manifest that references those Versions with their digests and
   sizes, and store it as a new snapshot.
4. Move the channel's `head` to the manifest if no other publisher moved it
   first.

[Model and Placement](#model-and-placement) describes the stored content,
[Publishing and Opening a Channel](#publishing-and-opening-a-channel) the
update and the reader, and
[Export, Federation and Binding Equivalence](#export-federation-and-binding-equivalence)
offline packages.

To apply the extension, a deployment adds channel, snapshot, and object
Resource types to its model. Object Versions store captured Registry JSON,
extension documents, or copied domain bytes. The deployment provides an
adapter that enforces the publication rules and chooses the bindings
readers use. A Registry reachable only through OPC UA serves the publication
through UA reads; HTTP is not needed.

## Scope and Terminology

The key words "MUST", "MUST NOT", "REQUIRED", "SHOULD", "SHOULD NOT",
"MAY", and "OPTIONAL" are interpreted as described in
[RFC2119](https://www.rfc-editor.org/rfc/rfc2119).

[xRegistry Core](../../core/spec.md#registry-model) defines Registry entities.
The [Core model](../../core/model.md#registry-model) defines model
interpretation, the [ID attribute](../../core/spec.md#singularid-id-attribute)
defines entity IDs, and the [epoch flag](../../core/spec.md#epoch-flag)
defines write preconditions.
[Federation](../federation/spec.md) defines Registry contexts, source selection,
reference bases, snapshot completeness, and package interpretation.
This extension adds publication descriptors and updates to named channels.
Publishing a local Registry does not require federation.

The examples use one local Registry, `publication-example`. Its `set` Group
`manual` holds the `document` Resource `intro`, whose Version `7` is a
36-byte `text/plain` document. The publisher releases this state under the
scope `urn:example:manual-publication` and selects it with the channel
`stable`. The document contains the UTF-8 text
`Exact bytes of authored revision 7.` followed by one LF. Inline JSON
examples use UTF-8 and LF line endings, including a final LF after the
closing brace, for the size and digest checks.

A generic snapshot fixes bytes without interpreting them. The example
snapshot captures the 36 bytes of `intro` without inspecting its references.
Domain interpretation can require additional information. A Web of Things
(WoT) Thing Description (TD) can reference a Thing Model (TM), and a WoT
consumer needs the exact TM Version that the publisher validated. The
[WoT companion design](design/design.md#wot-channels-snapshots-and-dependency-bindings)
proposes a manifest closure extension that records the exact target Version
for each recognized reference. A domain closure profile defines how the
consumer checks the binding and applies the caller's acceptance constraints.
The normative
[WoT closure section](../models/wot/spec.md#544-publication-closure) records
the prerequisites and unresolved mappings; the design does not establish a
complete WoT closure profile. Other domains define their own closure rules
without changing channel or snapshot identity.

| Term | Meaning |
| --- | --- |
| Publication | Snapshots and channels that a publisher maintains under one scope. |
| Scope | Absolute URI naming the publication under its authority; not proof of authority. |
| Snapshot | Immutable captured Registry view as defined by Federation. |
| Manifest | Immutable JSON document binding a snapshot's view to exact stored bytes. |
| Byte descriptor | `reference`, `digest`, and `size` selecting and checking an exact Version's document bytes. |
| Snapshot ID | SHA-256 digest of the exact manifest bytes. |
| Channel | Scoped name whose authoritative `head` references one manifest. |
| Open context | One snapshot selection, with checked manifest and Registry descriptors, scope, and completeness. See [Open Context and Discovery](#open-context-and-discovery). |
| Open record | Schema-defined JSON representation of an open context. |
| Publication adapter | Component that enforces this extension over a Core store. |

Channel names and snapshot IDs are not document Version IDs. Groups remain
organizational containers. A Group that holds channel or snapshot Resources
MUST NOT be used or interpreted as a channel, a snapshot, or a compatibility
declaration.

## Model and Placement

Publication state uses ordinary Core Resources:

- A channel Resource holds the mutable selection in its Meta.
- A snapshot Resource holds one immutable manifest.
- An object Resource stores captured Registry JSON, extension documents, or
  copied domain bytes.

Existing domain Versions can also supply retained content. A publication
adapter enforces the behavior that a Core model cannot express.

### Responsibilities and Prepared Content

The publisher prepares the content, validates its Core graph and applicable
domain requirements, and arranges for readers to retrieve it. It can be an
authorized application or a release job. The publication adapter checks
the manifest and scope, and enforces snapshot immutability, retention, and
conditional channel updates. The Registry serves the captured bytes through
its supported bindings. The publisher and adapter can be part of the same
deployment; they are responsibilities, not a requirement for separate
processes or hosts.

Before selecting a snapshot through a channel, the publisher prepares:

| Content | Prepared by the publisher | Purpose for the reader |
| --- | --- | --- |
| Domain documents | Retain exact domain Versions, or copy their bytes to object Versions. | Read the content associated with the selected Versions. |
| Captured Registry JSON | Capture or assemble the selected view's complete internal graph and model in Core document view, then store those bytes as an object Version. The example calls the local file `registry.json`. | Interpret the selected entities, Versions, and model without reading changing live metadata. |
| Manifest | Record descriptors for the captured Registry JSON and documents, then store those bytes as the snapshot's `manifest` Version. | Identify and check the exact bytes belonging to this snapshot. |

The captured Registry JSON is a stored representation of the selected view,
not the live Registry endpoint. It is an ordinary Version document. For
example, a publisher can obtain document-view JSON through Core export or
assemble it from the selected content. The
[capture classification](#capture-classification) describes how that state
was obtained; exporting a live Registry does not by itself establish atomic
source capture.

The Registry JSON and manifest serve different purposes. The Registry JSON
describes the captured entities and their model. The manifest binds that
representation and the separately stored document bytes to their digests.
Reading only the live Registry could observe later metadata changes; reading
only the manifest would not supply the model and entity graph.

The captured view is the domain state being released. Its model need not
include the publication store's control Resources. The publisher prepares
that view before storing its manifest; the manifest does not describe itself.

### Storage Boundary

The publisher is responsible for storing the referenced Version documents,
directly or through its publication service. Setting `head` does not
generate, upload, or copy them. The publication adapter validates the prepared
`head` before making it visible.

This extension defines the representations and their publication behavior,
not a general upload API for backing storage. An authorized publisher uses
the Registry's supported create and write operations or an internal
publishing process. The Registry can use a database, an object store, or a file
system internally. The interoperable retrieval contract remains an exact
xRegistry Version document; an arbitrary downloadable file is not a
publication reference. A read-only binding can expose content prepared
through another interface without offering publication writes.

Loading the model does not enforce publication immutability, conditional
updates to `head`, retention, digest identity, or authorization. A publication
adapter, such as a server module or storage layer, MUST enforce those
behaviors. A Core-only store MUST NOT advertise publication
support merely because it loaded the model. Public APIs MAY be read-only.

The example's `manifest.json` and `registry.json` names illustrate one
snapshot. Publishing another snapshot does not authorize replacing bytes
reachable from current heads or retained snapshots. An already-open read is
subject to the same [retention rules](#workflows-and-lifecycle).

### Resource Types

The [model](model.json) defines `channels`, `snapshots`, and `objects`, with
singular names `channel`, `snapshot`, and `object`. It places them in an
example organizational Group type, `publications`, whose singular name is
`publication`. The sample channel `stable` belongs to the Group `team`, at
`https://publisher.example.test/publications/team/channels/stable`.
A deployment MAY import these Resource types into its existing organizational
Group types using Core
[`ximportresources`](../../core/model.md#reuse-of-resource-definitions).
It MUST preserve the shared Resource definitions. Group IDs identify neither
channels nor publication scopes.

The generated model schemas describe the Registry
metadata in JSON Schema, JSON Structure, Avro, and OpenAPI. These schemas are
separate from the manifest and open-record schema below. Model loading and
schema validation do not enforce channel updates or snapshot retention.

A channel is a metadata-only Resource. Its name is the ordinary `channelid`.
Its Resource Meta contains:

| Attribute | Meaning |
| --- | --- |
| `scope` | Immutable publication scope URI. |
| `head` | Byte descriptor of the selected manifest. Its reference, digest, and size are updated together. |
| Core [`epoch`](../../core/spec.md#epoch-attribute) | Expected-state token for conditional Meta updates. |

The sample [channel Meta](samples/channel.json) for `stable` contains these
attributes. Core's other Meta attributes are omitted:

```json
{
  "scope": "urn:example:manual-publication",
  "epoch": 12,
  "head": {
    "reference": {
      "registry": {
        "binding": "http",
        "endpoint": "https://publisher.example.test"
      },
      "version": "/publications/team/snapshots/9d0bf066f7e96e942f07ad978bfb59f74cf791afc34db3d386bc94b4f155749b/versions/manifest"
    },
    "digest": "sha256:9d0bf066f7e96e942f07ad978bfb59f74cf791afc34db3d386bc94b4f155749b",
    "size": 1143
  }
}
```

A snapshot Resource serves its manifest as its sole document Version, with
explicit Version ID `manifest`. Its Resource ID is the 64 lowercase
hexadecimal characters of its Snapshot ID. The snapshot Resource for the
manifest selected above therefore has the ID given by `head.digest` without
the `sha256:` prefix.

An object Resource in the example uses the explicit Version ID `content`;
its document media type depends on the captured content. A publisher MAY
reuse existing exact Versions instead of copying their bytes, provided the
adapter ensures their immutability and retention. Changed captured bytes
need another object identity; `registry-capture` is not an overwrite target
for every release.

A channel's `head` can select an existing manifest in another Registry that
the caller is authorized to access, provided the manifest has the channel's
scope. Forking in this way does not require copying the snapshot's document
revisions. The current manifest's `parent` descriptor MAY reference a
predecessor manifest in another authorized Registry. The descriptor
records preparation history rather than channel selection.

The following graph distinguishes references from storage layout. Only the
channel's `head` moves; an open context retains the selected manifest and
Registry descriptors. Reads do not depend on parent history, when present.

```mermaid
flowchart LR
    C["Channel Meta: mutable head and epoch"] --> M["Immutable manifest"]
    O["Reader's open context"] --> M
    O --> R["Registry document-view bytes"]
    M --> R
    M --> D["Exact document bytes and origin associations"]
    M --> E["Domain or provenance extensions, when present"]
    M -. "Preparation history, when present" .-> P["Parent manifest"]
```

## Manifest and Integrity

A manifest defines one snapshot in JSON. It identifies the publication scope,
records how the state was captured, and lists byte descriptors for the
Registry JSON and every captured document. The digest of the exact manifest
bytes is the Snapshot ID. A change to the state described by a manifest
therefore produces another snapshot.

### Byte Descriptors

A reader needs to obtain the exact bytes that the publisher checked. A
Version reference alone cannot identify those bytes: its content can change,
while unchanged bytes can be shared by several snapshots or moved to another
location. A byte descriptor separates access from byte identity. Its
`reference` selects an exact Version, `digest` identifies the bytes, and `size`
gives their exact length. The channel's `head`, the manifest's `registry`
field and each document's `content` use byte descriptors.

A byte descriptor MUST contain `reference`, `digest` as `sha256:` followed
by 64 lowercase hexadecimal characters, and non-negative integer byte `size`.
Its `reference` MUST contain `registry` and `version`:

- `registry` contains the selected `binding`, credential-free absolute
  `endpoint`, and OPTIONAL `parameters`. Their meanings and validation follow
  the Federation
  [binding definitions](../federation/spec.md#discovery-and-binding-selection).
  This is one selected access context, not a catalog advertisement list.
  Priority and implicit HTTP access are not part of this reference.
- `version` is an exact Version XID in that Registry. A consumer MUST NOT
  substitute a Resource's default Version or interpret a NodeId as the XID.

A consumer MUST reject a descriptor that lacks these fields, such as one that
supplies only a URL.

The referenced Version MUST serve the stored document bytes, not a fresh
serialization of entity metadata. This applies to Registry JSON and JSON
manifests as well as binary documents. Snapshot manifests, captured Registry
JSON, captured domain bytes, and extension documents MUST be stored as
Version documents.

Each binding selects an exact Version in its own way:

- [Git references](../bindings/git.md#revision-and-object-selection) MUST
  select a complete commit object ID, not a branch or tag.
- [OCI references](../bindings/oci.md#2-advertisement-and-root-selection),
  including [File OCI layouts](../bindings/file.md#layout-selection-and-reads),
  MUST select a digest, not a tag.
- File document-tree reads retain that binding's
  [containment and change checks](../bindings/file.md#containment-and-concurrent-changes).
- HTTP and UA references rely on the publication adapter's retained
  immutable Versions; the binding endpoint and Core Version ID do not prove
  immutability. The same applies when a Registry uses external physical
  storage: its Version document operation still supplies the retained
  checked bytes.

For HTTP, resolve the Registry-root endpoint and exact Version XID through
Core's document operation. For OPC UA, follow the
[binding's selection rules](../bindings/opcua.md#101-advertisement-and-registry-selection)
for the endpoint, application, and `registryroot`. The latter is a native
NodeId for the Registry root, not the Core XID of the Version. Resolve the
exact Version under that root. Then use its FileType Open/Read/Close
lifecycle. Check raw bytes after bounded reads. Perform cleanup on failures, as
specified by the
[UA binding](../bindings/opcua.md#5131-filetransfer-read-lifecycle).
The following reference selects a captured Registry JSON document without
HTTP:

```json
{
  "registry": {
    "binding": "opcua",
    "endpoint": "opc.tcp://ua.example.test:4840",
    "parameters": {
      "registryroot": "nsu=urn:example:publication;s=Registry"
    }
  },
  "version": "/publications/team/objects/registry-capture/versions/content"
}
```

The consumer MUST report a read failure if the binding is unsupported,
the Version is unavailable, access to the destination is denied, or the
integrity check fails. The selected binding's error rules govern failures
in that binding. For a federated read, the consumer reports the applicable
[Federation outcome](../federation/spec.md#errors). The consumer MUST NOT
retry through another binding, a live export, or a newer channel head as
automatic repair. Authorization and trust are supplied under caller policy,
not by the descriptor.

### Manifest Format

The [schema](schemas/publication.json) defines format
`xregistry-publication/1`. Every manifest has:

| Field | Meaning |
| --- | --- |
| `format` | Exact publication format discriminator. |
| `scope` | Publication scope URI. |
| `capture` | [How the selected state was captured](#capture-classification): `assembled`, `source-snapshot`, or `live-observation`. |
| `completeness` | Federation `linked` or `offline-complete` classification. |
| `registry` | Descriptor of the selected view's complete internal graph and model in Core document-view JSON. |
| `documents` | Associations between captured Version XIDs, origin information, and descriptors used to retrieve the bytes. |
| `parent` | OPTIONAL descriptor of the preparation predecessor. |
| `extensions` | OPTIONAL URI-keyed domain closure and provenance descriptors. |
| `requiredExtensions` | OPTIONAL extension URIs needed for interpretation. |

The running example's complete [manifest](samples/manifest.json) is:

```json
{
  "format": "xregistry-publication/1",
  "scope": "urn:example:manual-publication",
  "capture": "assembled",
  "completeness": "offline-complete",
  "registry": {
    "reference": {
      "registry": {
        "binding": "http",
        "endpoint": "https://publisher.example.test"
      },
      "version": "/publications/team/objects/registry-capture/versions/content"
    },
    "digest": "sha256:d7e50157645e98260f0fa754e6940c59ab5b4f2d36e79b8fa3b08130b4e7a3e6",
    "size": 790
  },
  "documents": [
    {
      "viewVersion": "/sets/manual/documents/intro/versions/7",
      "originRegistry": "https://author.example.test/registry",
      "originVersion": "/sets/manual/documents/intro/versions/7",
      "base": "https://author.example.test/manual/intro.txt",
      "content": {
        "reference": {
          "registry": {
            "binding": "http",
            "endpoint": "https://publisher.example.test"
          },
          "version": "/sets/manual/documents/intro/versions/7"
        },
        "digest": "sha256:0a3fdd7ff022bd6a263d031e640fd0bc074fa877ed320a367784067b7a1d78e1",
        "size": 36
      }
    }
  ]
}
```

The channel's `head` carries the digest of these 1143 bytes. The `registry`
descriptor selects the 790-byte Registry JSON Version document.
The one `documents` entry associates Version `7` of `intro` in the view
with its origin and its 36 bytes. The view and origin XIDs happen to match;
they are interpreted in different Registry contexts. The reader uses the
`content` reference to retrieve the retained bytes. This manifest records no
preparation history, so it has no `parent`.

Consumers MUST verify the exact size and SHA-256 of every descriptor they
use. Manifest identity covers exact UTF-8 bytes, not parsed JSON equality.
Whitespace changes can produce another ID. Producers SHOULD use deterministic
serialization. This format does not canonicalize arbitrary domain documents.

A manifest MUST NOT include its own digest. Consumers MUST reject unknown
formats or unknown mandatory extension semantics instead of ignoring them.

Every `requiredExtensions` entry MUST identify an included extension.
Unlisted extensions are OPTIONAL to generic readers. A caller requesting a
domain profile still requires that profile's extension and validation.

### Registry JSON and Document Associations

The Registry descriptor covers the model, available model source, and
captured metadata. Registry JSON MUST use Core
[document view](../../core/spec.md#doc-flag). It MUST contain a complete
internal graph and sufficient model material, including immutable model
includes, as specified by Federation. Its enabled capabilities MUST describe
the captured view rather than the source server's write capabilities.
The captured JSON MUST preserve the view's reported `registryuri` at
its root where disclosure is authorized. That identity is within the
bytes the manifest checks.

Each document association identifies one captured document:

| Field | Meaning |
| --- | --- |
| `viewVersion` | Version XID in the captured view. |
| `originRegistry` | Original absolute Registry identity URI; provenance, not a retrieval instruction. If the source reports `registryuri`, this value MUST equal it. |
| `originVersion` | That source's Version XID. |
| `base` | Original absolute document URI used as the base for relative references. |
| `content` | Byte descriptor of the exact document bytes. |

When a view is served from another location, the origin fields preserve the
document's source identity and `base` preserves the base for its relative
references. View Version XIDs MUST be unique, including under Core's
case-insensitive uniqueness rules. The association MUST NOT change the
document's authored identifiers.

If the source reports no `registryuri`, the publisher uses its existing
origin URI for that source as provenance. The publisher MUST NOT infer
`registryuri` from a serving endpoint. If policy forbids disclosing a
reported identity, the publisher MUST NOT publish the association.

An offline-complete manifest MUST supply a document association for every
declared Version document in the captured view. A Core alias whose document
operation resolves to an included Resource does not need a separate
association. Linked snapshots MAY reference exact Versions in another
Registry, but MUST NOT claim that bytes omitted from their offline package
are available offline. An authored link inside a Version document remains
part of its bytes; generic completeness does not require retrieving the
link's target. If the publication captures the target's bytes, the publisher
stores them as a Version document too. Metadata-only types do not acquire
documents by appearing in a manifest. The publisher MUST capture domain
bytes through raw reads or the byte-preserving
[Core binary representation](../../core/spec.md#binary-flag), not by parsing
JSON and serializing it again.

A change to the model, captured metadata, document selection, or extensions
changes the manifest's checked graph and therefore its ID. A parent records
preparation history only; it establishes neither compatibility nor numeric
order and defines no merge algorithm. Reading a snapshot MUST NOT require
reading its parent.

### Capture Classification

The `capture` classification describes how the selected state was obtained:

- `assembled` denotes an intentionally constructed set.
- `live-observation` denotes source reads without a source-wide consistency
  guarantee.
- `source-snapshot` is permitted only when the source guarantees that the
  reads used one immutable captured state. The producer MUST retain the
  source identity and capture evidence in a provenance extension under
  `requiredExtensions`.

The classification does not weaken the output's immutability or internal
completeness. A consumer requiring atomic source capture MUST reject
`live-observation`.

## Publishing and Opening a Channel

An authorized publisher makes a prepared snapshot visible through a channel
by updating its `head`. The update procedure below starts with an existing
channel, rather than creating one and setting its initial `head`. A reader
opens the channel once and keeps the snapshot it selected, whatever the
channel selects later.

### Publishing a Snapshot

The manifest and necessary content are written before `head` is updated;
they become part of the channel's published state only when selected by `head`.
An authorized publisher MUST perform these steps:

1. Read the channel's Meta, retaining `scope`, `head`, and `epoch`.
2. Publish or reuse the desired document revisions. Capture or assemble the
   Registry metadata and model as document-view JSON.
3. Construct a snapshot with a complete internal graph for the selected view.
   Validate its Core graph and applicable
   domain requirements, and store the necessary content as Version
   documents. Construct and store the manifest referencing that content
   under the [prepared content rules](#responsibilities-and-prepared-content).
4. Atomically replace `head` through a conditional update to the same Meta,
   supplying the `epoch` from step 1.

S12 and S13 below are short labels for manifest descriptors, not literal
snapshot IDs. S12 is the sample manifest, which `stable` selects at epoch 12.
It references the retained `intro` Version at
`/sets/manual/documents/intro/versions/7` and the captured Registry JSON at
`/publications/team/objects/registry-capture/versions/content`. An author
edits `intro`, and the publisher releases the edit as S13:

- Step 1 returns `head` S12 and epoch 12.
- Step 2 stores the edited `intro` bytes as a new Version. Unchanged Versions
  and their bytes are reused.
- Step 3 stores the new Registry JSON under an object identity that differs
  from S12's. It stores any newly captured document bytes as Version
  documents. The publisher constructs a manifest with descriptors for those
  Versions and stores it as the `manifest` Version of a new snapshot Resource.
  The digest of the manifest bytes identifies the snapshot whose descriptor
  is labeled S13. The content is available before the
  publisher attempts to move `stable`.
- Step 4 sets `head` to S13 if the epoch is still 12. The adapter advances the
  epoch, to 17 in the [state table](#opening-a-channel).

The reference in the new `head` selects the snapshot's exact `manifest`
Version through a supported Registry binding. Its digest and size identify
the bytes independently of their storage location.

For HTTP, step 4 uses Core's
[Meta update](../../core/http.md#patch-and-put-groupsgidresourcesridmeta).
The expected epoch belongs to that channel's
[Meta entity](../../core/spec.md#meta-entity), not the Registry root.

A failure before step 4 prevents this attempt from changing the channel. In
the example, a failure in step 2 or 3 leaves `head` selecting S12 if no other
publisher changes it.
Unreferenced staged objects are not part of the channel's published state,
so no transaction across document uploads is needed.

### Head Update Rules

The following rules govern step 4. The checks before exposing a `head`
value also apply to a channel's initial `head`:

- `scope` MUST equal the new manifest's scope.
- An implementation MUST NOT use the channel's Core default Version as a
  second authority for publication selection.
- Before making the new `head` visible, the adapter MUST perform the
  checks on the manifest itself described under
  [Opening a Channel](#opening-a-channel), including its descriptor and
  scope. The adapter MUST enforce the
  [immutability and retention rules](#workflows-and-lifecycle) for the content
  selected by that `head`. The adapter is not REQUIRED to repeat the
  publisher's validation of the Core graph or applicable domain requirements.
- If the supplied epoch is stale, the adapter MUST reject the update with
  Core's [`mismatched_epoch`](../../core/spec.md#mismatched_epoch) and leave
  `head` unchanged.
- The adapter MUST reject unconditional updates to a channel's `head`.
- An implementation lacking atomic compare-and-update MUST NOT offer
  publication writes.

For example, a second publisher that also read epoch 12 cannot replace S13
with its own S14. Its update supplies epoch 12, the adapter returns
`mismatched_epoch`, and `head` stays S13.

Every successful update to `head` MUST advance the Meta epoch, including a
rollback to a previously selected manifest. Rolling `stable` back from S13 to
S12 moves the epoch from 17 to 21, not back to 12. The same channel Resource
identity MUST NOT be reused after deletion. An authority MUST retain that
non-reuse history or use a distinct Resource identity. This avoids an old
epoch accidentally authorizing a write to a recreated channel.

A timeout does not tell the publisher whether its update to `head` took
effect. Before retrying the update, the publisher reads back `head` and the
epoch and reconciles the result. A matching `head` can confirm the intended
selection without showing which request set it. A different `head` can
reflect an intervening authorized update. This read-back applies to updates
to `head`, not to the underlying API's document-write retry semantics.

### Opening a Channel

An authorized reader opens a channel by reading its Meta once, verifying the
manifest at `head`, and establishing the immutable context described in
[Open Context and Discovery](#open-context-and-discovery). The reader uses
that snapshot for every subsequent read and page request. The reader
MUST NOT reread the channel to fill missing members. Refresh is a new
open operation.

The reader MUST verify the manifest's size and digest against the
descriptor. The exact Version reference MUST identify the `manifest`
Version of a snapshot Resource whose ID is the digest without the
`sha256:` prefix. The reader MUST check the manifest format and the
semantics of the manifest's `requiredExtensions` under
[Manifest and Integrity](#manifest-and-integrity). When opening a channel,
the reader MUST compare the manifest's `scope` with the channel Meta's
`scope`.

A reader opening `stable` after step 4 reads `head` S13 and epoch 17. It fetches
the manifest through the exact Version reference in `head` and checks its
size, digest, snapshot identity, and scope. The reader then retrieves and
verifies the Registry JSON using the manifest's `registry` descriptor and
the document bytes it needs using each document association's `content`
descriptor. If bytes are missing or fail verification, the reader reports
the applicable retrieval or integrity failure without reopening the
channel.

For a direct open, the caller supplies the exact manifest descriptor instead
of obtaining it from a channel. The reader checks the manifest and Registry
descriptors and applies the caller's authority policy to retrieval. There
is no channel scope to compare. If an open record is supplied, its `scope`
MUST match the checked manifest as specified under [Open Record](#open-record).

The reader retains the manifest and Registry descriptors in its open record.
Later reads and offline replay use that record instead of reopening the
channel.

The sequence below illustrates one publisher and reader:

```mermaid
sequenceDiagram
    participant P as Publisher
    participant C as Channel Meta
    participant S as Immutable snapshot store
    participant R as Reader
    P->>C: Read head S12 and epoch E0
    P->>S: Stage and validate S13 and necessary bytes
    P->>C: Set head S13 if epoch still E0
    alt Expected epoch matches
        C-->>P: Head S13, epoch E1 greater than E0
        R->>C: Open once
        C-->>R: Select S13
        R->>S: Verify S13 and retain its context
        P->>C: Roll back to S12 if epoch still E1
        C-->>P: Head S12, epoch E2 greater than E1
        R->>S: Continue reading S13, not the channel
    else Another publisher changed the epoch
        C-->>P: mismatched_epoch, do not replace head
    end
```

These illustrative states summarize the sequence. Epochs increase. The chosen
values do not require increments of one.

| Operation | Expected epoch | Head after operation | Meta epoch | Reader state |
| --- | --- | --- | --- | --- |
| Initial state | Not an update | S12 | 12 | Not opened |
| Publish S13 | 12 | S13 | 17 | Opens S13 |
| Stale attempt to publish S14 | 12 | S13 | 17 | Remains on S13 |
| Roll back to S12 | 17 | S12 | 21 | Remains on S13 |
| Update times out | Previously read epoch | Unknown until read-back | Unknown until read-back | Remains on S13 |

## Open Context and Discovery

An open record carries the reader's snapshot selection beyond the request
that opened the channel. It allows a later page request, another process or
an offline replay to use the same snapshot without consulting the channel
again.

### Open Record

The schema defines the `open` record with `format`, `scope`, `snapshot`,
`registry`, `completeness`, OPTIONAL `channel` selection, and OPTIONAL
constituent `sources` copied from the checked
[composition record](#federated-sources). Here
`format` is `xregistry-open/1`. The channel selection records its selected
Registry access, Resource XID, and observed Meta epoch. Unlike a byte
descriptor, its `reference` has `resource` instead
of `version`, because a channel selection belongs to Resource Meta. The sample
[open record](samples/open.json) for a reader that opened `stable` at epoch 12
is:

```json
{
  "format": "xregistry-open/1",
  "scope": "urn:example:manual-publication",
  "snapshot": {
    "reference": {
      "registry": {
        "binding": "http",
        "endpoint": "https://publisher.example.test"
      },
      "version": "/publications/team/snapshots/9d0bf066f7e96e942f07ad978bfb59f74cf791afc34db3d386bc94b4f155749b/versions/manifest"
    },
    "digest": "sha256:9d0bf066f7e96e942f07ad978bfb59f74cf791afc34db3d386bc94b4f155749b",
    "size": 1143
  },
  "registry": {
    "reference": {
      "registry": {
        "binding": "http",
        "endpoint": "https://publisher.example.test"
      },
      "version": "/publications/team/objects/registry-capture/versions/content"
    },
    "digest": "sha256:d7e50157645e98260f0fa754e6940c59ab5b4f2d36e79b8fa3b08130b4e7a3e6",
    "size": 790
  },
  "completeness": "offline-complete",
  "channel": {
    "reference": {
      "registry": {
        "binding": "http",
        "endpoint": "https://publisher.example.test"
      },
      "resource": "/publications/team/channels/stable"
    },
    "epoch": 12
  }
}
```

`snapshot` and `registry` MUST match the selected manifest descriptor and
its Registry descriptor, respectively. The references MUST match under
[Reference Comparison](#reference-comparison), and their digests and sizes
MUST match exactly.
`scope` and `completeness` MUST match the checked manifest. In the sample,
`snapshot` equals the channel's `head`, and
`registry` equals the manifest's `registry` field.

An open record is transport and access context. It is neither a new Core
entity nor a replacement for `self`. The record supplies the information
needed to retrieve the manifest and captured Registry JSON Version document.
It MUST be available to the caller rather than kept only in logs. A library
or native-binding implementation providing publication-context access MUST
return the equivalent schema-defined record or report that access as
unsupported.

### OPC UA Access

For OPC UA, the caller reads `scope`, the complete `head`, and `MetaEpoch` on
the selected channel Resource through the
[binding's Meta representation](../bindings/opcua.md#514-reading-and-updating-resource-metadata).
The adapter MUST return a coherent selection: a mixed `head` or a `head`
paired with another update's epoch is not an open result. The reader then
resolves the retained references through the selected bindings. The
component that provides publication-context access returns the checked open
record to its caller. No HTTP Link, standard UA context node, or new
companion Method is implied.

An adapter that supports publication writes over UA MUST atomically replace
the complete `head` under the expected Meta epoch and enforce this extension's
validation and retention rules. A native Meta extension update can be used
only when it provides those guarantees. Separate UA Property writes or a
batch of Write requests do not establish atomicity. Otherwise publication
writes MUST be reported as unsupported; native read support does not imply
write support.

### HTTP Projection

A publication HTTP projection MUST serve a snapshot-specific Registry root
through Core HTTP. The root response MUST contain an HTTP `Link` with an
absolute `rel` URI of
`https://xregistry.io/workingdrafts/publication/context`, targeting the
associated open-record JSON. The root's metadata response and its open
record MUST describe the same snapshot. The link target is subject to the
same credential and redirect policy as any other destination.

A moving channel endpoint MAY redirect to that snapshot-specific root.
If it serves a response directly, navigation, pagination, and the context
link MUST remain bound to the selected snapshot. A service unable to supply
this guarantee MUST report live behavior, not publication conformance. It
does not supply the publication context link for an unpinned live response.
The extension does not change ordinary non-publication HTTP endpoints.

A pin-aware consumer MUST obtain and validate the open record and manifest
before reporting that a result is pinned. In an HTTP projection,
snapshot-specific API `self` and navigation URLs MUST be retrievable Core
URLs. Checking the stored Registry descriptor verifies the captured JSON
bytes, not the bytes of a projected API response. The projection still
has to serve the same captured graph and document associations. Native
projections use their binding's addressing and selected context. Source
identities remain in the manifest associations. Contexts are not inferred
from equal XIDs or root epochs.

The following synthetic response fragment illustrates how an HTTP adapter
could expose the checked open record. It is neither traffic from an
implemented adapter nor a prescribed URL layout:

```http
HTTP/1.1 200 OK
Content-Type: application/json
Link: <https://publisher.example.test/contexts/manual-12.json>; rel="https://xregistry.io/workingdrafts/publication/context"
```

Here the response is from a snapshot-specific Core root such as
`https://publisher.example.test/views/manual-12`. The context target
returns the open record above. Its `registry` descriptor fixes the captured
graph. A second collection page follows the snapshot-specific response's
navigation rather than reopening `stable`. The API's navigation URLs
belong to the selected projection. The manifest's document associations
retain the original Registry and Version identities and the base for
relative references. A domain extension can record original document
URIs separately.

## Export, Federation and Binding Equivalence

### Export

Export is a binding operation over the selected view. For HTTP,
Core [`GET /export`](../../core/http.md#get-export) is the
[document-view](../../core/spec.md#doc-flag) and inlining operation. On a
publication root it MUST serialize only the already selected snapshot.
Native bindings use their own export operations; this extension does not
require them to issue HTTP requests.

A publisher MAY also expose the exact captured Registry JSON Version document.
API serialization and exported JSON can have different bytes from the stored
Registry descriptor while representing the same captured graph. Only the
descriptor representation is checked with that descriptor's digest.

### Offline Packages

A byte-preserving offline export MUST include the manifest and all objects
needed for the manifest's completeness classification. Captured bytes
MUST NOT be rewritten when a package moves to another location. Publication
readers MUST NOT fetch external objects during offline replay.

The portable byte bundle is a directory with `publication-package.json`.
Its schema-defined `context` supplies the open record. `objects` is an array
of entries with an exact Version `reference` and a portable relative `path`.
Each entry maps a stored document reference to its local bytes. Look up
references using [Reference Comparison](#reference-comparison), without
rewriting any reference inside the manifest.

Paths use `/` between nonempty segments of ASCII letters, digits, underscores,
and hyphens. The final segment has a base name and exactly one extension
separated by `.`, with the same alphabet for both parts. Absolute paths,
`.`/`..`, backslashes, and percent encodings are prohibited. Readers MUST
enforce resolved containment, including symbolic links, and apply byte and
traversal limits before reading.

The `objects` array MUST cover the selected manifest, captured Registry
JSON, associated documents, and extensions needed for the manifest's
completeness classification. Parent manifests are not needed merely to read
the selected snapshot.

The [sample bundle](samples/publication-package.json) consists of
five files. It includes both HTTP and UA manifest examples over the same
Registry JSON and document bytes. The local map does not replace the
original references or provide either network binding.

```text
bundle/
  publication-package.json
  manifest.json
  opcua-manifest.json
  registry.json
  intro.txt
```

One entry in its `objects` array is:

```json
{
  "reference": {
    "registry": {
      "binding": "http",
      "endpoint": "https://publisher.example.test"
    },
    "version": "/sets/manual/documents/intro/versions/7"
  },
  "path": "intro.txt"
}
```

For `intro.txt`, a reader obtains the 36 local bytes and checks them against
the document's `content` descriptor in the manifest. Moving the bundle
preserves that check. If `intro.txt` is missing during an offline read,
the reader reports `unavailable` rather than reading from the referenced
Registry over the network.

The byte bundle provides direct offline publication access; it does not
define another Federation native Registry layout. A bundle can accompany a
directory mapping or OCI layout. Native readers still need their own format
and verified equivalence with the manifest before reporting the same Snapshot
ID. This extension adds no OCI role or Git directory-mapping field.
A byte-bundle reader MUST NOT advertise unsupported native binding
conformance.

### Reference Comparison

Reference comparison MUST use the `binding` value, endpoint, validated
parameters, and decoded Version XID. Split the XID at literal `/` separators,
decode each component once, and validate the resulting components as an exact
[Core Version XID](../../core/spec.md#xid-attribute). An encoded slash
does not create another path component:

- Object-member order has no significance.
- Absent parameters equal an empty object.
- Git's omitted format path equals the
  [defined default](../bindings/git.md#advertisement), and hexadecimal commit
  IDs compare in lowercase.
- Different URI spellings of the same valid XID compare equal after the
  component decoding step.
- Group, Resource, and Version IDs compare case-sensitively. Core's
  case-insensitive uniqueness rule does not make different-case XIDs equal.
- Endpoint spelling and other parameter values remain explicit access
  context, not guessed aliases.

A package MUST reject duplicate equivalent references, even if they name
different local files.

### Binding Equivalence

Before using an alternate Registry API or package for the same publication, a
consumer MUST verify an explicit access mapping to the same unchanged
manifest. The mapping MUST establish that the alternate binding preserves
the model, metadata, and associations from exact Version references to
document bytes fixed by the manifest. Neither an equal Registry ID nor an
unchecked assertion of equivalence establishes the mapping. Two
bindings reporting equal `registryuri` values assert access to the
same logical Registry, not the state fixed by this manifest. Binding-specific
Git commits, OCI digests, and Snapshot IDs remain distinct. A binding without
such a checked mapping MUST NOT claim that Snapshot ID.

Binding access fields inside a manifest contribute to its exact-byte identity.
Changing HTTP references to UA references creates another manifest and
Snapshot ID, even if the captured graph and document bytes agree. An access
mapping does not rewrite the manifest or its recorded Version references.
This extension defines neither an alternate-endpoint discovery protocol nor
a common wire format for equivalence evidence. Readers MUST NOT silently
substitute bindings.

### Federated Sources

Federation MAY discover publication roots through existing HTTP
advertisements, or serve checked packages through its other bindings. No new
advertisement parameter is added. Existing bindings retain their own format
and version rules. A publication reader need not implement a native package
binding to use the manifest and Registry descriptors directly.

When several sources form a view, each selected immutable source context,
the interpreted view model, and the exact composition policy MUST be captured
to claim reproducible composition. The manifest MUST include a descriptor
in `extensions` under `urn:xregistry:publication:composition:1`. It identifies
an exact UTF-8 JSON Version document with the following fields, as defined
by the `composition` definition in the
[Publication schema](schemas/publication.json):

| Field | Value |
| --- | --- |
| `format` | `xregistry-publication-composition/1`. |
| `sources` | Nonempty array of entries with `registry`, the selected Registry access context, and `snapshot`, the exact selected manifest descriptor. The access context need not be the Registry that stores the manifest. |
| `policy` | Descriptor for the exact composition policy, including mappings and precedence. |
| `model` | Descriptor for the interpreted view model, including or pinning any model includes needed for interpretation. |

The composition record is authoritative. The recorded policy identifies its
inputs in `sources` and defines their precedence; array order does not
imply precedence. The producer MUST NOT include
`sources` in an open record unless the manifest has this composition
extension. If the open record repeats `sources`, the entries MUST match
those in the checked composition record in the same order. Registry access
contexts and snapshot references MUST match under
[Reference Comparison](#reference-comparison). Snapshot sizes and digests
MUST match exactly.

Before reconstructing, a reader MUST verify the manifest and the composition
descriptor, reject a mismatch in repeated `sources`, and use the checked
record rather than the open record as its source list. It MUST verify the
policy and model bytes and verify each selected source snapshot before using
it. The reader MUST support the recorded policy and model semantics; this
extension does not define a common policy language. An open record listing
source pins does not by itself establish reproducible composition.

A materialized producer-resolved snapshot can instead be read through its
own complete Registry descriptor. For such a snapshot, the producer MUST NOT
list the composition extension in `requiredExtensions`. A reader using
only the materialized view need not interpret the composition record or
use a repeated `sources` list.

Independently pinned sources do not establish one simultaneous capture.
Federation precedence selects whole Resources, not compatible Versions or
substitute channel heads. Source failures MUST retain Federation's
no-silent-fallback behavior. Publication writes remain outside Federation.

## Domain Closure and Compatibility

Generic completeness covers declared xRegistry content. It does not cover
arbitrary links embedded in that content. A domain profile MAY define closure
extensions that bind source Version and reference locations to exact target
revisions. It MUST identify the recognized reference kinds, source bases,
target identities, mandatory validation, and handling of cycles and external
dependencies.

For a profile that defines a closure extension, the producer MUST identify the
entry documents from which the closure is evaluated. It MUST determine
references from those documents and their transitive dependencies; the list of
bindings alone is not evidence that the closure is complete. Each reference
occurrence that the profile defines as external in that closure MUST have
exactly one binding to an exact target Version. A binding MUST identify its
source Version and reference location using the profile's defined rules.

Each entry, source Version, and target Version MUST be represented in the
captured Registry view and have a document association in the manifest.
Bindings MUST be unique under the profile's binding key, MUST match the
source bytes, and MUST cover the complete reachable closure from the entries.
A consumer MUST reject missing, duplicate,
inconsistent, or unreachable bindings and MUST NOT replace a bound target with
a live or newer Version. The profile MUST define how a consumer determines
that a target satisfies the reference and the caller's acceptance requirements.

Each binding's target MUST identify one exact Version XID in the captured
Registry view. The captured Registry model determines that Version's Resource
kind; a consumer MUST NOT infer the kind from the XID text or the binding's
operator alone. The domain profile MUST define how the source occurrence's
identity and expected kind match the target. If a consumer cannot establish
that match from the captured content and the profile's rules, it MUST reject
the binding rather than resolve the reference against a live Registry.

Consumers requesting such a profile MUST reject absent or unsupported closure
data. Exact selection and compatibility validation are separate operations.
A snapshot fixes what to evaluate. It does not waive a domain constraint,
such as an authored minimum compatible revision, or the caller's acceptance
policy. A Resource's Core
[`compatibility`](../../core/spec.md#compatibility-attribute) value is a
claim, not evidence that the domain checks succeeded.

One document revision MAY appear in several snapshots and channels. A channel
name such as `stable` or `preview` does not establish a compatibility class.
When a selected channel head is incompatible with a constrained request, that
request MUST fail. Readers MUST NOT search older snapshots for a compatible
result. Raw exact retrieval remains distinct from validated consumption.

## Workflows and Lifecycle

- **Automated conversion.** Reuse unchanged Versions, store changed Versions,
  capture the complete set, then conditionally advance one `head`. An attempt
  that fails before advancement does not update `head`.
- **Server capture.** Record source revision and provenance. If the server
  lacks consistent capture, disclose live observation. A manifest alone does
  not prove simultaneous source reads.
- **Individual edit.** Derive S13 from S12 with one changed document and
  retained exact dependencies. Unchanged document Versions are reused.
- **Fork.** Create another channel pointing to S12 without creating snapshots
  or document revisions.
- **Promotion.** Conditionally move `stable` to the reviewed snapshot.
  If the supplied epoch is stale, the adapter rejects the update with
  `mismatched_epoch` and leaves `head` unchanged.
- **Reconciliation.** Produce another complete snapshot after explicit
  conflict resolution. No automatic JSON merge is specified.
- **Rollback.** Conditionally point the channel back to S12 and advance its
  epoch. Existing operations keep their previously selected snapshot
  identities.
- **Replay.** The reader opens an exact manifest descriptor without
  consulting a channel. If content is missing or corrupt, the reader
  reports the applicable retrieval or integrity failure without reopening
  the channel or selecting another snapshot.
- **Export and offline use.** Retain the checked manifest, Registry graph and
  necessary bytes. Without domain closure, the export cannot satisfy the
  requested profile.

The adapter MUST protect the bytes reachable from current channel heads and
retained snapshots against overwrite and ordinary deletion. Snapshot
metadata and manifest bytes MUST NOT be overwritten under their existing
identity. Domain revisions used by a retained snapshot MUST be captured
immutably or served from retained checked bytes. A Core Version ID alone
does not ensure immutable content.

A pin fixes the snapshot's identity, not its lifetime. It grants no
retention lease, including to a read already in progress. If the bytes a
read needs are no longer available because normal retention ended or
because of an emergency revocation, the reader MUST report the applicable
access or retrieval failure for the selected snapshot. The reader MUST NOT
follow a newer channel head or substitute another snapshot.

Access authorization and retention are deployment policy. Integrity does not
grant access or authenticate a publisher. Readers MUST apply Federation's
destination, credential, traversal, and byte-limit policies. Model or schema
validation alone cannot authorize publication.

## Conformance

A read-conformant implementation supports
[checked descriptors](#manifest-and-integrity),
[open context](#open-context-and-discovery), scope and completeness, pinning,
and explicit failure. It follows the requirements for each access interface
it claims to support, such as [HTTP projection](#http-projection),
[native OPC UA](#opc-ua-access), or [offline packages](#offline-packages).
Write conformance also requires durable
[conditional heads](#head-update-rules), non-reused channel identities,
immutable snapshot storage, and the [retention rules](#workflows-and-lifecycle).

Automatic merging, rebasing, and write-through federation are outside this
extension. It also does not define global document IDs, signature formats
or distributed transactions.
