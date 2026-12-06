# Starter frames findings

[Return to the Starter frames sheets](../README.md#starter-frames). The inventory has per-entry anchors, paint, bounds and byte-cost conventions. [Full CSV](../inventory.csv)

## starter-frames-01

[View this sheet](../sheets/starter-frames-01.png)

| ID and name | Verdict | Finding |
|---|---|---|
| <code>pack/frame/corners</code> corners | **fix** | The shallow corner brackets nearly disappear at the small page width. |
| <code>pack/frame/double</code> double | **fix** | The double frame has only 0 small pixels at 3:1 on the weaker paper and needs the wider layout. |
| <code>pack/frame/lights</code> lights | **fix** | The last repeated bulbs leave unequal margins at the corners. |
| <code>pack/frame/none</code> none | **good** | The explicit empty style draws no ink and adds zero drawing bytes. |
| <code>pack/frame/rope</code> rope | **fix** | The border reads as beads with no twist to identify a rope. |

## starter-frames-02

[View this sheet](../sheets/starter-frames-02.png)

| ID and name | Verdict | Finding |
|---|---|---|
| <code>pack/frame/rounded</code> rounded | **fix** | The rounded frame has only 0 small pixels at 3:1 on the weaker paper and needs the wider layout. |
| <code>pack/frame/single</code> single | **fix** | The single frame has only 0 small pixels at 3:1 on the weaker paper and needs the wider layout. |
| <code>pack/frame/stitched</code> stitched | **fix** | The dashed inner line merges with the outer border in the small cell. |
| <code>pack/frame/thick</code> thick | **fix** | The thick frame has only 0 small pixels at 3:1 on the weaker paper and needs the wider layout. |
| <code>pack/frame/thin</code> thin | **fix** | The thin frame has only 0 small pixels at 3:1 on the weaker paper and needs the wider layout. |
