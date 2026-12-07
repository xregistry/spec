# Federation Example Source

<!-- words: dockerfile exampleformat jsonschema opc oras powershell py pytest -->
<!-- words: opcua reparse resolvedmodelsource symlink ua walkthrough workingdrafts wot -->
<!-- words: emptygroups -->

The federation and binding examples share the Registry content in
[`examples.json`](examples.json). The
[generator](../tools/generate_examples.py) produces File, Git and OCI
representations from that source. The
[HTTP](../../bindings/tools/test_http_examples.py) and
[OPC UA](../../bindings/tools/test_opcua_examples.py) binding tests supply
synthetic protocol exchanges and expected outcomes. The generator does not
start servers for those bindings.

The [deployment profile examples](../design/design.md#deployment-operations-by-transport) show one
chunk append over HTTPS, OPC UA, and MQTT. The
[offline deployment cases](../tools/test_deployment_examples.py) also cover
conditional creation and replacement, lost responses, and a pinned
Publication source. They use a reduced in-memory receiver, not a live
deployment service.

See the [Federation specification](../spec.md) for the read contract.

## Generating and Reading Examples

Select a named example to generate a File mapping, a local Git repository,
or a native OCI artifact. Each example supports all three formats. A name
selects example content, not a Registry ID or revision pin.

| Example | Content |
| --- | --- |
| `walkthrough` | One `widget` Resource and its exact 18-byte document, using the project paths in the [mapping walkthrough](../../bindings/mapping.md#worked-example-map-one-existing-file). |
| `portable` | Typed collections, explicit defaults, local aliases, a metadata-only catalog, binary content, and an empty document. |
| `offline` | Complete `dirs` / `files` Registry with imported types, aliases, and locally captured documents. |
| `linked` | A separate Registry context whose non-default `v2` document remains an external URL. |
| `first` | The Registry used in the HTTP and OPC UA examples, with default `v1`, explicit Versions, and metadata-only catalog entries. |
| `second` | An independent Registry with a colliding asset XID and different bytes. |

When assembling the mapping walkthrough by hand, leave the existing
document unchanged and add the inline `registry.json`. To assemble the mixed
layout, replace the inline `versions` reference with the external reference
and save the corresponding index in `registry-metadata/versions.json`.
Save each file as UTF-8 with LF line endings and one final newline.
Preserve the whitespace in the JSON listings to reproduce the documented
bytes. If you edit the document, recalculate its size and digest in the
Version descriptor.

Run commands from the repository root with Python 3.10 or later and
`jsonschema` from [tools/requirements.txt](../../../tools/requirements.txt).
Git is needed for Git output. ORAS 1.3.0 is needed only for explicit OCI
copying or publication. Validate all named examples without writing output:

```console
python -B -m workingdrafts.federation.tools.generate_examples validate
```

Use a new or empty output directory outside the checkout. The generator
rejects nonempty destinations, filesystem roots, and symlink or reparse
escapes rather than overwriting an existing project.

```powershell
python -B -m workingdrafts.federation.tools.generate_examples file --example walkthrough --output D:\temp\xregistry-file
python -B -m workingdrafts.federation.tools.generate_examples git --example walkthrough --output D:\temp\xregistry-git
python -B -m workingdrafts.federation.tools.generate_examples oci --example offline --output D:\temp\xregistry-oci --reference offline --page-size 2
```

On Linux, substitute absolute output paths outside the checkout, for example
`$HOME/xregistry-examples/file`, `$HOME/xregistry-examples/git`, and
`$HOME/xregistry-examples/oci`.

Each command reports its generated root and a `pin` field as JSON. For File,
the pin is the captured root record's SHA-256, not a guarantee of filesystem
immutability. Git reports a commit ID and OCI reports the root digest. Git
output is a bare repository containing the mapping under `xregistry`, with
a deterministic commit at `refs/heads/main` and an annotated tag at
`refs/tags/snapshot`. It has no remote and is not pushed.
OCI defaults to `--reference snapshot` and `--page-size 256`. The smaller
page size above controls the index layout
of the sharded fixture, not a read limit. Compare the pin with the
[expected OCI digest](#oci-example-inventory-and-pins).

File and Git store records and indexes separately by default. Use `--inline`
to embed them in `registry.json`. The `walkthrough` example always uses its
inline project layout. OCI does not accept `--inline`.

Read the generated outputs with the binding helpers:

```powershell
python -B -m workingdrafts.bindings.tools.mapping_examples entity D:\temp\xregistry-file /documents/main/assets/widget/versions/v1
python -B -m workingdrafts.bindings.tools.mapping_examples document --git-dir D:\temp\xregistry-git --revision refs/tags/snapshot --path xregistry --target /documents/main/assets/widget/versions/v1
python -B -m workingdrafts.bindings.tools.oci_examples lookup D:\temp\xregistry-oci /dirs/main/files/sample/versions/v2 --reference offline --operation document
```

Use the corresponding output paths on Linux. The readers distinguish
metadata from document operations. A Git commit or OCI digest does not
replace a Core Version ID. See the
[File](../../bindings/file.md#motivation-and-example),
[Git](../../bindings/git.md#revision-and-object-selection), and
[OCI](../../bindings/oci.md#6-native-read-operations) binding descriptions
for the rules behind those reads.

OCI publication is opt-in. Add
`--push registry.example.org/team/catalog:example` to copy the generated
descriptor graph to that destination. Authenticate separately with
`oras login` or a compatible credential store. To copy or retry an
existing layout, use [`oras cp`](https://oras.land/docs/commands/oras_cp/)
with `--from-oci-layout`. To retrieve the published graph, select it by
its root digest and use `--to-oci-layout`. No Dockerfile or
container-image tar wrapper is involved.

### OCI Example Inventory and Pins

With `--page-size 2`, the two Registry contexts have colliding XIDs but
independent complete containment graphs. Each root contains 44 indexes,
25 manifests and 25 entity configurations. The offline root has four document
blobs; the linked root has three and one external document URL. Both layouts
include the two-byte OCI empty-layer placeholder.

| Example reference | Class | Closure |
| --- | --- | --- |
| `offline` | `offline-complete` | 99 objects |
| `linked` | `linked` | 98 objects |

The expected root digests are:

- `offline`: `sha256:c937f902c54ca9c63e510bab3b4ec07ec3775ad338ac030ac93d916a736efba6`.
- `linked`: `sha256:dff871378d2678ee851fb7d97bae5a6b69b05c3d668f224a2f97127e8e8dee88`.

Different page sizes change the graph and its digest without changing the
Registry content.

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

The linked layout supplies `https://documents.example.org/sample-v2.json`
as the external locator for `v2` and embeds the bytes of the default
Version `v1`.

### Example Source Format

The input has `exampleformat: 1` and an `examples` map. Each example contains
neutral `records` with `kind` and `entity`, a `snapshot` class (`linked` or
`offline-complete`), `resolvedmodelsource` if supplied, and `documents`
keyed by full Version XID. Each document declares exactly one of `text`,
`base64`, `url`, or `none: true` for a metadata-only Version. Only captured
`text` or `base64` documents can include `origin` or `base`, both absolute
URIs when supplied. The generator writes `text` as UTF-8 without adding a
newline, preserves binary and empty bytes supplied as `base64`, and retains
`url` without retrieving it. Use `--input PATH` to supply another source
document. This is example input, not an interchange format. See the
[input checks](../tools/federation_examples.py).

### Offline Checks

Run the binding, Federation, and WoT example tests from the repository root:

```console
python -B -m pytest workingdrafts/bindings/tools workingdrafts/federation/tools workingdrafts/models/wot/tests -q
```

The [generator tests](../tools/test_generate_examples.py) check representative
outputs, not every example and binding pair. The
[selection tests](../tools/test_spec_examples.py) check local shadows and
ordered source misses. The tests distinguish selected Version identity,
document bytes, graph validation, and selective fetch traces. They do not
exercise deployed services. For an example in which a channel advances
while a reader stays pinned, see the
[Publication walkthrough](../../publication/samples/README.md#promotion-rollback-and-an-already-open-reader).
