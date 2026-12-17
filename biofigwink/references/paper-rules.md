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

## Evidence and controls

Each rule lists the allowed family and views in `scope`, named prerequisites in `requires`, a transferable property and a limit in `avoid`. Each citation resolves to a DOI, PMC figure, panel, figure SHA-256 and caption SHA-256. The hashes identify the reviewed local snapshot. Compare the figure and panel if the publisher changes an asset.

- `panel` means the cited display has the same visual form. The statistical analysis remains the reader's responsibility.
- `analogy` permits a listed visual property across related forms. For example, the compact marks in [this ordination panel](https://pmc.ncbi.nlm.nih.gov/articles/PMC9519440/#Fig1) inform PCA scores. The target reader still computes its own components and variance. Set `allow_analogy=False` to use only same-form precedents.
- `engineering` retains fitted reader defaults where the rule is absent, disabled or fully vetoed.
- `blocked` means that an explicitly supplied data fact contradicts a requirement. Resolve the contradiction before rendering. A disabled analogy cannot bypass a scientific check.

Use `style_locks` to omit specified changes such as `["aspect", "point_area_pt2"]`. The rendering adapter applies project values. Use `palette_locked` and `cmap_locked` for fixed color keys. Inspect `changes` for the subset still applied. Requests for monochrome suppress both paper color recommendations. The renderer must supply the final grayscale mapping.

```python
assert select("pca", "scores")["basis"] == "analogy"
assert select("pca", "scores", {"allow_analogy": False})["basis"] == "engineering"
assert select("change", "percent", {"nonzero_baseline": False})["basis"] == "blocked"
assert select("change", "baseline", {"nonzero_baseline": False})["basis"] == "analogy"
```

## Review scope

The archive has 1,100 figure records from 1,000 DOIs. The earlier automated pass checked image hashes, article identities, figure anchors, captions and methods headings against previous readings. It identified 64 linked figures, 685 comparisons, 280 other formats and 71 records with evidence gaps. The initial check included overview sheets for 64 linked figures and full-resolution review of six.

The expansion rechecked all 685 comparison image hashes against the archive and used earlier panel observations to shortlist candidates. A thumbnail review covered 88 additional originals. One example of variable-height stacks was excluded from a normalized rate display. The other 87 contributed properties, leaving 598 comparisons. The 280 other formats and 71 unresolved records remain outside the table.

The resulting 123 rules link 155 panel locators in 151 figure records from 146 DOIs. Of these rules, 22 use one DOI and 101 use several. Different DOIs may share data. Across the 153 catalog views, 50 have a same-form precedent and 95 use a limited analogy. The remaining eight use engineering defaults. Full and cropped fields and separate and merged channels preserve source geometry. Binary contact grids, neighborhood projections, cycle loops and directional branches lack an approved visual match. These counts describe selection coverage. Verify actual exported marks separately.

Run `python -m unittest discover -s biofigwink/tests -p test_paper_rules.py` from the repository root. Tests exercise every view at two widths and densities, all declared vetoes, citation integrity, lock behavior and evidence levels.
