# BioFigWink 5.0.0 figure gallery

Each example includes a PNG, an editable SVG, a PDF and a caption. Click a preview to open the SVG. These are descriptive examples. The source studies and datasets retain their original terms.

## Do chilling responses differ between plant populations?

[![Plant carbon uptake by population, treatment and concentration](Uptake.png)](Uptake.svg)

Each thin line connects seven observations on one plant. Heavier lines show the means of three plants per treatment and population. At higher concentrations, the separation between the treatment means is greater in Mississippi. Line styles and marker shapes preserve the comparison in grayscale.

[PDF](Uptake.pdf) / [Caption](Uptake.txt) / [Script](plants.py) / [Potvin et al., Table 1](https://biology.mcgill.ca/faculty/potvin/articles/PotvinLech_90.pdf#page=4). R datasets::CO2. The concentration unit follows the original paper.

## Does absolute size tell the same story as relative width?

[![Raw and relative rear widths for 200 rock crabs](Crabs.png)](Crabs.svg)

Each sex and colour combination includes 50 crabs. The two scatter plots preserve common axes. The last panel shows the ratio calculated separately for each animal. Black strokes mark the median and interquartile range. The ratios describe shape without adjusting for allometry.

[PDF](Crabs.pdf) / [Caption](Crabs.txt) / [Script](morphology.py) / [MASS::crabs, Campbell and Mahon](https://stat.ethz.ch/R-manual/R-devel/library/MASS/html/crabs.html)

## How did individual weights change over time?

[![Body weight of sixteen rats across eleven observation days](Growth.png)](Growth.svg)

Each line follows a single animal. The three diet groups contain eight, four and four rats. The time scale preserves the adjacent observations on days 43 and 44. Initial body weights differ across groups. Rebuilding this example saves and reopens the native R object.

[PDF](Growth.pdf) / [Caption](Growth.txt) / [Script](body.py) / [nlme::BodyWeight, Hand and Crowder](https://stat.ethz.ch/R-manual/R-devel/library/nlme/html/BodyWeight.html)

## Did all four cell lines respond in the same direction?

<a href="Airway.svg"><img src="Airway.png" width="360" alt="Four matched control and dexamethasone measurements"></a>

Each segment connects measurements on the same cell line under control and dexamethasone treatment. The script checks the eight exported endpoints against the table. All four increases are visible even though some control values nearly coincide.

[Input table](expression.csv) / [Request](request.json) / [PDF](Airway.pdf) / [Caption](Airway.txt) / [GEO GSE52778](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE52778) / [Himes et al.](https://doi.org/10.1371/journal.pone.0099625)

## Reproduce the examples

Run these commands at the root of the [v5.0.0 source tree](https://github.com/Helkooo-del/BioFigWink/tree/v5.0.0). The Figures ZIP contains the gallery. The full source ZIP also contains the engine. Use Python 3.11 or 3.12 with Arial installed. Use a fresh output name for each run.

```bash
python -m pip install -r biofigwink/requirements.txt
python biofigwink/scripts/studio.py render examples/v5/request.json airway-output
```

For the other three examples install R with the recommended packages MASS and nlme. The native growth example also uses ggplot2, ragg, svglite, jsonlite, digest, systemfonts and scales. Set PYTHONPATH to the absolute path of biofigwink/scripts before changing directory. On Windows PowerShell use `$env:PYTHONPATH = (Resolve-Path ./biofigwink/scripts).Path`. On macOS or Linux use `export PYTHONPATH="$PWD/biofigwink/scripts"`.

```bash
cd examples/v5
Rscript --vanilla data.R
python plants.py uptake-output
python morphology.py crabs-output
python body.py weight-output
```

The displayed layouts are `uptake-output/overlay`, `crabs-output/sex` and `weight-output`. The other layouts are available for comparison. R 4.5.2, ggplot2 4.0.2, nlme 3.1-168 and MASS 7.3-65 were used for the published gallery. Reproduction on another device can change typography and file bytes. Check the exported values and appearance at the intended width.
