# Starter header shapes findings

[Return to the Starter header shapes sheets](../README.md#starter-header-shapes). The inventory has per-entry anchors, paint, bounds and byte-cost conventions. [Full CSV](../inventory.csv)

## starter-header-shapes-01

[View this sheet](../sheets/starter-header-shapes-01.png)

| ID and name | Verdict | Finding |
|---|---|---|
| <code>pack/accent/bar</code> bar | **fix** | The bar accent has only 0 small pixels at 3:1 on the weaker paper and needs the wider layout. |
| <code>pack/accent/outline</code> outline | **fix** | The outline accent has only 0 small pixels at 3:1 on the weaker paper and needs the wider layout. |
| <code>pack/accent/ribbon</code> ribbon | **fix** | The ribbon accent has only 0 small pixels at 3:1 on the weaker paper and needs the wider layout. |
| <code>pack/accent/slash</code> slash | **fix** | The angled accent projects beyond the right edge of its layout rectangle. |
| <code>pack/accent/stripe</code> stripe | **good** | The stripe accent retains its layout alignment and visible edge on both papers. |

## starter-header-shapes-02

[View this sheet](../sheets/starter-header-shapes-02.png)

| ID and name | Verdict | Finding |
|---|---|---|
| <code>pack/accent/tab</code> tab | **good** | The tab accent retains its layout alignment and visible edge on both papers. |
| <code>pack/accent/underline</code> underline | **fix** | The underline accent has only 0 small pixels at 3:1 on the weaker paper and needs the wider layout. |
