# Figure gallery

[Seven fields of biology, full captions and reproduction steps](atlas/README.md)　[七组真实数据图注](atlas/图注.md)　[Native Prism and Python comparison](geo/README.md)

## Offline testing

From the repository root, use empty destinations. These commands run the software tests and deliberately simulated fixtures for regression testing. All showcase figures above come from public measurements or structural data.

```bash
python -m unittest discover -s biofigwink/tests -v
python biofigwink/scripts/demo.py demo-pairs
python examples/gallery.py demo-output/gallery
python -m pip install -r examples/requirements.txt
python examples/biology.py demo-output/biology
```

The optional tests use synthetic fixtures for paired values, sensor signals, cell counts, cytometry and imaging. Generated QC files can contain local paths. Review them before sharing.
