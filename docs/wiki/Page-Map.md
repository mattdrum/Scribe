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
| [Samples-Gallery](Samples-Gallery.md) | [Samples Gallery](Samples-Gallery.md): downloadable native examples. |
| [Schematics](Schematics.md) | [Concepts](Concepts.md): receiver-rendered schematics. |
| [Security](Security.md) | [Contributing](Contributing.md): responsible reporting. |
| [Starter-Pack](Starter-Pack.md) | [Editor](Editor.md): template workflow. |
| [Transport](Transport.md) | [Concepts](Concepts.md): streams and transports. |

The new [Format Reference](Format-Reference.md) distinguishes the main-branch baseline, accepted ADRs, and the draft V1 review. The old README hero, its hex dump, and the duplicated rendered gallery and thumbnail tables are no longer displayed here. No sample asset was modified. Before publishing the live GitHub wiki, review and approve this draft. Preserve the existing page slugs and turn repository-relative links that leave docs/wiki into explicit repository URLs. Use wiki-page links for internal navigation, then verify the sidebar, footer, old page destinations, and raw media downloads from the live wiki preview. The pinned branding links can be made relative in repository pages only after the Night Field pack is on main.

### Maintainer follow-up

The existing gallery/thumbnail generators can still write the old verbose README sections. The draft intentionally leaves those scripts and their regression checks unchanged. Do not refresh the root README from those generators until a separate approved maintenance change decouples the generated galleries from the root docs. Until then, the README retains a non-displayed inventory for those checks.

The live wiki also has a historical [Scribe](Scribe.md) slug. Keep its pointer to the project guide when publishing.

## README reconciliation when the media pack lands

A local three-way preview of the #61 documentation draft and #75 media draft found one overlap: the root README. Keep #61's explanation, examples, and quick start, and keep all of #75's media folders. Once #75 is on main, update the draft forward from main, keep one showcase, and make the README links to in-repo media relative. Do not remove or regenerate the existing hidden size-test inventory during reconciliation. Check the rendered README and open the full-resolution artwork and the native sample links before requesting review. Do not publish the live wiki as part of that operation.
