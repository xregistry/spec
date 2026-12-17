# Schema Generation

[`$include` and `$includes`](../core/model.md#includes-in-the-xregistry-model-data)
are model source directives. Use
[`core/model.schema.json`](../core/model.schema.json) to validate unexpanded
`modelsource`. It recognizes these directives.

The generator expands both forms before producing `document-schema.json`
and `document-schema.struct.json`. Both schemas validate Registry instances
against the resolved model. They contain the included definitions, not the
directives. The v1 bundle does not include a JSON Structure schema for
`modelsource`; such a schema would be a separate artifact.
