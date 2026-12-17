# Panel evidence in BioFigWink 4

Use `scripts/paper_rules.py` after selecting an eligible view and before creating axes. The matching unit is one panel property for one named view. The [rule table](paper-rules.json) stores the DOI, PMC figure anchor, panel letter, permitted transfer, contraindication and changes for each rule. The underlying articles and third-party artwork stay external.

## Selection

1. Validate measurements, pairing, denominators and units in the data reader. Feed validated facts into the selector. Explicit contradictions return `basis="blocked"` with the conflicting fields. Resolve these before drawing. Missing facts still require reader validation.
2. Look up the exact family and view. Text only reorders eligible sources. A shared marker, method or software name cannot introduce a different analogy.
3. Apply the matching visual property within the project’s color and scale constraints. Fit marks, strokes, legend columns and label angles to width and density. Project entity assignments take precedence over a suggested palette. Treat identity colors consistently across class and composition views.
4. Record the returned basis and compare changed attributes with the exported marks. `changes` records the difference from the engineering default at this width and density. An adapter that ignores an attribute must omit that attribution from its rendered report. A change to a point area never permits changing a measured value.
5. If the rule list has no suitable entry, use the reader’s conventions with `basis="engineering"`. Never add a citation merely because a keyword matched.

## Calling the selector

```python
from paper_rules import select

decision = select("markers", "dots", {
    "groups": 6, "width_mm": 88, "density": "high",
    "terms": ["expression"], "measured_zeros": True,
})
assert decision["basis"] == "panel"
assert decision["references"][0]["panel"] == "b"
assert decision["palette"] == []
assert decision["style"]["cmap"] == "Blues"
```

`groups` accepts a positive integer or ordered names. Supply `labels` for estimated text width. `density` accepts low, medium, high or a number from zero to one. Set `palette_locked` or `cmap_locked` when the project supplies a fixed color key. `palette` is empty for continuous quantities, image channels, very large categories and locked colors. A renderer may need a neutral default ink when no categorical key applies. Point area is in square points, strokes in points and tick angle in degrees. Aspect is figure height divided by width. A calibrated image always preserves its actual pixel geometry.

A paper can justify using a thin line, a neutral background group, a shared key or an asymmetric emphasis. The exact hexadecimal values, physical sizes and fitting factors are engineering choices. No fitted curve, P value, threshold, test, uncertainty definition, acquisition method or software identity comes from the source figure.

## Scope in the v4 review

The source archive covers 1,100 figure records from 1,000 DOIs. Earlier panel observations and 100 previous second reviews were cross-checked against original figure hashes, article identities, figure anchors, captions and methods headings. The new full-set pass was automated. An additional review covered the layouts of all 64 selected figures in thumbnail sheets and six originals at full resolution.

Of those records, 64 supplied visual properties for the current catalog, 685 remain comparisons, 280 concern other formats such as experimental schematics and 71 were held back. The last group includes the prior 42 unresolved cases. In total, 68 panels from 63 DOIs contribute to 40 rules for 48 views across 29 families. The remaining 105 views use engineering conventions. Eleven rules have one DOI and 29 have multiple DOIs. Different DOIs can describe overlapping cohorts.

Run `python -m unittest discover -s biofigwink/tests -p test_paper_rules.py` from the repository root. The tests cover all catalog views at two widths, data conflicts, source locators, category consistency and continuous scales. The local review ledger records each disposition and reason. Raw figure exports require separate visual checks.
