# Wiki migration for review

This is a map of the **repository-tracked** wiki drafts. It does not publish over the live GitHub wiki. The old page filenames remain as short pointers so existing tracked links still open; the duplicated content is removed, not archived inside the rewritten docs.

| Old pages | New home |
|---|---|
| Home, Getting-Started, FAQ, Glossary, sidebar, footer | Rewritten in place. |
| [3D](../wiki/3D.md) | [Concepts](../wiki/Concepts.md): drawing model. |
| [Animation](../wiki/Animation.md) | [Concepts](../wiki/Concepts.md): timed drawing instructions. |
| [Audio](../wiki/Audio.md) | [Concepts](../wiki/Concepts.md): synthesized audio. |
| [Dictionaries](../wiki/Dictionaries.md) | [Concepts](../wiki/Concepts.md): versioned shared resources. |
| [Equipment-Dictionary](../wiki/Equipment-Dictionary.md) | [Concepts](../wiki/Concepts.md): shared dictionaries. |
| [FM-Bulletin](../wiki/FM-Bulletin.md) | [QUILL](../wiki/QUILL.md): distinction between FM bulletin and QUILL. |
| [File-Format](../wiki/File-Format.md) | [Format-Reference](../wiki/Format-Reference.md): wire-format sources. |
| [Lexicon](../wiki/Lexicon.md) | [Concepts](../wiki/Concepts.md): shared dictionaries. |
| [Libraries](../wiki/Libraries.md) | [Concepts](../wiki/Concepts.md): versioned shared resources. |
| [Maps](../wiki/Maps.md) | [Concepts](../wiki/Concepts.md): receiver-rendered maps. |
| [Mismatch-Policy](../wiki/Mismatch-Policy.md) | [Concepts](../wiki/Concepts.md): missing-resource and incomplete-decode behavior. |
| [Opcodes](../wiki/Opcodes.md) | [Format-Reference](../wiki/Format-Reference.md): drawing-op definitions. |
| [QUILL-HF](../wiki/QUILL-HF.md) | [QUILL](../wiki/QUILL.md): HF research and its limits. |
| [QUILL-V](../wiki/QUILL-V.md) | [QUILL](../wiki/QUILL.md): VHF research and its limits. |
| [Records](../wiki/Records.md) | [Format-Reference](../wiki/Format-Reference.md): typed records. |
| [References-and-Threads](../wiki/References-and-Threads.md) | [Concepts](../wiki/Concepts.md): replies and object identity. |
| [Registry](../wiki/Registry.md) | [Format-Reference](../wiki/Format-Reference.md): official allocation registry. |
| [Samples-Gallery](../wiki/Samples-Gallery.md) | [Samples Gallery](../wiki/Samples-Gallery.md): downloadable native examples. |
| [Schematics](../wiki/Schematics.md) | [Concepts](../wiki/Concepts.md): receiver-rendered schematics. |
| [Security](../wiki/Security.md) | [Contributing](../wiki/Contributing.md): responsible reporting. |
| [Starter-Pack](../wiki/Starter-Pack.md) | [Editor](../wiki/Editor.md): template workflow. |
| [Transport](../wiki/Transport.md) | [Concepts](../wiki/Concepts.md): streams and transports. |

The new [Format Reference](../wiki/Format-Reference.md) distinguishes the main-branch baseline, accepted ADRs, and the draft V1 review. The old README hero, its hex dump, and the duplicated rendered gallery and thumbnail tables are no longer displayed here. No sample asset was modified. Before publishing the live GitHub wiki, review and approve this draft. Preserve the existing page slugs and turn repository-relative links that leave docs/wiki into explicit repository URLs. Use wiki-page links for internal navigation, then verify the sidebar, footer, old page destinations, and raw media downloads from the live wiki preview. The pinned branding links can be made relative in repository pages only after the Night Field pack is on main.

### Maintainer follow-up

The existing gallery/thumbnail generators can still write the old verbose README sections. The draft intentionally leaves those scripts and their regression checks unchanged. Do not refresh the root README from those generators until a separate approved maintenance change decouples the generated galleries from the root docs. Until then, the README retains a non-displayed inventory for those checks.

The live wiki also has a historical [Scribe](../wiki/Scribe.md) slug. Keep its pointer to the project guide when publishing.

## README reconciliation when the media pack lands

A local three-way preview of the #61 documentation draft and #75 media draft found one overlap: the root README. Keep #61's explanation, examples, and quick start, and keep all of #75's media folders. Once #75 is on main, update the draft forward from main, keep one showcase, and make the README links to in-repo media relative. Do not remove or regenerate the existing hidden size-test inventory during reconciliation. Check the rendered README and open the full-resolution artwork and the native sample links before requesting review. Do not publish the live wiki as part of that operation.
