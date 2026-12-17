# Registry-of-Registries Service - Version 1.0-rc1

<!-- words: applicationuri federationprofiles nodeid nsu opcua registryroot -->
<!-- words: registrytypes topicbase transportprofileuri weburl xregurl -->
<!-- words: categoryid curated docx mcp namespace nfc nodeset opc opcfoundation -->
<!-- words: opencontainers parametersreference publicschemas readme -->
<!-- words: registrygroups registryurl ssh ua uabinary uasc uatcp unversioned -->
<!-- words: website websites -->
<!-- words: compatibilityvalidated formatvalidated -->
<!-- words: registriesurl validators walkthrough -->
<!-- words: registryuri matchversions uriabsolute parametersapplicationuri -->

## Abstract

This specification defines a Registry-of-Registries domain for xRegistry.
Its catalog stores versioned descriptions of independently administered
Registries and human-facing websites, with OPTIONAL federation advertisements.
A Consumer can discover an entry without fetching or copying the contents it
describes.

**Status:** Unreleased working draft, Version 1.0-rc1. This specification uses
[xRegistry Core][Core] and the [Core model language][Model], Version
1.0-rc4. It is not part of a released xRegistry specification.

## Table of Contents

- [1. Overview](#1-overview)
  - [1.1. Scope](#11-scope)
- [2. Notations and Terminology](#2-notations-and-terminology)
- [3. Registry Model](#3-registry-model)
  - [3.1. Hierarchy](#31-hierarchy)
  - [3.2. Versions and References](#32-versions-and-references)
  - [3.3. Document View](#33-document-view)
- [4. Catalog Attributes](#4-catalog-attributes)
  - [4.1. `xregurl`](#41-xregurl)
  - [4.2. `weburl`](#42-weburl)
  - [4.3. `registrytypes`](#43-registrytypes)
  - [4.4. `authority`](#44-authority)
  - [4.5. `federationprofiles`](#45-federationprofiles)
  - [4.6. `relationships`](#46-relationships)
  - [4.7. Core Labels](#47-core-labels)
  - [4.8. `registryuri`](#48-registryuri)
- [5. Federation Advertisements](#5-federation-advertisements)
  - [5.1. Common Fields](#51-common-fields)
    - [5.1.5. `via`](#515-via)
  - [5.2. HTTP](#52-http)
  - [5.3. OCI](#53-oci)
  - [5.4. Git](#54-git)
  - [5.5. File](#55-file)
  - [5.6. OPC UA](#56-opc-ua)
  - [5.7. Extensions](#57-extensions)
  - [5.8. MQTT](#58-mqtt)
- [6. Discovery and Selection](#6-discovery-and-selection)
  - [6.1. Entry Selection](#61-entry-selection)
  - [6.2. Advertisement Selection](#62-advertisement-selection)
  - [6.3. Consistency and Failure](#63-consistency-and-failure)
  - [6.4. Identity Check](#64-identity-check)
- [7. Descriptive Relationships](#7-descriptive-relationships)
- [8. Error Handling](#8-error-handling)
- [9. Security Considerations](#9-security-considerations)
- [10. Conformance](#10-conformance)
- [11. Semantic Validation](#11-semantic-validation)
- [References](#references)

## 1. Overview

A Registry of Registries is a catalog implemented as an xRegistry Registry.
Its `category` Groups organize `registry` Resources. Each Resource describes
one independently administered Registry or a website listed for discovery.
Its Versions record successive descriptions, not copies of the described
Registry.

### 1.1. Scope

The catalog MAY advertise HTTP, OCI, Git, File, OPC UA, MQTT, or extension
bindings. [Shared federation][Federation] defines the read operations and
Registry context established after selection. A catalog does not have to
implement those bindings, serve an HTTP facade for them, proxy their
contents, or provide a materialized view.

A catalog's own `category` Groups and `registry` Resources MAY be federated
using the shared federation rules and a compatible catalog model. The resulting
view combines catalog descriptions; it does not combine the contents of every
Registry they describe. A resolver needs an initial access context and
composition policy for the catalog view. An advertised Registry is not
automatically added to that view, nor does its advertisement authorize another
traversal. Federation policy and cycle limits continue to apply.

This specification does not define replication, synchronization, automatic
dependency traversal, write-through, conflict resolution, or credential storage.
It does not change domain document formats or require remote Registries to
adopt the catalog's model.

## 2. Notations and Terminology

The key words "MUST", "MUST NOT", "REQUIRED", "SHALL", "SHALL NOT",
"SHOULD", "SHOULD NOT", "RECOMMENDED", "MAY", and "OPTIONAL" in this
document are to be interpreted as described in [RFC 2119][RFC2119].

Core defines Registry, Group, Resource, Meta, and Version. It also defines
XID, API view, and document view. This specification uses these additional
distinctions:

- **Catalog:** An xRegistry containing entries that describe independently
  administered Registries or discovery-only websites.
- **Category:** A Group organizing Registry entries in the catalog.
  A Category does not define a registry domain, transport, or authority.
- **Catalog entry:** A `registry` Resource within a Category.
- **Catalog-description Version:** A Version of that entry's description.
- **Target Registry:** The independently administered Registry described
  by a Catalog entry. It has its own root, model, capabilities, and ID scopes.
- **Advertisement:** A metadata object describing one access method for the
  target Registry.
- **Registry context:** The selected logical Registry and access context
  within which a target XID is interpreted.
- **Revision pin:** A binding-specific immutable snapshot reference,
  distinct from both catalog and target Resource Version IDs.
- **Registry identity:** A URI naming the logical target Registry
  independently of catalog entries and access methods. See
  [`registryuri`](#48-registryuri).
- **Intermediary:** A component that serves an access method for the
  target Registry without hosting it, such as a protocol bridge. See
  [`via`](#515-via).

The catalog root's `registryid`, the entry's `registryid`, and the target
Registry root's `registryid` are independently scoped and need not match.
A URI, Category membership, label, or equal XID in separate Registries does
not establish global entity identity.

Equal [`registryuri`](#48-registryuri) values in catalog entries assert
the same logical target Registry. The [identity check](#64-identity-check)
compares the assertion with what the selected root reports.

All attribute names introduced here are lowercase Core attribute names.
Profile identifiers and relationship types are string values, not new
Group or Resource type names.

## 3. Registry Model

The authoritative xRegistry extension model in [model.json](model.json)
defines the catalog as a compact `modelsource`. An implementation MUST apply
both that model and this specification's semantic constraints. Core is
authoritative for entity IDs, navigation, labels, Version management, and Meta
attributes.

All seven domain attributes describe a catalog-description Version. The model
therefore defines them in the Resource's `attributes` map, not Core's reserved
`resourceattributes` map. The model defines no `metaattributes`.
Resource-wide extensions belong in `metaattributes`, as defined by
[the model language][Model attributes].

The fragment shows the domain shape. Core attributes are omitted. A `?` marks
an OPTIONAL attribute, and `*` permits zero or more occurrences.

```yaml
{
  "categories": {
    "<categoryid>": {
      "registries": {
        "<registryid>": {
          "versions": {
            "<versionid>": {
              "registryuri": "<URI>", ?
              "xregurl": "<URL>", ?
              "weburl": "<URL>", ?
              "registrytypes": [ "<STRING>" * ], ?
              "authority": "<URI>", ?
              "federationprofiles": [
                {
                  "binding": "<STRING>",
                  "endpoint": "<URI>",
                  "priority": <UINTEGER>, ?
                  "parameters": { ... }, ?
                  "via": "<URI>" ?
                } *
              ], ?
              "relationships": [
                {
                  "type": "<STRING>",
                  "target": "<URI>",
                  "labels": { "<STRING>": "<STRING>" * } ?
                } *
              ] ?
            } *
          }
        } *
      }
    } *
  }
}
```

### 3.1. Hierarchy

The Group singular name MUST be `category` and its collection name MUST
be `categories`. The Resource singular name MUST be `registry` and its
collection name MUST be `registries`. Canonical entry XIDs have the form:

```text
/categories/<categoryid>/registries/<registryid>
```

A catalog-description Version XID appends `/versions/<versionid>` to the
entry XID. The entry's Meta entity XID appends `/meta` instead.
All identifiers MUST follow
[Core ID rules][Core IDs]. IDs MUST be unique case-insensitively within
their parent scope, but lookups MUST be case-sensitive. For example,
`Catalog` and `catalog` MUST NOT identify different siblings. A lookup
using the wrong case MUST be treated as not found, not normalized to an
existing ID.

IDs MUST contain 1 to 128 ASCII characters. The first character MUST be a
letter, digit, or `_`. Subsequent characters MUST be letters, digits,
`_`, `.`, `~`, `:`, `@`, or `-`. Storage mappings MUST preserve the original
IDs and their scopes without weakening this grammar or introducing case-only
duplicate siblings. For example, `schema:main` is a valid Core ID even on a
platform that prohibits `:` in a filename: an ID is not a raw filesystem
name. Equal IDs in distinct parent or model-type scopes do not imply identity.

Every catalog entry MUST belong to a Category. Category IDs have no fixed set.
A Producer MUST NOT assume that a Category ID selects a protocol, grants
trust, or proves a target model. Empty Categories are valid. A catalog MAY
host other Group types in addition to this domain.

Registry Resources MUST have `hasdocument: false`, so their metadata is their
document. This domain defines no separate `registry` document,
`registrybase64` content, or `registryurl` document locator. The `xregurl`
domain attribute does not replace a Core document locator.

### 3.2. Versions and References

Each non-alias entry MUST have at least one catalog-description Version.
Core determines its default Version through `meta.defaultversionid`. A
Consumer MUST NOT select a description by sorting Version IDs, endpoint
tags, or timestamps instead.

An endpoint, authority, type assertion, or relationship is description data.
Core permits changing that data by updating a Version or creating another
Version. This domain requires neither immutable descriptions nor a target
snapshot for every catalog Version. When a Consumer needs a stable snapshot,
it MUST use the selected binding's revision rules.

The following values MUST NOT be substituted for one another:

- The `versionid` of a catalog description.
- The `versionid` of a Resource in the target Registry.
- A Git commit or an OCI snapshot digest.
- The `modelversion` of a Group or Resource model.

An entry MAY use Core `meta.xref` to alias another same-typed Resource in the
same catalog. Core's [cross-reference rules][Core xref] for one-hop processing,
source-relative identity, document-view serialization, and dangling references
MUST remain unchanged. An absolute endpoint MUST NOT be placed in `meta.xref`,
and consumers MUST NOT transitively follow a target Resource's own `xref`.

Following an advertisement instead establishes a separate Registry context.
It does not make the remote document or Resource a Core alias.

### 3.3. Document View

Document-view serialization MUST follow Core's
[Multiple Document View][Core multiple document view] and the
[`doc` flag][Core doc]. In particular, it MUST:

- Suppress inherited default-Version attributes on Resources.
- Suppress `formatvalidated` and `compatibilityvalidated` on Versions.
- Suppress `shortself` on every entity.
- Exclude alias-target attributes from the source Resource and its Meta
  entity, even if the target is separately included elsewhere in the
  document. The source retains its own identity and Core `xref`.
- Serialize Resources and Versions as xRegistry metadata, not as separate
  domain document bytes.

If, and only if, the referenced entity or collection is included in the
serialized output, the Core navigation attributes `self`, `<COLLECTION>url`,
`metaurl`, and `defaultversionurl` MUST become `#JSON-POINTER` references.
Each pointer MUST locate its target within the current response document,
using JSON Pointer escaping, and MUST NOT include a protocol suffix such as
`$details`. Its base is not necessarily the catalog Registry root.

If the referenced entity or collection is not included, the applicable
absolute Core API URL MUST be retained rather than inventing a pointer to
absent data.

This conversion MUST NOT rewrite `xid`, `meta.xref`, or catalog-root
`relationships.target` values as document-local pointers. Their catalog
scope remains unchanged. A storage filename is not a replacement base.

The following abbreviated document-view response is based on
[`multi-profile-catalog.json`](samples/multi-profile-catalog.json). The
`public` Category is the response root. The response includes the `schemas`
entry and its Meta entity, but not the entry's Versions. Unrelated Core
attributes are omitted from the example. The absolute URLs use the
illustrative catalog API root `https://catalog.example/xregistry`.

```json
{
  "categoryid": "public",
  "self": "#",
  "xid": "/categories/public",
  "registriesurl": "#/registries",
  "registries": {
    "schemas": {
      "registryid": "schemas",
      "self": "#/registries/schemas",
      "xid": "/categories/public/registries/schemas",
      "metaurl": "#/registries/schemas/meta",
      "meta": {
        "registryid": "schemas",
        "self": "#/registries/schemas/meta",
        "xid": "/categories/public/registries/schemas/meta",
        "defaultversionid": "2",
        "defaultversionurl": "https://catalog.example/xregistry/categories/public/registries/schemas/versions/2"
      },
      "versionsurl": "https://catalog.example/xregistry/categories/public/registries/schemas/versions"
    }
  }
}
```

The Category's `self` is `#` because it identifies the response root.
The other `self` values, `registriesurl`, and `metaurl` use document pointers
to included data. The Meta entity's `defaultversionurl` and the entry's
`versionsurl` target omitted data, so they remain absolute API URLs. `xid`
remains the catalog-scoped identity. If a relationship is present, its
`target` likewise remains a catalog reference even when the target entry
is included.

When a document-view request targets an alias's `versions` collection or one
of its Versions, the server MUST generate
[Core `cannot_doc_xref`][Core alias doc] rather than resolve the target or
follow an alias chain. Reading the alias Resource itself in document view
remains valid and MUST preserve Core's non-expanding serialization.

## 4. Catalog Attributes

Unless stated otherwise, the attributes in this section are OPTIONAL,
Version-specific, and can change between catalog-description Versions.
The normal Core extension rules apply to additional attributes permitted
by the model.

### 4.1. `xregurl`

- Type: URL.
- Description: The xRegistry *HTTP* API root of the described Registry.
- Constraints:
  - OPTIONAL.
  - MUST be an absolute HTTP or HTTPS Registry root URL without user
    information, a query, or a fragment.
  - MUST NOT be interpreted as a catalog entry XID or a document URL.
  - When supplied with explicit `http` advertisements, at least one
    explicit endpoint MUST match it exactly, as specified in
    [advertisement selection](#62-advertisement-selection).
  - Producers MUST omit `xregurl` if a matching explicit HTTP
    advertisement declares [`via`](#515-via).
  - Its presence is not evidence that the target is reachable or supports
    the Consumer's Core version.
- Examples:
  - `https://schemas.example.com/xregistry`

### 4.2. `weburl`

- Type: URL.
- Description: A human-facing website associated with the entry.
- Constraints:
  - OPTIONAL.
  - MUST be a URL, not an instruction to discover an API automatically.
  - A relative URL MUST be resolved against the catalog Registry root URL,
    treated as a directory. It MUST NOT be resolved against the entry's
    Version URL, an advertised endpoint, or a document's storage path.
  - Without that external catalog URL context, a relative value MAY be
    retained and displayed as supplied. The Consumer MUST NOT guess a base
    URL to resolve it.
  - MUST NOT contribute a federation candidate, even if its scheme is
    HTTP or HTTPS.
- Examples:
  - `https://hub.docker.com/`
  - `about/registries`

### 4.3. `registrytypes`

- Type: Array of strings.
- Description: URI identifiers of domain specifications or models that
  the Producer advertises for the target Registry.
- Constraints:
  - OPTIONAL. An empty array makes no type assertion.
  - Each item MUST be a nonempty absolute URI that identifies a domain or a
    model, rather than a display name such as `schema`.
  - This specification defines no fixed set of domains. Multiple domain
    identifiers MAY be advertised for one target.
  - An identifier denotes only the specification or model it identifies.
    An unversioned URI MUST NOT imply a particular `modelversion`.
  - To identify a particular revision, producers SHOULD use a URI that
    identifies that revision explicitly. When resolving a target Registry,
    Consumers MUST inspect its model for its actual version and compatibility
    declarations as specified in [Section 6.3](#63-consistency-and-failure).
    Reading the catalog description alone does not require that inspection.
  - Array order and duplicate identifiers MUST NOT affect binding
    selection. The list is not a target capability response or proof of
    model compatibility.
- Examples:
  - `https://xregistry.io/xreg/domains/schema/specs/model.json`
  - `https://models.example.com/events/1.0/model.json`

### 4.4. `authority`

- Type: URI.
- Description: An identifier for the target Registry's administrative
  authority, such as an organization responsible for its contents.
- Constraints:
  - OPTIONAL.
  - MUST identify an administrative party, not convey credentials.
  - An absolute URI is RECOMMENDED. A relative URI uses the catalog-root
    base and unavailable-base rules defined for `weburl`.
  - MUST NOT be treated as authentication, authorization, a certificate,
    a trust anchor, or proof that the named party endorsed the entry.
  - A shared value MUST NOT establish that two Registries are identical.
- Examples:
  - `urn:example:organization:platform-team`
  - `https://example.com/organizations/platform`

### 4.5. `federationprofiles`

- Type: Array of objects.
- Description: Ordered advertisements of access methods for the logical
  Registry the entry describes.
- Constraints:
  - OPTIONAL. An empty array advertises no explicit access methods.
  - Each object MUST satisfy [Section 5](#5-federation-advertisements).
  - Multiple advertisements MAY use the same `binding` value or endpoint.
  - Producers MUST preserve array order. It determines preference when
    priorities are equal.
  - Multiple advertisements assert access to the same logical Registry,
    which [`registryuri`](#48-registryuri) names when present. They do not
    guarantee identical state or interchangeable revision identifiers.
- Examples:
  - The advertisements in
    [multi-profile-catalog.json](samples/multi-profile-catalog.json).

### 4.6. `relationships`

- Type: Array of objects.
- Description: Typed, descriptive links from this entry to catalog entries.
- Constraints:
  - OPTIONAL. An empty array asserts no relationships.
  - Each object MUST satisfy [Section 7](#7-descriptive-relationships).
  - Relationship order MUST NOT control profile preference.
  - Relationships MUST NOT imply synchronization, automatic traversal,
    write propagation, or trust.
- Examples:
  - The relationships in
    [relationships-catalog.json](samples/relationships-catalog.json).

### 4.7. Core Labels

Labels retain their [Core definition][Core labels]. They are OPTIONAL maps
of ordinary key/value strings, not mandatory localized names. An absent
map, an empty map, and an empty string value are valid. Keys MUST follow
Core map-key rules. This specification assigns no language-tag meaning.

Version labels describe that catalog-description Version. Meta labels
remain Resource-wide Core metadata and MUST NOT silently replace Version
labels during selection. An application MAY use language-like keys by
agreement without changing Core comparison rules.

### 4.8. `registryuri`

- Type: `uriabsolute`.
- Description: The
  [Registry identity](../../federation/spec.md#registry-identity) of the
  logical target that the entry describes.
- Constraints:
  - OPTIONAL. When present, it MUST be an absolute URI without a
    fragment. Compare decoded strings exactly, without normalization.
  - The model declares Core `matchversions`. Presence and exact value
    MUST agree across the entry's description Versions. Producers MUST
    create a new entry to name a different Registry or to supply an
    identity when earlier description Versions omitted it.
  - MUST NOT be used as an endpoint, an XID, or a retrieval instruction,
    and MUST NOT contribute an advertisement.
  - Supplies the expected value in the [identity check](#64-identity-check).
    Equal values in different entries assert the same Registry, not the
    same advertisements, `authority`, relationships, or state.
- Examples:
  - `urn:example:registry:supplier`

## 5. Federation Advertisements

### 5.1. Common Fields

An advertisement contains `binding`, `endpoint`, OPTIONAL `priority`,
OPTIONAL `parameters`, and OPTIONAL `via`. The object MUST NOT contain
other fields.
Parameter names MUST follow the model's Core attribute-name rules.
Profile-specific extensions belong inside `parameters`.

#### 5.1.1. `binding`

- Type: String.
- Description: The binding discriminator.
- Constraints:
  - REQUIRED and MUST be nonempty.
  - MUST be compared case-sensitively, without normalization.
  - This specification defines `http`, `oci`, `git`, `file`, `opcua`, and
    `mqtt`. Other nonempty strings are valid catalog data.
  - An unknown value MUST NOT be executed as a known binding. For example,
    `HTTP` is not an alias for `http`.
- Examples:
  - `http`
  - `com.example.discovery`

#### 5.1.2. `endpoint`

- Type: URI.
- Description: The serving location interpreted by the selected binding.
- Constraints:
  - REQUIRED.
  - MUST be an absolute URI satisfying the selected binding's endpoint rules.
  - MUST NOT contain user information or embedded credentials.
  - MUST NOT be interpreted as a global entity identifier or an XID.
  - A snapshot selector belongs in the binding parameters when so defined.
    Consumers MUST NOT infer one from an unrelated URL component.
- Examples:
  - `https://schemas.example.com/xregistry`
  - `oci://artifacts.example.com/team/schemas`

#### 5.1.3. `priority`

- Type: Unsigned integer.
- Description: The Producer's preference among advertisements.
- Constraints:
  - OPTIONAL. Absence MUST be interpreted as `0`.
  - MUST be an integer greater than or equal to zero, not a string,
    fractional number, or boolean.
    This is the mathematical value constraint of Core `uinteger`, not an
    unsigned-only JSON token grammar. Integer-valued decimal and exponent
    notation, such as `0.0` and `1e0`, are valid. Negative zero has value zero.
    These spellings do not require rewriting retained metadata.
  - Lower values MUST sort before higher values after caller selection
    and policy are applied. Equal values retain original array order.
  - The absence rule is a selection default, not a Core model `default`
    that mandates serialization of this attribute.
- Examples:
  - `0`
  - `20`

#### 5.1.4. `parameters`

- Type: Object.
- Description: Binding-specific access and revision parameters.
- Constraints:
  - OPTIONAL. Absence MUST be interpreted as an empty object.
  - Built-in profiles MUST supply the parameters marked REQUIRED below.
  - Unknown parameters MAY be retained in catalog metadata.
    [Advertisement selection](#62-advertisement-selection) filters and ranks
    candidates before checking the selected candidate's binding parameters.
    If a selected built-in advertisement contains an unknown parameter, the
    resolver MUST report `unsupported_operation` before accessing the
    endpoint and MUST NOT try another advertisement in the same operation.
  - Credentials, bearer tokens, passwords, and private keys MUST NOT be
    included. Authentication configuration is external to the catalog.
  - The empty-object default is a processing rule, not a non-scalar Core
    model default.
- Examples:
  - `{}`
  - `{"reference": "stable"}`

#### 5.1.5. `via`

- Type: `uriabsolute`.
- Description: The identity of an intermediary serving this access
  method, such as a protocol bridge.
- Constraints:
  - OPTIONAL. Absence makes no assertion about intermediaries.
  - MUST be an absolute URI without a fragment, compared as an exact
    decoded string without normalization.
  - MUST NOT be used as an endpoint, the target Registry's identity,
    authentication, or authorization.
  - The enclosing description Version MUST supply
    [`registryuri`](#48-registryuri). The resolver MUST apply the
    [identity check](#64-identity-check) if it selects this advertisement.
  - Caller choice and access policy MAY narrow candidates by `via` under
    [Section 6.2](#62-advertisement-selection). `via` does not change
    ranking.
  - A component serving its own combined view advertises that
    federating Registry. It reports the view's own identity if assigned,
    not a source's identity through `via`.
- Examples:
  - `urn:example:gateway:opcua-mqtt`

### 5.2. HTTP

The `http` profile provides access to the target Registry through the
[Core HTTP binding][HTTP]. Its endpoint MUST be an absolute HTTP or HTTPS URL
of that Registry's root, with no query or fragment. It MUST NOT point to a
Group, Resource, Version, website, or domain document in place of the root.
The `http` profile defines no parameters. A selected HTTP advertisement's
`parameters` object, if present, MUST be empty. Any member triggers the
[unknown-parameter rule](#514-parameters).

Before using the target, a resolver retrieves its model and capabilities
and checks Core version support. The endpoint's URL scheme alone does not
establish that support.

```json
{
  "binding": "http",
  "endpoint": "https://schemas.example.com/xregistry"
}
```

### 5.3. OCI

The `oci` profile accesses Registry snapshots in an OCI Distribution
repository. Its endpoint MUST have the form `oci://host/repository`. A port
MAY be included in the authority. The endpoint MUST NOT embed a tag, digest,
query or fragment. The `oci` scheme is a binding locator defined by this draft,
not a new Core HTTP endpoint.

#### 5.3.1. `parameters.reference`

- Type: String.
- Description: The tag or SHA-256 digest selecting a Registry snapshot root.
- Constraints:
  - REQUIRED.
  - MUST be an OCI tag or `sha256:` followed by 64 lowercase hexadecimal
    digits, using [OCI Distribution][OCI Distribution] reference syntax.
  - A tag MUST contain 1 to 128 ASCII characters. Its first character
    MUST be alphanumeric or `_`. Subsequent characters MUST be
    alphanumeric, `_`, `.`, or `-`.
  - A tag is mutable. A resolver MUST pin the resolved root digest for
    the operation. The digest identifies exact published bytes.
  - MUST NOT replace a target XID or target Resource `versionid`.
- Examples:
  - `stable`
  - The digest-pinned advertisement in
    [multi-profile-catalog.json](samples/multi-profile-catalog.json).

Native OCI access does not require an xRegistry HTTP facade. Packaging,
graph completeness, and content verification belong to the OCI federation
binding, not to the catalog. The [OCI image specification][OCI Image] alone
does not establish conformance to that binding.

### 5.4. Git

The `git` profile reads a Registry snapshot from a repository. Its endpoint
MUST be an absolute HTTPS repository URL without a query or fragment. It
MUST NOT be a hosting website's file-view URL. The `git` profile does not
advertise shell commands, SSH credentials, or arbitrary repository execution.

#### 5.4.1. `parameters.revision`

- Type: String.
- Description: The input revision from which the Registry snapshot is read.
- Constraints:
  - REQUIRED.
  - MUST be a complete `refs/...` reference satisfying the
    [Git binding's reference-name rules](../../bindings/git.md#advertisement),
    or a complete 40-digit SHA-1 or 64-digit SHA-256 hexadecimal object ID.
  - Abbreviated object IDs, unqualified branch names such as `main`,
    `HEAD`, and revision expressions MUST NOT be used.
  - Before traversal, the resolver MUST resolve either input form to one
    commit, peeling annotated tags as specified by the
    [Git binding](../../bindings/git.md#revision-and-object-selection).
    If the selected reachable object cannot resolve to a commit, the resolver
    MUST report `invalid_package`. The resolver instead reports
    `not_found` for an unknown ref or unavailable initial commit
    selection, as defined by the
    [Git binding's error rules](../../bindings/git.md#errors-and-security).
    The resolver MUST keep the resolved commit pinned for the complete
    operation.
  - A Git object ID MUST NOT be substituted for an OCI content digest or
    an xRegistry Version ID.
- Examples:
  - `refs/heads/main`
  - `refs/tags/catalog-2026-09`

#### 5.4.2. `parameters.path`

- Type: String.
- Description: The directory containing the Registry document-tree root
  within the selected commit.
- Constraints:
  - OPTIONAL. Absence MUST select `xregistry`.
  - The empty string MUST select the repository root.
  - A nonempty value MUST be a portable relative directory path using `/`
    as its segment separator. It MUST NOT contain an empty, `.`, or `..`
    segment, a backslash, a drive prefix, or an absolute-path prefix.
  - The selected path MUST remain within the repository tree. Consumers
    MUST NOT reinterpret it as an operating-system command or a URL.
- Examples:
  - `xregistry`
  - `catalogs/public`
  - `""`

Git and File document-tree access select the same logical document format
defined by the federation family. The repository path is not an XID and
does not remove Group or Resource type names from entity identities.

### 5.5. File

The `file` profile reads a Registry representation from a directory. Its
endpoint MUST be an absolute [file URI][File URI] that identifies that
directory, with no query or fragment. The selected binding and caller remain
responsible for filesystem authority, containment, and access policy. A
locator does not grant permission to read a local or network path.

#### 5.5.1. `parameters.layout`

- Type: String.
- Description: The representation found at the selected directory root.
- Constraints:
  - REQUIRED.
  - MUST be exactly `document-tree` or `oci-layout`.
  - `document-tree` selects a directory with the shared Registry document
    tree. `oci-layout` selects an OCI image layout.
  - A Consumer MUST NOT guess a layout by trying one interpretation after
    another fails.
- Examples:
  - `document-tree`
  - `oci-layout`

#### 5.5.2. `parameters.reference`

- Type: String.
- Description: The selected Registry snapshot root in an OCI image layout.
- Constraints:
  - REQUIRED when `layout` is `oci-layout`.
  - MUST be absent when `layout` is `document-tree`.
  - MUST use the tag or SHA-256 digest syntax defined for
    [OCI `reference`](#531-parametersreference).
  - The File and OCI bindings determine root selection within the layout.
    A layout containing multiple roots MUST NOT cause an arbitrary choice.
- Examples:
  - `stable`

```json
{
  "binding": "file",
  "endpoint": "file:///C:/catalog-cache/schemas/",
  "parameters": {
    "layout": "document-tree"
  }
}
```

### 5.6. OPC UA

The `opcua` profile accesses a Registry through the [native binding][OPC UA].
Its endpoint MUST be a native OPC UA endpoint URL as defined by that binding.
It identifies a serving location, not the Server Application URI or Namespace
URI. The native binding defines supported transport profiles and endpoint
discovery, including
[advertisement and Registry selection][OPC UA selection] and
[structured reference resolution][OPC UA references].

#### 5.6.1. `parameters.registryroot`

- Type: String.
- Description: A portable NodeId string identifying the Registry root in
  the selected OPC UA Server.
- Constraints:
  - REQUIRED.
  - MUST use the OPC UA portable NodeId string representation.
  - A nonstandard namespace MUST be identified with `nsu=`, not a
    persisted `ns=` index. The resolver maps that Namespace URI to the
    selected Server's namespace table.
  - Standard namespace identifiers MAY omit the namespace component.
  - A Server table index or an Application URI MUST NOT be substituted
    for the endpoint or the Registry root.
- Examples:
  - `nsu=urn:example:xregistry;s=Registries/PublicSchemas`

#### 5.6.2. `parameters.applicationuri`

- Type: URI.
- Description: The expected identity of the Server application.
- Constraints:
  - OPTIONAL.
  - MUST be an absolute Application URI, not an endpoint URL inferred
    from its spelling.
  - When present, the selected Server application MUST match this
    identity under the native binding's verification rules.
  - This assertion MUST NOT replace certificate and trust verification.
- Examples:
  - `urn:example:ua:catalog-server`

#### 5.6.3. `parameters.transportprofileuri`

- Type: URI.
- Description: The requested OPC UA transport profile.
- Constraints:
  - OPTIONAL.
  - MUST be an absolute URI identifying the requested OPC UA transport
    profile.
  - When resolving a selected advertisement, a Consumer that does not
    recognize or support the requested profile MUST report
    `unsupported_operation`. It MUST NOT drop the request to select a weaker
    transport. The selected endpoint MUST match the requested profile under
    the [native binding's selection rules][OPC UA selection].
- Examples:
  - `http://opcfoundation.org/UA-Profile/Transport/uatcp-uasc-uabinary`

The native binding's companion model is a proposal, not an adopted OPC
Foundation xRegistry standard. This domain does not define a Cloud Library
bridge, NodeSet export domain, or additional OPC UA Services.

### 5.7. Extensions

The model's advisory `enum` permits extension `binding` values. An extension
SHOULD use a collision-resistant name under its publisher's control and
document its endpoint, parameters, version rules, security properties, and
conformance requirements.

Unknown profiles remain valid catalog descriptions when their common
fields are valid. A Consumer that does not implement their semantics MUST
exclude them from supported resolution candidates. It MUST NOT infer a
known binding from their endpoints. Parameters in an extension profile are
owned by that extension. Their names do not activate built-in semantics.

### 5.8. MQTT

The `mqtt` profile provides access to an exposed Registry view through the
[MQTT 5.0 RPC binding](../../bindings/mqtt.md). The endpoint MUST be a
broker URI of the form `mqtts://host[:port]`, with no credentials, path,
query, or fragment. `parameters.topicbase` is REQUIRED and MUST meet the
binding's topic-base rules. The broker and topic base select the view;
they do not identify an entity within it. No other parameters are defined.
See the binding's [advertisement rules](../../bindings/mqtt.md#advertisement)
for validation and port selection. The binding also defines a native
xRegistry API for clients that address the Registry directly; catalog
discovery does not grant authorization to write to it.

## 6. Discovery and Selection

The catalog and the Registry it describes have separate identity and
revision scopes. Selecting a catalog-description Version chooses
advertisement metadata. Resolving a target XID happens only after a
binding establishes the target Registry context.

**Figure 1 — Catalog selection establishes a separate target context.**
The diagram is informative. Selection and identity rules remain in this
section and the linked federation clauses.

```mermaid
flowchart TB
  subgraph Catalog["Catalog scope"]
    direction LR
    Entry["Catalog entry<br/>catalog XID"] --> Description["Selected description Version"]
    Description --> Ads["Advertisements and xregurl when present"]
  end
  subgraph Selection["Advertisement selection"]
    direction LR
    Caller["Caller choice, binding support and policy"] --> Eligible["Rank eligible candidates by priority,<br/>then array order"]
  end
  Ads --> Eligible
  subgraph Target["Target Registry scope"]
    direction LR
    Context["Binding context<br/>revision pin when defined"] --> Root["Registry root<br/>target registryid"]
    Root --> XID["Target XID"] --> Version["Target Resource Version"]
  end
  Eligible --> Context
```

Catalog-entry XIDs, catalog-description Version IDs, target Registry
identity, target XIDs, and binding revision pins are distinct values. A
target Resource Version is selected within the target Registry context.
It is not the catalog-description Version or a binding revision pin.

### 6.1. Entry Selection

A Consumer MUST select the containing catalog, Category, and catalog entry
before interpreting advertisements. XIDs are resolved within that catalog
only. When selecting by a label, the Consumer MUST name the collection and
use [Core string matching][Core filter] and the
[shared selector rules][Selectors].

Label values are literal strings, including the empty string. An absent
label does not match. String matching is case-insensitive under Core. This
domain MUST NOT impose NFC normalization, language-key selection, or a
case-sensitive alternate default. A Consumer MUST examine every necessary
page before reporting a unique match. Zero matches yield `not_found`.
Multiple matches yield `ambiguous`, not an arbitrary first entry.

The Consumer MUST select an explicit catalog-description Version if the
caller supplied one. Otherwise it MUST use the Core default Version.
In document view, the Consumer obtains that Version through the entry's
Meta entity and Versions collection. It MUST NOT merge advertisements
from different description Versions.

### 6.2. Advertisement Selection

Selection MUST use the following procedure:

1. Validate any `registryuri` on the selected description Version. Read
   the explicit `federationprofiles` array in its original order, treating
   an absent array as empty. Validate common advertisement fields and
   preserve unknown `binding` values as catalog data. Report
   `invalid_package` if any advertisement declares `via` and the
   selected description Version omits `registryuri`, even if the
   advertisement would not be selected.
2. If `xregurl` is present, validate it as an HTTP root. If explicit
   `http` advertisements also exist, at least one decoded `endpoint`
   string MUST match the decoded `xregurl` string exactly, without URI
   normalization. Otherwise the entry is contradictory and resolution
   MUST fail with `invalid_package`. Also report `invalid_package` if
   any matching explicit HTTP advertisement declares `via`. This check
   precedes filtering, so an implicit candidate cannot bypass the
   intermediary's access policy.
3. A present `xregurl` contributes an implicit `http` candidate with that
   endpoint, priority `0`, and empty parameters, ordered after the explicit
   advertisements. Its selection defaults MUST NOT be inherited from a
   different explicit candidate.
4. Apply the caller's choice, if any, such as a `binding` value or a specific
   advertisement by original array position. If the caller explicitly
   selects a specific advertisement and policy denies it, report
   `policy_denied`.
5. From the matching advertisements (all advertisements if the caller did
   not narrow the choice), exclude `binding` values the Consumer does not
   support. If none remain, report `unsupported_binding`. Apply access
   policy to the supported candidates, including any `via`. If all are
   denied, report `policy_denied`; otherwise continue with the permitted
   candidates.
   The Consumer MUST NOT contact a denied target.
6. Order eligible candidates by ascending priority, treating an absent
   value as `0`. Preserve original array order for equal priorities,
   including the appended implicit candidate.
7. Select the first candidate. Validate its binding parameters, establish
   the target Registry context, and perform the shared federation
   operation. The resolver MUST report `unsupported_operation` for an
   unknown parameter in the selected built-in profile and MUST NOT retry
   selection with that parameter removed.

Repeated advertisements are permitted. Exact duplicates do not create
ambiguous Registry selection: the first equally ranked candidate wins.
Candidates with the same endpoint but different parameters or priorities
MUST retain those distinctions. In particular, a matching explicit HTTP
advertisement does not change the implicit candidate's zero priority.
Map iteration order MUST NOT be used to rank advertisements.

Caller choice and policy narrow the candidate set before ranking by priority.
Priority neither replaces an explicit choice nor bypasses access policy.

| Selection input | Result |
| --- | --- |
| Caller choice and policy leave multiple eligible candidates | Lower priority is preferred. Original array order breaks ties. |
| Caller choice leaves one eligible candidate | That candidate is selected, regardless of a different candidate's lower priority. |
| No caller choice | Priority and then original array order select among eligible candidates. |
| Caller explicitly selects a denied advertisement, or policy denies all otherwise supported matching candidates | Report `policy_denied`. |
| No supported candidate matches the choice, or none is supported when there is no choice | Report `unsupported_binding`, unless the caller explicitly selected a denied advertisement. |

The [multiple-profiles example](samples/multi-profile-catalog.json)
illustrates the candidate inputs.

After selection, target XIDs and reads use the selected
[federation Registry context][Federation identity] and
[read operations][Federation read].

### 6.3. Consistency and Failure

An entry's advertisements assert access to a common logical target; its
contents can differ between access methods at a given instant. A Consumer MUST
record the chosen catalog entry, description Version, advertisement, and binding
revision separately from target entity IDs. It MUST NOT equate two target
snapshots solely because their endpoint URLs, labels, or `registryid` values
match.

Under the [shared Federation read procedure][Federation read], the
Consumer MUST obtain the model, check the supported Core and binding
versions, and obtain or derive the enabled capabilities of the selected
Registry view. Neither `registrytypes` nor a successful endpoint
connection replaces those checks. If the available evidence shows that
advertisements identify different logical Registries, the Consumer MUST
report that inconsistency as a resolution failure rather than merge them.
A missing or different identity fails the [identity check](#64-identity-check).
This check does not require contacting unselected endpoints.

Once a candidate has been selected, the Consumer MUST NOT fall back to
another candidate after a failure. A caller MAY initiate a new operation
with an explicit alternative after inspecting the failure. This specification
does not authorize automatic retries through weaker trust or integrity
mechanisms.

### 6.4. Identity Check

When the selected description Version supplies `registryuri`, the resolver
MUST use it as the expected identity under
[Federation Read Operations](../../federation/spec.md#read-operations).
After the binding establishes the target context and before resolving
the requested XID or returning a result, the resolver MUST compare that
expectation with the selected root's identity under
[Federation Registry Identity](../../federation/spec.md#registry-identity).
If a successful root read supplies no identity or a different valid one,
the resolver MUST report `integrity_error` and MUST NOT try another
advertisement. A root read failure retains its own outcome.

A match establishes that the selected context claims the described
Registry. It does not authenticate the claim, establish equal state, or
replace binding checks such as
[`applicationuri`](#562-parametersapplicationuri). For `via`, caller
policy MUST authorize the serving peer and configured route for the
target Registry.

If the description Version omits `registryuri`, the caller can still
supply an expectation. When no expectation applies, the resolver does
not compare identities. It reports a source identity in origin
information only when the source reports one and policy permits disclosure.

## 7. Descriptive Relationships

A relationship contains REQUIRED `type` and `target` fields and OPTIONAL
Core `labels`. No other fields are defined in the relationship object.

### 7.1. `type`

- Type: String.
- Description: The asserted relationship from this entry to the target.
- Constraints:
  - REQUIRED and MUST be nonempty.
  - Defined values MUST be recognized case-sensitively. Other values
    remain valid extensions and MUST NOT acquire a built-in meaning.
  - The following built-in meanings are descriptive assertions, not
    resolution or synchronization instructions.
- Examples:
  - `derived-from`
  - `com.example.curated-with`

| Value | Meaning |
| --- | --- |
| `depends-on` | Source contents can refer to target contents. |
| `derived-from` | The target is asserted to be a source of provenance. |
| `supersedes` | The source is the publisher's suggested replacement. |
| `mirrors` | The source is asserted to be a copy of target contents. |
| `federates-with` | Source and target are intended for a consuming view. |

`mirrors` MUST NOT be treated as proof of matching bytes, revision,
completeness, or freshness. `supersedes` MUST NOT automatically redirect
selection, and `depends-on` does not enumerate all transitive dependencies.

### 7.2. `target`

- Type: URI.
- Description: The catalog entry about which the relationship is asserted.
- Constraints:
  - REQUIRED.
  - A leading `/` MUST denote a catalog-root Resource XID of the form
    `/categories/<categoryid>/registries/<registryid>`. It MUST NOT be a
    network-path reference beginning `//`.
  - An absolute URI MUST identify a catalog entry in another catalog,
    not merely a target Registry's serving endpoint. This is a Producer
    assertion. Catalog validators can check URI syntax without fetching the
    entry; validation need not verify that assertion by dereferencing the
    URI. If the containing catalog's URL is unavailable, an offline
    validator might not be able to tell whether the target is in a different
    catalog.
  - Other relative references, including `../`, bare IDs, and document
    fragments, MUST NOT be used.
  - The local base remains the containing catalog Registry, even when
    the relationship is read from a stand-alone Version document.
  - The target need not be available or present in the serialized
    document. A dangling descriptive link is valid catalog data.
- Examples:
  - `/categories/public/registries/canonical`
  - `https://catalog.example.net/categories/shared/registries/events`

### 7.3. `labels`

- Type: Map of strings to strings.
- Description: Ordinary Core labels describing this relationship.
- Constraints:
  - OPTIONAL and MAY be empty.
  - Keys and values MUST follow [Core label rules][Core labels],
    including permitting an empty string value.
  - MUST NOT select an endpoint, imply a language-key comparison rule, or
    establish trust.
- Examples:
  - `{"purpose": "discovery", "note": ""}`

Relationships MAY contain cycles and duplicate assertions. Consumers MUST
NOT traverse them automatically as part of ordinary entry selection.
An application explicitly traversing them MUST apply access policy,
cycle detection, and finite depth and size limits, and MUST report limits
rather than presenting truncated results as complete.

## 8. Error Handling

Catalog writers and servers MUST apply Core model, attribute, and entity
errors. For example, the server reports
[`invalid_attribute`](../../../core/spec.md#invalid_attribute) when a value
violates an attribute constraint and
[`unknown_attribute`](../../../core/spec.md#unknown_attribute) when Core
disallows an unrecognized attribute. This domain adds no Core error codes.

Resolution uses the [shared federation error vocabulary][Errors]. An offline
resolver reports `invalid_package` for malformed or contradictory catalog
input and `unsupported_operation` for unknown parameters in a selected
built-in profile. The
[advertisement-selection procedure](#62-advertisement-selection)
distinguishes `unsupported_binding` from `policy_denied`. If the resolver
cannot read the selected endpoint, it MUST report the applicable
[Federation error][Errors] rather than return an empty Registry as success.
The resolver reports `integrity_error` for an identity mismatch or an
absent expected identity on an otherwise successful root read.

Normal dangling Core `xref` serialization is not a new federation error.
A dangling descriptive relationship also does not invalidate its source
entry. If a caller explicitly requests the missing target, the resolver
reports `not_found` for that separate operation.

## 9. Security Considerations

A catalog is untrusted input unless independently authenticated. A URI,
`authority`, label, or relationship is an assertion, not authorization.
Consumers MUST establish endpoint trust and credentials independently.
Producers MUST NOT store credentials in URLs, parameters, labels, or other
catalog metadata.

Consumers MUST apply policy to the selected scheme, destination, and
operation before resolving an advertisement or explicitly following a
relationship. They MUST protect against requests to unintended local or
private services, filesystem escape, redirect loops, and resource
exhaustion. Redirects MUST NOT cause credentials to be forwarded to an
unauthorized destination.

Names, descriptions, labels, and websites MUST be treated as untrusted
display data. Consumers MUST NOT execute catalog strings, repository hooks,
or commands derived from them. Merely displaying `weburl` does not
authorize fetching it.

Digest and commit pins establish particular published bytes or repository
objects, not publisher authorization. Consumers MUST validate integrity
and publisher trust separately, including native OPC UA application and
certificate checks. Catalog mutation, mutable tags, and changing endpoints
can make previously observed descriptions stale.

Consumers MUST NOT treat `registryuri`, `via`, or an identity match as
authentication. Access through an intermediary requires authorization
of the serving peer and route, not just a matching relayed value.

## 10. Conformance

### 10.1. Base Catalog

A base catalog implementation MUST conform to Core 1.0-rc4, implement the
authoritative domain model, and preserve this specification's hierarchy,
metadata-only Resources, and Version semantics. It MUST accept conforming
entries without labels, `registrytypes`, `authority`, `relationships`,
`federationprofiles`, `xregurl`, `weburl`, or `registryuri`.

When a domain attribute is supplied, its types and semantic constraints
apply. Unknown `binding` values and relationship types MUST remain valid
catalog data if their common fields are valid. A base catalog is not
REQUIRED to implement any advertised transport or reachability check.

A base entry MAY describe only a website, or have no endpoint at all.
Failure to resolve such an entry MUST NOT retroactively invalidate its
base catalog conformance.

### 10.2. Federation-Resolvable Entry

A federation-resolvable entry MUST first be a conforming base entry. In
its selected description Version it MUST provide at least one valid
advertisement for a binding supported by the Consumer, either explicitly
or through `xregurl`, with all parameters needed to identify the target.
The consistency constraint between `xregurl` and explicit HTTP
advertisements MUST also hold when applicable.
If any advertisement declares `via`, the selected description Version
MUST supply `registryuri`.

These requirements are relative to the Consumer's supported bindings and
access policy. They do not guarantee that a given selection will succeed:
if the advertisement selected by [Section 6.2](#62-advertisement-selection)
fails parameter validation, another valid advertisement does not make that
operation succeed. A caller MAY start a new operation with an explicit
alternative as described in [Section 6.3](#63-consistency-and-failure). A
well-formed extension-only entry can be resolvable by an extension-aware
consumer and unsupported by another. Website-only data never satisfies
this class. No conformance claim guarantees current endpoint availability.

### 10.3. Catalog Consumer

A catalog Consumer that declares resolution conformance MUST implement the
selection procedure. It MUST preserve origin and revision distinctions. It
MUST conform to [shared federation][Federation] and each binding for which it
declares support. It MUST report unsupported operations and failures explicitly.
It is not REQUIRED to implement every built-in binding.

Read-only federation consumption does not prohibit independent,
authorized catalog editing under Core. Such editing MUST NOT cause
write-through to a target Registry.

## 11. Semantic Validation

Implementations validate the following semantics in addition to any
checks performed using the derived schemas:

- Nonempty identifiers,
- Absolute credential-free endpoints,
- Binding-specific parameters,
- Core metadata completeness,
- URI bases,
- HTTP consistency,
- Exact `registryuri` agreement across description Versions,
- The `via` dependency on `registryuri` and its exclusion of overlapping
  `xregurl` access,
- Deterministic selection.

JSON object order cannot encode advertisement preference.

Core and this specification govern when a derived description omits or
conflicts with a constraint.

## References

Normative dependencies for this working draft are the repository's Core
1.0-rc4 specifications and the companion unreleased federation contract.
External references below provide the named URI and transport syntax.
They do not imply that this domain is a published transport standard.

- [xRegistry Core 1.0-rc4][Core]
- [xRegistry Service Model 1.0-rc4][Model]
- [xRegistry HTTP Binding 1.0-rc4][HTTP]
- [xRegistry Federation working draft][Federation]
- [OPC UA native binding working draft][OPC UA]
- [RFC 2119][RFC2119]
- [RFC 3986][RFC3986]
- [RFC 8089: File URI Scheme][File URI]
- [OCI Image Specification 1.1.1][OCI Image]
- [OCI Distribution Specification 1.1.0][OCI Distribution]

The [hub root][Hub] and [observed hub model][Hub model] are informative
deployment evidence.

[Core]: ../../../core/spec.md
[Model]: ../../../core/model.md
[HTTP]: ../../../core/http.md
[Core IDs]: ../../../core/spec.md#singularid-id-attribute
[Core labels]: ../../../core/spec.md#labels-attribute
[Core xref]: ../../../core/spec.md#cross-referencing-resources
[Core doc]: ../../../core/spec.md#doc-flag
[Core multiple document view]: ../../../core/spec.md#multiple-document-view
[Core alias doc]: ../../../core/spec.md#cannot_doc_xref
[Core filter]: ../../../core/spec.md#filter-flag
[Model attributes]: ../../../core/model.md#groupsstringresourcesstringattributes
[Federation]: ../../federation/spec.md
[Selectors]: ../../federation/spec.md#selectors
[Errors]: ../../federation/spec.md#errors
[Federation identity]: ../../federation/spec.md#identity-and-references
[Federation read]: ../../federation/spec.md#read-operations
[OPC UA]: ../../bindings/opcua.md
[OPC UA selection]: ../../bindings/opcua.md#101-advertisement-and-registry-selection
[OPC UA references]: ../../bindings/opcua.md#102-structured-reference-resolution
[RFC2119]: https://www.rfc-editor.org/rfc/rfc2119
[RFC3986]: https://www.rfc-editor.org/rfc/rfc3986
[File URI]: https://www.rfc-editor.org/rfc/rfc8089
[OCI Image]: https://github.com/opencontainers/image-spec/tree/v1.1.1
[OCI Distribution]: https://github.com/opencontainers/distribution-spec/blob/v1.1.0/spec.md
[Hub]: https://hub.xregistry.io/xreg/
[Hub model]: https://hub.xregistry.io/xreg/model
