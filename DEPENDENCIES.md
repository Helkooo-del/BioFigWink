# Dependency notes

The repository's own code and documentation are released under the [MIT License](LICENSE). Third-party packages are installed separately and retain their licenses. No fonts, downloaded skill bundles, paper figures or user research datasets are shipped.

| Direct dependency | Purpose | Upstream terms |
| --- | --- | --- |
| [NumPy](https://github.com/numpy/numpy/blob/main/LICENSE.txt) | Arrays and descriptive statistics | BSD-3-Clause and bundled component notices |
| [Matplotlib](https://matplotlib.org/stable/project/license.html) | Plotting and fixed-size vector output | Matplotlib license |
| [Pillow](https://github.com/python-pillow/Pillow/blob/main/LICENSE) | Inspect PNG files and render proof images | MIT-CMU |
| [pypdf](https://github.com/py-pdf/pypdf/blob/main/LICENSE) | PDF boxes, text, embedded font streams | BSD-3-Clause |
| [colorspacious](https://github.com/njsmith/colorspacious/blob/master/LICENSE.txt) | Color-space conversion and perceptual simulations | MIT |

See the license files of the exact packages installed in your environment for transitive components. The synthetic examples can use DejaVu Sans when Arial is unavailable. No runtime API key, dataset download, or model service is needed to run the Python examples.

The optional biology gallery also uses SciPy and scikit-learn (BSD-3-Clause) and umap-learn (BSD-3-Clause). See [example requirements](examples/requirements.txt).

The optional Prism bridge uses a separately installed Windows application. No GraphPad program or template is bundled. The real-data example credits the original GEO study and Bioconductor data processing in [the example notes](examples/geo/README.md). MIT covers the project code, not third-party software or upstream datasets.
