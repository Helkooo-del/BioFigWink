# Contributing

Use a minimal synthetic dataset for a bug report. Include Python and plotting-library versions, expected and observed behavior, and the final figure width. Redact labels, absolute paths, unpublished results and patient identifiers from images and reports.

Run the unit tests and examples from the repository root before proposing a change. Where possible, add a test that fails before your fix. For visual changes include before and after renders at the same size, an explanation of the comparison they support, and the source or provenance of any new assets.

```bash
python -m unittest discover -s biofigwink/tests -v
python biofigwink/scripts/demo.py demo-pairs
python examples/gallery.py demo-output/gallery
```

Do not commit virtual environments, credentials, QC reports, proprietary font files or third-party journal illustrations. Contributions are under the project's MIT license.
