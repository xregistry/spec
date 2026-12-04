# Descriptor Registry Service - Version 1.0-rc4

<!-- words: describedby descriptorid entityid entitytype -->
<!-- words: OpenUSD opc ua GenericRecord hasdocument standalone -->

See the [specification](spec.md), [model](model.json) and
[design rationale](design/design.md). This working draft maps the portable
Descriptor properties to native xRegistry Version metadata. An ordinary GET
returns extension-owned properties beside `descriptorid`, `versionid` and
other Core metadata in one JSON object. The Resource has `hasdocument: false`;
there is no separate Resource document or bundled response.

The [CloudEvents Descriptor Reference extension][CE] defines `describedby`,
portable response validation and the `endpoint` property. The [WoT profile],
[OPC UA profile] and [OpenUSD profile] define their own properties. This
draft defines storage, writes, identity, the `identifiers` lookup attribute
and publication stability. Core attribute rules apply to this Registry
mapping, not to the standalone CloudEvents format.

The [sample](samples/descriptor.json) contains Core write inputs for an
asset, an actor and a telemetry stream. The stream uses the same Thing
Description and writer properties as the
[Version response example](spec.md#6-examples).

Generated [JSON Schema](schemas/document-schema.json),
[JSON Structure](schemas/document-schema.struct.json),
[Avro](schemas/document-schema.avsc) and [OpenAPI](schemas/openapi.json)
describe the Registry model. The wildcard attribute permits extension
properties; the generated schemas do not enforce their profile semantics.
Avro uses the existing GenericRecord encoding for wildcard values, not the
portable JSON layout.

[CE]: https://github.com/cloudevents/spec/pull/1406
[WoT profile]: https://github.com/cloudevents/spec/pull/1420
[OPC UA profile]: https://github.com/cloudevents/spec/pull/1419
[OpenUSD profile]: https://github.com/cloudevents/spec/pull/1421
