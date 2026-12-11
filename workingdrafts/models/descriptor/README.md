# Descriptor Registry Service - Version 1.0-rc4

<!-- words: describedby descriptorid entityid entitytype -->
<!-- words: OpenUSD opc ua GenericRecord hasdocument standalone -->

See the [specification](spec.md), [model](model.json) and
[design rationale](design/design.md). This working draft maps the portable
Descriptor properties to native xRegistry Version metadata. An ordinary GET
returns extension-owned properties beside `descriptorid`, `versionid` and
other Core metadata in one JSON object. The Resource model sets
`hasdocument: false`.

The [CloudEvents Descriptor Reference extension][CE] defines `describedby`,
the portable document and its `endpoint` and `message` properties. The
[WoT extension], [OPC UA extension] and [OpenUSD extension] define their own
properties. This draft defines storage, writes, identity, catalog lookup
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
properties; the projections do not enforce the rules of those extensions.
[Descriptor constraints](schema-constraints.json) supplement the generated
JSON Schema for Resource and Version metadata. Enable URI format validation
to check full URI syntax. Whether `entityid` identifies the intended entity
or stays stable after publication requires context beyond one response.
Avro uses GenericRecord encoding for wildcard values and encodes
absent OPTIONAL model attributes as null. OpenAPI describes JSON metadata
operations for this Resource.

[CE]: https://github.com/cloudevents/spec/pull/1406
[WoT extension]: https://github.com/cloudevents/spec/pull/1420
[OPC UA extension]: https://github.com/cloudevents/spec/pull/1419
[OpenUSD extension]: https://github.com/cloudevents/spec/pull/1421
