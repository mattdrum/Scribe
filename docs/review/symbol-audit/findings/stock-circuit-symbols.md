# Stock circuit symbols findings

[Return to the Electronics and schematic sheets](../README.md#electronics-and-schematic). The inventory has per-entry anchors, paint, bounds and byte-cost conventions. [Full CSV](../inventory.csv)

## electronics-and-schematic-01

[View this sheet](../sheets/electronics-and-schematic-01.png)

| ID and name | Verdict | Finding |
|---|---|---|
| <code>USE 256</code> resistor | **fix** | The six zigzag peaks collapse toward a horizontal stroke at legend size. |
| <code>USE 257</code> capacitor | **good** | The parallel plates and through axis distinguish the capacitor without lettering. |
| <code>USE 258</code> capacitor&#95;pol | **fix** | The curved plate and polarity cross lose separation when reduced. |
| <code>USE 259</code> inductor | **fix** | The four shallow loops lose their count at legend size. |
| <code>USE 260</code> diode | **good** | The triangle and cathode bar give an unambiguous direction at normal size. |
| <code>USE 261</code> led | **fix** | The two emission arrows run together at legend size. |
| <code>USE 262</code> npn | **fix** | The emitter arrow is too small to distinguish NPN from PNP at legend size. |
| <code>USE 263</code> pnp | **fix** | The inward arrow is hard to distinguish from the NPN sibling at legend size. |
| <code>USE 264</code> ground | **fix** | The three ground bars read undersized alongside the two-terminal parts. |
| <code>USE 265</code> antenna | **good** | The fork and single feed stay aligned with the centreline. |
| <code>USE 266</code> battery | **good** | The unequal battery plates and aligned leads distinguish the source. |
| <code>USE 267</code> switch | **fix** | The narrow gap between blade and contact needs more clearance at legend size. |
| <code>USE 268</code> opamp | **fix** | The outline survives reduction while the input polarity marks lose separation. |
| <code>USE 269</code> crystal | **fix** | The outer plates crowd the resonator body in the small example. |
| <code>USE 270</code> transformer | **fix** | The winding detail and central core crowd each other at legend size. |
| <code>USE 271</code> fuse | **good** | The fuse has a continuous axis and enough separation from the enclosure. |
| <code>USE 272</code> speaker | **good** | The flared cone distinguishes the speaker from the box-shaped components. |
| <code>USE 273</code> coax | **fix** | The shield and inner conductor are difficult to separate at legend size. |
| <code>USE 274</code> lamp | **good** | The cross inside the envelope distinguishes the lamp without a label. |
| <code>USE 275</code> potentiometer | **fix** | The wiper arrow collides visually with the zigzag at legend size. |

## electronics-and-schematic-02

[View this sheet](../sheets/electronics-and-schematic-02.png)

| ID and name | Verdict | Finding |
|---|---|---|
| <code>USE 276</code> varcap | **fix** | The diagonal adjustment arrow competes with the small plate gap. |
| <code>USE 277</code> junction | **fix** | The three-unit dot has little visual area and explicitly fills with palette black. |
| <code>USE 278</code> mic&#95;s | **fix** | The round head on a stick reads as a probe before it reads as a microphone. |
| <code>USE 279</code> rx&#95;tx | **fix** | The TRX caption loses its letter spacing and this drawing exposes no wire terminal. |
