# Descriptor Registry - Design

<!-- words: describedby entityid entitytype GenericRecord -->
<!-- words: OpenUSD opc ua opcua thingdescription -->
<!-- words: hasdocument matchversions -->

Expose the portable Descriptor fields as native xRegistry Version metadata.
CloudEvents defines the portable representation, and extensions define
properties. xRegistry stores and versions those fields alongside Core metadata.
An ordinary GET returns both sets of fields in one metadata object.

This rationale explains the [working draft](../spec.md). It does not add
requirements to the [portable CloudEvents contract][CE].

## 1. Why separate description from the event?

Several messages can use the same participant description, payload schema
and processing configuration. Listing every representation in every event
repeats that configuration and couples the envelope to its inventory.
An independently versioned description lets Consumers retrieve the inputs
selected by the event stream rules.

A catalog has the same need without messages: describe one entity through
several representations. Actor identity remains independent of conversation
roles. Processing descriptions do not become execution traces merely
because several actors use them.

## 2. Extension-owned properties

An extension defines its property at the root and chooses the shape that
fits its inputs. The telemetry example needs one writer identity, so
`opcua` is a single object. A Descriptor can describe several Things, so
`thingdescription` is keyed by name. Extensions define selection rules
where needed.

## 3. Native Version metadata

The Registry uses the same Core IDs in the Version response and in write
processing.

The Resource has `hasdocument: false`. Its `*` attribute admits
extension-owned properties of type `any`. Core governs their names and
writes in a Registry, while the extension governs their values. A static
server can publish the same portable properties without Core metadata.

Core properties describe the Registry entity, not extra interpretation
inputs. Epochs, lineage and default-Version selection follow Core.
The Registry applies Core `matchversions` to `entityid`. The Publisher
checks exact identity across retained Versions before publication.
The publication rule against reassigning a Resource URL also covers
deletion and updates to all retained Versions.

## 4. Publication and replay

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

## 5. Linked representations

One GET returns the properties the Consumer needs to identify its inputs.
The Consumer retrieves only the linked representations the event stream
rules require and applies its access policy to each. Reading the Descriptor
does not grant access to its links or establish that their contents are
unchanged.

## 6. Ownership and limits

The CloudEvents Descriptor Reference extension defines `describedby`, the
portable document, and its `endpoint` and `message` properties. Other
extensions define their own properties, interpretation rules and JSON
Schemas.
This draft defines Registry storage, Core writes and publication stability.

The [OpenUSD working draft](../../openusd/spec.md) provisions artifact
representations; the [CloudEvents OpenUSD extension] defines its portable
property.

The generated formats describe the Registry model. Avro uses its existing
GenericRecord encoding and integer-width constraints for extensions.

Execution provenance, runtime admission, orchestration, cryptographic
attestation and transitive packaging are separate capabilities. A published
description is not evidence that a message was delivered or processed.

[CE]: https://github.com/cloudevents/spec/pull/1406
[CloudEvents OpenUSD extension]: https://github.com/cloudevents/spec/pull/1421
