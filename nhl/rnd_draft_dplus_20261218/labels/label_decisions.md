# Step 4 label decisions (12/18, after the freeze 42b31543; PREREG s10 step 4)

Rule: map an unmapped D+1/D+2 label by its name to an EXISTING group, or leave it unmapped; international events stay
unmapped (PREREG s10 step 4, review L3). Precedent: first study RESULTS.md s4 "Left unmapped". Result: **no label mapped**
(`label_map_dplus.json` = {}).

| label (rows, GP) | decision | reason |
|---|---|---|
| FCHL (3, 40) | unmapped | no existing group by name (only partial string match "CHL", a different league) |
| WCup (5, 15) | unmapped | World Cup of Hockey: international event (tagged by `labels`) |
| OGQ (2, 6) | unmapped | Olympic qualifying: international event (PREREG s10 step 4 names Olympic qualifiers; first study left it unmapped). Not tagged by `intl_event` (no "Oly" prefix / "-Q" suffix); same rule applied by hand |
| International-Jr (1, 3) | unmapped | international junior event (first study left it unmapped) |
| U15-Top (1, 2) | unmapped | no existing U15 group by name |
| DHL Cup (1, 1) | unmapped | cup event (first study left it unmapped) |

Mapped group with no frozen factor: Czech 3rd tier (1 row, 2 GP). Not a label question; the frozen factors are not changed,
so that row gets no factor (as in dev).
