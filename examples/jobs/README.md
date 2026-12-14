# Render configurations

Each JSON file below is a working input from the [public-data suite](../../benchmarks/real/README.md). Prepare the source files first and place a configuration next to the matching inputs. These files contain metadata, column mappings and display settings only. For a first run without downloads use [the complete GEO example](../geo/paired.json).

| Configuration | What to check before rendering |
|---|---|
| [Matched data](paired.json) | Subject ID and order of the two conditions |
| [Trace](trace.json) | Elapsed time, sampling interval and gap policy |
| [Fluorescence](field.json) | Channel identity, display limits and crop |
| [Embedding](embedding.json) | Cell IDs, coordinates and annotation origin |
| [Markers](markers.json) | Zero definition, expression units and donor count |
| [Spatial](spatial.json) | Barcode alignment, image scale, spot diameter and orientation |
| [Differential](differential.json) | Contrast direction, adjustment, sample order and normalized counts |
| [Tissue](histology.json) | Crop registration and provenance of any calibration |
| [Flow](flow.json) | Transformed event coordinates, parent population and denominator |
| [Blot](blot.json) | Original lanes, order and source processing |
| [Structure](structure.json) | PDB entry, chain and heme coordinates |
| [Sensor](sensor.json) | Axis units and distinction between technical and device replication |
| [Survival](survival.json) | Entry time, censoring, event definition and independent risk table |
| [Distribution](distribution.json) | Missing rows, multiplicity and grouping |

Run `python biofigwink/scripts/render.py path/to/job.json new-output` from the repository root. To use your own data replace every source, caption, field and measurement setting that depends on the original study. Confirm the [input schema](../../biofigwink/references/advanced.md) and review all flags and the final figure.
