# BioFigWink changes

## 5.0.0

- Start with the biological comparison, unit and data before selecting a rendering method. The assistant preserves the request and supplies a structured analysis. Existing jobs retain their original entry points.
- Draw with R and ggplot2 for 24 supported operations. Reopen the saved R object and check its layers against the source table.
- Compare layouts at publication width while preserving the analysis. Custom Python layouts support independent checks of plotted coordinates, summary statistics and other mapped quantities.
- Find relevant panel designs from 41 Cell, Nature and Science papers. Each record explains what the authors measured, how the panel communicates it and where the design may mislead.
- Record scientific, visual and export decisions separately. Detect changes to the files after review.
- Publish four worked examples with PNG, SVG, PDF, captions and reproduction instructions. Update both language editions, both portable instruction lengths and the release packaging checks.

## 4.0.0

- Fit categorical labels to the available space at print size. Measure rotated text at 0°, 30°, 45° and 60°, retain the first readable layout, and check the exported SVG against the selected angle and label order.

- Choose bar outlines at print size from background contrast, grouping, uncertainty and segment density. Match legend keys and inspect exported SVG strokes. Explicit controls remain available.

- Added a bilingual question planner with source inspection, column checks, bounded view selection, paper-derived styling and export inspection. Existing explicit version 1 to 3 jobs retain their original routes.
- Added MATLAB batch round trips on Linux, Seurat marker and embedding checks, PyMOL session checks, FlowKit replay and Scanpy extraction. Prism 10.6 reopened six projects across three narrowly scoped designs. ImageJ 1.54g reproduced two single-plane crops exactly. Origin and Fiji handoffs require local application verification.
- Added dependency-aware revisions, immutable snapshots, cross-software paper composition, journal-specific review prompts and eight evidence-linked graphical abstract cases.
- The initial development set selected an allowed family and view on 42 of 100 requests. The revised version reproduced all 100 targets and stopped all 50 invalid inputs on that same set. A later frozen set of 100 new questions on reused studies yielded 96 allowed choices with host interpretation and 48 from the original sentences alone. Two additional layout alerts left 94 automatic passes. See the verification guide for earlier failures and limits. No claim of user preference or overall journal compliance.

## 3.0.0

- Added task-driven single-cell and experimental panels, validated panel composition and frozen manuscript revisions.
- Added 50 reader tasks, 153 executable views, matched blot quantification, and aligned structure and function panels.
- Added Origin handoff, Prism page contracts and a paper-opening graphical abstract workflow. Native software remains optional.
- Preserved version 1 and 2 input readers.

## BioFigWink 2.0.0

- Map experimental units and reader goals to 13 views across nine designs. Check pairing, missing visits, fluorescence channels, gate counts and aligned feature data. Keep the v1 job format and expand role-based selection.
- Compose panels in millimetres. Export SVG, PDF, PNG, metadata, captions and a monochrome class key when needed. Preserve evidence across authorized style revisions.
- Support balanced independent columns in Windows Prism and flag suspect template remnants for review. Native rendering stays optional.
- Include job examples and updated Chinese and English portable instructions.

## BioFigWink 1.2.0

- Compare identity and feature panels by observation ID, coordinates and plotted expression. The Matplotlib helper checks shared bounds, aspect, linear color limits and palette, and reports saturation counts.
- Reproduce [six kidney marker maps](examples/kidney/README.md) from the published H5AD. Keep the original embedding and cell classes.
- Guide both portable editions through panel selection, scale disclosure and final-size review.

## BioFigWink 1.1.0

[Release packages](https://github.com/Helkooo-del/BioFigWink/releases/tag/v1.1.0)　[Compare with 1.0.0](https://github.com/Helkooo-del/BioFigWink/compare/v1.0.0...v1.1.0)

- Individual fluorescence channels now share the merge colors by default. The gallery labels Control and TNF-α, keeps the fixed concentration in the caption and preserves all four original fields and crops. For explicit dose comparisons, retain dose labels.
- Link 23 reader questions to design choices, source panels and failure conditions. Inspect the [guide](biofigwink/references/art-direction.md) and [retrieval examples](biofigwink/references/atlas.md).
- Index 1,100 focused readings across 1,000 papers. Flag uncertain source details and keep local reference images outside the repository.
- Preserve ordered measurements, distinguish group summaries from paired changes and show a compact identity key for embeddings by default.
- Add a [reproducible kinetics example](examples/kinetics/README.md) at two manuscript widths and use plain channel labels in the [microscopy gallery](examples/atlas/README.md).
- Refresh the English and Chinese [portable instructions](portable/README.md). The archived 1.0.0 packages remain unchanged.

# BioFigWink 1.0.0

## Start with a real figure

Download the [skill or portable instructions](https://github.com/Helkooo-del/BioFigWink/releases/tag/v1.0.0). The skill ZIP contains one folder to install under your skills directory. The portable ZIP contains English and Chinese prompts, a model routing guide and four offline exercises. For the following commands use the complete source checkout, Python 3.12 and Arial.

```bash
python -m pip install -r biofigwink/requirements.txt
python biofigwink/scripts/doctor.py
python biofigwink/scripts/render.py examples/geo/paired.json geo-output
python biofigwink/scripts/project.py examples/geo/paper.json draft
python biofigwink/scripts/project.py examples/geo/single.json revision --previous draft --allow Fig1.width_mm
python biofigwink/scripts/journal.py revision
```

Open `revision/Fig1/figure.pdf` at final size and check the control points against the [GEO data](examples/geo/README.md). Compare both captions and inspect `lock.json` before handing the project to another researcher. Use a new output folder on repeat runs.

## Changes

- Four renderers can infer the display from assigned roles. Ten specialized renderers use explicit input contracts. See the [14 configurations](examples/jobs/README.md).
- Layout checks report clipped labels, protect physical dimensions, check input raster resolution and record repair attempts. Literature references guide scale and color choices. The included panel index is a starting collection. Extend it with the closest relevant papers.
- Project revisions track evidence and group colors, reject unapproved changes and copy unchanged exports byte for byte. The journal report distinguishes automated measurements from manual review. Nature has partial size checks, Science has a manuscript checklist and Cell requires current author guidance.
- The optional Windows Prism bridge reopens a two-condition paired project. Prism 10.6 and Python were exercised on four matched airway cell lines. Other Prism designs require their own validated template and importer.
- [Real-case results](benchmarks/real/README.md) cover 29 cases from 12 areas at two widths, including three separate manuscript reflow exercises. [CI](https://github.com/Helkooo-del/BioFigWink/actions/workflows/checks.yml) runs offline software fixtures and examples on Windows, macOS and Linux. The public-data suite was run on Windows separately.
- [Portable mode](portable/README.md) includes contract checks. No Qwen or DeepSeek inference, external user study, independent blind evaluation or competitive ranking is reported. Runtime and tool access depend on the host.
- The code and original instructions use MIT. Data, images, fonts and optional applications retain their respective terms. [Dependencies and attribution](DEPENDENCIES.md).

## Rebuild

From a clean checkout of the tag, run `python tools/package.py dist`. It reads the committed Git objects and writes both archives and their SHA-256 checksums. Use `python tools/portable.py --check` to check prompt synchronization.
