# Descriptor Registry - Design

<!-- words: describedby entityid entitytype GenericRecord -->
<!-- words: OpenUSD opc ua opcua thingdescription -->
<!-- words: hasdocument matchversions -->

Expose the portable Descriptor fields as native xRegistry Version metadata.
CloudEvents defines the portable representation and property profiles;
xRegistry stores and versions those fields and adds Core bookkeeping.
An ordinary GET therefore needs no adapter or alternate document view.

This rationale explains the [working draft](../spec.md). It does not add
requirements to the [portable CloudEvents contract][CE].

## 1. Why separate description from the event?

Several messages can use the same participant description, payload schema
and processing configuration. Listing every representation in every event
repeats that configuration and couples the envelope to its inventory.
An independently versioned description lets Consumers retrieve the inputs
selected by the event profile.

A catalog has the same need without messages: describe one entity through
several representations. Actor identity remains independent of conversation
roles. Processing descriptions do not become execution traces merely
because several actors use them.

## 2. Extension-owned properties

An extension defines its property at the root and chooses the shape that
fits its inputs. The telemetry example needs one writer identity, so
`opcua` is a single object. A Descriptor can describe several Things, so
`thingdescription` is keyed by name. Profiles
define selection where needed; the Registry does not select for them.

## 3. Native metadata rather than a stored document

A Resource document would preserve an opaque portable JSON body, but it
would introduce separate metadata and document views and require comparison
of document IDs with enclosing Registry IDs. Native metadata uses the same
Core IDs in the response and ordinary write processing.

The Resource has `hasdocument: false`. Its `*` attribute admits
extension-owned properties of type `any`. Core governs their names and
writes in a Registry, while the extension governs their values. A static
server can publish the same portable properties without Core metadata.

Core properties describe the Registry entity, not extra interpretation
inputs. Epochs, lineage and default-Version selection retain Core semantics.
The Registry applies Core `matchversions` to `entityid`. The Publisher
checks exact identity across retained Versions before publication.
The publication rule against reassigning a Resource URL also covers
deletion and updates to all retained Versions.

## 4. Identifiers from other systems

An entity often has identifiers from several systems: a serial number, a
site asset tag, a provisioning service's device ID. Finding the Descriptor
for one of them is a Registry query, so `identifiers` is Registry metadata
beside `entityid`. One attribute per identifier system would not work:
attribute names allow only lowercase letters, digits and underscores, up to
63 characters, so they cannot carry the URI that names the system, and the
set of systems is open. An array of `scheme` and `value` pairs keeps each
value with its system, allows several values from one system, and lets one
filter expression search all of them. Classes and dictionary entries apply
to many entities, so they stay with the entity's model and `entitytype`.

## 5. Publication and replay

A Publisher makes REQUIRED representations available before releasing a
Descriptor for use. Once published, processing-significant metadata at
that Version remains stable. Changes create new Versions; they do not
repurpose an existing URL for another entity or interpretation.

Replay needs retained Descriptors and retained linked content. A Registry
Version URL alone cannot preserve content at another origin or establish
its authenticity. A missing historical input is reported rather than
replaced by current configuration.

Metadata writes follow Core replacement and PATCH rules. A PATCH that
supplies a new `thingdescription` replaces the property rather than merging
its members. A root `null` follows Core deletion or reset semantics.

## 6. Linked representations

One GET returns the properties the Consumer needs to identify its inputs.
The Consumer retrieves only the linked representations its profile requires
and applies its access policy to each. Reading the Descriptor does not
grant access to its links or establish that their contents are unchanged.

## 7. Ownership and limits

The CloudEvents Descriptor Reference extension defines `describedby`, the
portable document, and its `endpoint` and `message` properties. The profiles
define their own properties, interpretation rules and JSON Schemas.
This draft defines Registry storage, Core writes and publication stability.

The [OpenUSD working draft](../../openusd/spec.md) provisions artifact
representations; the [CloudEvents OpenUSD profile] defines its portable
property.
Schema and Endpoint standards are unchanged by this working draft.

The generated formats describe the Registry model, not the property
profiles. Avro uses its existing GenericRecord encoding and integer-width
constraints for extensions.

Execution provenance, runtime admission, orchestration, cryptographic
attestation and transitive packaging are separate capabilities. A published
description is not evidence that a message was delivered or processed.

[CE]: https://github.com/cloudevents/spec/pull/1406
[CloudEvents OpenUSD profile]: https://github.com/cloudevents/spec/pull/1421
