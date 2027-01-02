# Dependency notes

The repository's own code and documentation are released under the [MIT License](LICENSE). Third-party packages are installed separately and retain their licenses. No fonts, downloaded skill bundles, paper figures or user research datasets are shipped.

| Direct dependency | Purpose | Upstream terms |
| --- | --- | --- |
| [NumPy](https://github.com/numpy/numpy/blob/main/LICENSE.txt) | Arrays and descriptive statistics | BSD-3-Clause and bundled component notices |
| [Matplotlib](https://matplotlib.org/stable/project/license.html) | Plotting and fixed-size vector output | Matplotlib license |
| [Pillow](https://github.com/python-pillow/Pillow/blob/main/LICENSE) | Inspect PNG files and render proof images | MIT-CMU |
| [pypdf](https://github.com/py-pdf/pypdf/blob/main/LICENSE) | PDF boxes, text, embedded font streams | BSD-3-Clause |
| [colorspacious](https://github.com/njsmith/colorspacious/blob/master/LICENSE.txt) | Color-space conversion and perceptual simulations | MIT |

See the license files of the exact packages installed in your environment for transitive components. The synthetic examples can use DejaVu Sans when Arial is unavailable. No runtime API key, dataset download, or model service is needed to run the offline test fixtures.

The offline simulation suite also uses SciPy and scikit-learn (BSD-3-Clause) and umap-learn (BSD-3-Clause). See [example requirements](examples/requirements.txt).

The optional Prism bridge uses a separately installed Windows application. No GraphPad program or template is bundled. The real-data example credits the original GEO study and Bioconductor data processing in [the example notes](examples/geo/README.md). MIT covers the project code, not third-party software or upstream datasets.

The [public-data gallery](examples/atlas/README.md) additionally uses h5py, SciPy and xlrd. R datasets, Bioconductor DESeq2 and PyMOL are separate tools for regenerating the tables and structures. Source data require network access on first use. The annotated BBBC014 fields are adapted from Ilya Ravkin (CC BY 3.0). The 10x Genomics tissue image and count-based figures use CC BY 4.0 data. See the linked captions for attribution, changes and original terms.

BioFigWink 5.0.0 uses [PyMuPDF](https://pymupdf.readthedocs.io/en/latest/about.html) for PDF proof checks and panel assembly. The Python requirements install it separately. Review the upstream terms before redistributing an environment. The optional R workflow uses Rscript, ggplot2, ragg, svglite, jsonlite, digest, systemfonts and scales. Additional packages depend on the operation. See the [v5 examples](examples/v5/README.md) for the data sources and regeneration steps.

The optional [real-data suite](benchmarks/real/README.md) additionally uses R survival and Bioconductor DESeq2, FlowKit and FlowUtils to compare archived cytometry workspaces, and PyMuPDF for extracting image streams from source PDFs. Structure examples use PyMOL with PDB entries 4HHB and 1HHO. See the case table for upstream attributions, image changes and reuse conditions. These programs and the downloaded source archives are excluded from the skill ZIP.

## Earlier workflows

Pandas and SciPy support the task library. For imported plate assembly install PyMuPDF separately. No MuPDF binaries, application licenses, source scans or fonts are distributed. Check the [upstream terms](https://pymupdf.readthedocs.io/en/latest/about.html) for your use. R, Prism and Origin are optional, independent installations.
