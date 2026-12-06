# WoT Registry Service - Version 1.0-rc4

<!-- words: WoT readme -->
<!-- words: py pytest workingdrafts -->
<!-- words: workflows -->

This unreleased working draft describes an xRegistry for Web of Things
(WoT) Thing Descriptions and Thing Models. The [specification][Spec]
defines storage, identity, and resolution. A Registry uses the
[SemVer model][Model] for Semantic Versioning or the
[incremental model](model-incremental.json) for increasing integer Versions.
The [decision record][Decisions] gives the rationale. The informative
[versioning design][Versioning] describes Version assignment and reference
resolution. The [samples][Samples] show how the Registry records WoT document
identity.

The informative [publication design][Publication] explains dependency
binding and publication of related documents. The
[generic publication specification](../../publication/spec.md) defines the
publication contract; the [WoT closure section](spec.md#544-publication-closure)
defines the WoT-specific requirements and identifies open mapping decisions.
The contract covers:
- [manifest integrity][Manifest]
- [channel operations][Channel]
- [export and federation][Export]
- [domain closure][Closure]

The [closure schema](schemas/publication-closure.schema.json) and
[fixture checks](tests/test_wot_examples.py) check structural examples,
not deployed resolver conformance.

[Manifest]: ../../publication/spec.md#manifest-and-integrity
[Channel]: ../../publication/spec.md#publishing-and-opening-a-channel
[Export]: ../../publication/spec.md#export-federation-and-binding-equivalence
[Closure]: ../../publication/spec.md#domain-closure-and-compatibility
[Publication]: ../../publication/design/design.md#wot-channels-snapshots-and-dependency-bindings
[Spec]: spec.md
[Model]: model.json
[Decisions]: decisions.md
[Versioning]: ../../publication/design/design.md#wot-versioning-design-overview
[Samples]: samples/README.md
