# Exchanges

The examples below describe what operators exchange, not instructions to key a transmitter. Use [offline examples](Samples-Gallery) to practice. Total byte and airtime comparisons depend on how many objects are sent, not on the size of a single card.

## Offline exchange examples

<!-- wiki-legacy-generated:start -->
<a name="samples"></a>
<!-- wiki-legacy-generated:end -->

- **[Simplex QSO](Samples-Gallery#simplex):** A CQ identifies the calling station. A reply starts the conversation; a signal report adds the observation; a QSL confirms the contact; a closing message ends it. The sequence can be useful without implying every step has shipped as a protocol feature.
- **[Directed net](Samples-Gallery#net):** The chair opens the net, takes hand-raises, assigns turns, and tracks check-ins. The traffic-control role belongs to QUILL; the SCRIBE message is the content sent in a turn. A grant is not a user-level receipt.
- **[Form fill and reply](Samples-Gallery#form-reply):** Preserve the request and reply as separate objects. Check every outgoing value in preview, including any location. Keep private log notes out of exports intended for transmission.
- **[Map and position report](Samples-Gallery#position-report):** Send the relevant points or path and identify what they mean. A receiver can draw them over a locally available map. A position packet alone is only comparable when the task is reporting a single position.

## References and delivery

<!-- wiki-legacy-generated:start -->
<a name="28-references-threads-and-store-and-forward"></a>
<a name="282-message-id"></a>
<a name="284-relations"></a>
<a name="286-corrections-supersede"></a>
<a name="287-missing-parents-orphans"></a>
<a name="288-relation-between-parts-and-scribe-ids"></a>
<a name="289-store-and-forward"></a>
<a name="3-a-correction-supersedes-a-typod-net-report"></a>
<a name="4-orphans-the-parent-never-arrived"></a>
<a name="5-store-and-forward-over-a-lossy-multi-hop-mesh"></a>
<a name="8-store-and-forward-additions-relay-fetch-have"></a>
<a name="references-threads-and-store-and-forward"></a>
<!-- wiki-legacy-generated:end -->

A link acknowledgment is not a human response. A reference ties an object to another object; it does not confer authority to replace it. Future forwarding would relay the original object (keeping its identity where it is unchanged). A summary is a different object and should be identified as such, with a reference to the original where available. Neither describes a deployed relay service.
