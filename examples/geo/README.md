# CRISPLD2 expression in four matched airway smooth muscle cell lines

![Native Prism and independent Python views of real matched data](../geo.png)

**Real reanalysis.** [GEO GSE52778](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE52778), [Himes et al., PLOS ONE 2014](https://doi.org/10.1371/journal.pone.0099625). Gene counts were obtained from the [Bioconductor airway package](https://bioconductor.org/packages/airway/), which provides an eight-library subset of this experiment. This display uses CPM. It does not reproduce the original paper's qPCR or fold-change panels.

One line connects the same cell line under control and dexamethasone treatment (DEX). Four cell lines, no albuterol. CRISPLD2 corresponds to ENSG00000103196. CPM equals the gene count divided by the sum of all gene counts in that library, multiplied by one million. Three control points are very close and overlap without jitter. See [all counts, library sums, cell IDs and accessions](GSE52778.csv). No inferential test was performed.

- Run `Rscript prepare.R` here with SummarizedExperiment installed to regenerate GSE52778.csv, paired.tsv and prism.tsv. The downloaded airway.RData used here had SHA-256 98D05E82867AE4BED92295EB8863AB6C1AA694876F2B29B455C30A559F801CD0. The upstream development branch may change. The CSV is included for offline use.
- Run `python python_plot.py` here with Arial installed to verify the CPM values and render the right panel. Both engines receive the same four-decimal input. Python keeps the control symbols open and uses a contrasting outline on DEX points.
- The left panel is an original GraphPad Prism 10.6 Windows export, using a locally adapted paired template and the Pearl scheme. A licensed local Prism installation and a suitable user template are required. Follow the [Prism guide](../../biofigwink/references/prism.md) with prism.tsv and the optional argument `--scheme Pearl`. Check y limits 0 to 400, interval 100, units, pairing and tick labels. The template is not distributed. The two engine names were added outside the graph areas during page assembly.

The original comparisons in Himes et al. Figs. 2–3 use grayscale. The warm treatment accent here illustrates an alternative visual encoding in two plotting engines. It is not a global color preset.
