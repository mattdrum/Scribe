# Wiki migration for review

This is a map of the **repository-tracked** wiki drafts. It does not publish over the live GitHub wiki. The old page filenames remain as short pointers so existing tracked links still open; the duplicated content is removed, not archived inside the rewritten docs.

| Old pages | New home |
|---|---|
| Home, Getting-Started, FAQ, Glossary, sidebar, footer | Rewritten in place. |
| [3D](3D.md) | [Concepts](Concepts.md): drawing model. |
| [Animation](Animation.md) | [Concepts](Concepts.md): timed drawing instructions. |
| [Audio](Audio.md) | [Concepts](Concepts.md): synthesized audio. |
| [Dictionaries](Dictionaries.md) | [Concepts](Concepts.md): versioned shared resources. |
| [Equipment-Dictionary](Equipment-Dictionary.md) | [Concepts](Concepts.md): shared dictionaries. |
| [FM-Bulletin](FM-Bulletin.md) | [QUILL](QUILL.md): distinction between FM bulletin and QUILL. |
| [File-Format](File-Format.md) | [Format-Reference](Format-Reference.md): wire-format sources. |
| [Lexicon](Lexicon.md) | [Concepts](Concepts.md): shared dictionaries. |
| [Libraries](Libraries.md) | [Concepts](Concepts.md): versioned shared resources. |
| [Maps](Maps.md) | [Concepts](Concepts.md): receiver-rendered maps. |
| [Mismatch-Policy](Mismatch-Policy.md) | [Concepts](Concepts.md): missing-resource and incomplete-decode behavior. |
| [Opcodes](Opcodes.md) | [Format-Reference](Format-Reference.md): drawing-op definitions. |
| [QUILL-HF](QUILL-HF.md) | [QUILL](QUILL.md): HF research and its limits. |
| [QUILL-V](QUILL-V.md) | [QUILL](QUILL.md): VHF research and its limits. |
| [Records](Records.md) | [Format-Reference](Format-Reference.md): typed records. |
| [References-and-Threads](References-and-Threads.md) | [Concepts](Concepts.md): replies and object identity. |
| [Registry](Registry.md) | [Format-Reference](Format-Reference.md): official allocation registry. |
| [Samples-Gallery](Samples-Gallery.md) | [Getting-Started](Getting-Started.md): synthetic viewer sample. |
| [Schematics](Schematics.md) | [Concepts](Concepts.md): receiver-rendered schematics. |
| [Security](Security.md) | [Contributing](Contributing.md): responsible reporting. |
| [Starter-Pack](Starter-Pack.md) | [Editor](Editor.md): template workflow. |
| [Transport](Transport.md) | [Concepts](Concepts.md): streams and transports. |

The new [Format Reference](Format-Reference.md) points first to the ADR index until the permanent V1 specification exists. The old README hero, its hex dump, and the duplicated rendered gallery and thumbnail tables are no longer displayed here. No sample asset was modified. Before any live wiki publication, check its link conventions separately; this draft uses repository-relative Markdown paths.

### Maintainer follow-up

The existing gallery/thumbnail generators can still write the old verbose README sections. The draft intentionally leaves those scripts and their regression checks unchanged. Do not refresh the root README from those generators until a separate approved maintenance change decouples the generated galleries from the root docs. Until then, the README retains a non-displayed inventory for those checks.
