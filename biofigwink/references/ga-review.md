# Graphical abstracts from a full paper

Start from the paper, the biological question and the intended audience. Create the internal record yourself. A researcher should never have to supply a graph, pick a composition or learn software-specific controls. Retain the [journal and delivery checks](overview-design.md).

## Read before drawing

1. Locate the full paper and any corrections. Read the question, results, captions, methods and relevant supplements. Identify which result would change the reader's understanding. Write one claim at the resolution of the experiment.
2. Record each material, system, intervention, matched control and measured endpoint. Mark whether a control is between animals, paired within one animal, an ex vivo sample or a separate assay. A missing supplement that determines direction, denominator or the comparison blocks that claim. Resolve it or narrow the claim.
3. Write the full evidence graph. Bind every relation to an experimental figure. Choose only the subset that explains the insight and its decisive control. Keep the full chain in the accompanying JSON. Include what was omitted and why.
4. Use the five composition choices below. Draw anatomical structures with restrained depth. Reuse shapes only for the same biological entity. Label symbols directly. Avoid generic process boxes, miniature legends, simulated observations and ornamental arrows. A proposal or inferred pathway needs explicit wording or omission.
5. Hide the title. At 360 px, identify the comparison, operation and direction. Then inspect the actual output width, including labels, stroke weights, muted colors and small structures. Check the final journal guide and author permissions independently.

## Choose a composition

- **Comparison** mirrors two or three matched states at one scale. Change only the feature under test. For loss followed by rescue, show the original state, the disruption and the restored endpoint. Label what was restored.
- **Single scene** places an intervention at the correct site. Follow it to one consequence. Remove side assays that leave the interpretation unchanged.
- **Detail** identifies a source object and magnifies the relevant location. Use unheaded leaders. Keep orientation and distinguish measured localization from a proposed molecular mechanism.
- **Sequence** keeps events in experimental order. Label the substance for a transfer or the manipulation for an intervention. Adjacent steps alone support chronology.
- **Branches** retain the common starting material and separate readouts. Keep parallel endpoints separate even if they vary together. A loss and its reversal belong on the same experimental branch.

## Inspect eight full-paper cases

Each [case record](ga-review/) contains a question, methods, scope, exclusions, figure anchors and a directed evidence map. The images are original illustrations. The first two adapt earlier project artwork. All are schematics. The illustrations use no extracted bands, trajectories or microscopy pixels.

- [Plasma transfer](ga-review/exercise.svg) and [source](https://doi.org/10.1126/science.aaw2622). Figure 1 compares transfer from active and sedentary donors. Figure 2 nominates a circulating candidate. Figures 3 and 5 separately test hepatic expression and catalytic activity. The in vitro cleavage assay and mouse memory test answer different questions. Keep the inactive H133N comparison and omit brain entry.
- [Retinal interface](ga-review/retina.svg) and [source](https://doi.org/10.1038/s41467-018-03212-0). Figures 1 and 3 establish the interface and response. Figure 4 separates blockade from washout ex vivo. Figures 7 and 8 show cortical activity and pupil responses in vivo. The latter uses the other eye as a comparator. Limit the claim to light responses.
- [Liver and brain](ga-review/fgf21.svg) and [source](https://doi.org/10.1016/j.cmet.2023.02.005). Figures 1–3 separate ethanol concentrations, genetic loss and recovery after administered FGF21. Figures 5–6 support the neuronal branch. Show the locus coeruleus as a regional enlargement. Recovery concerns righting in mice.
- [Olfactory memory](ga-review/sleep.svg) and [source](https://doi.org/10.1016/j.cell.2023.05.006). Figures 1, 3, 5 and 6 distinguish training, early disturbance, interneuron function and GRASP signal. Align the two 16-hour readouts. Leave the relation between reporter change and memory unheaded.
- [Autophagic recruitment](ga-review/p62.svg) and [source](https://doi.org/10.1016/j.molcel.2023.09.004). Figures 1, 2 and 7 identify sites and enzymes. Figures 5 and 6 distinguish cellular recruitment from a reconstituted assay. Align the membranes, compare wild type with the C289,290S mutant and describe relative recruitment. Distances are schematic.
- [Auxin response](ga-review/auxin.svg) and [source](https://doi.org/10.1016/j.cell.2023.11.021). Figures 2 and 4 narrow a multispecies survey to candidate kinases. Figure 7 tests movement and complementation. Show the Arabidopsis root experiment only. Arrows indicate the additional response to auxin over mock. Basal movement may persist in the mutant.

Two additional studies use the same layout engine as new papers. They have editable biological objects and no fixed illustration.

- [Hydration and lifespan](ga-review/sucrose.json) from [van Dam et al.](https://doi.org/10.1016/j.cmet.2020.02.016). Figure 1E shows restoration to the reference lifespan with extra water. Figure 2A–B shows persistent lipid accumulation at day 28. Split the branches at the treatment. Connecting the two readouts would suggest an unsupported chain. The fly, hourglass and fat body are qualitative symbols.
- [Muscle angiogenesis](ga-review/capillary.json) from [Fan et al.](https://doi.org/10.1016/j.cmet.2021.07.015). Figure 5 localizes the exercise response to oxidative muscle. Figure 6G–I compares endothelial Atf4 loss with wild type and sedentary baselines. Magnify the muscle, align the two regions, and change only schematic capillary density. No vessel count is encoded.

## Reproduce or adapt

Run inside the skill folder.

~~~bash
python scripts/ga_review.py list
python scripts/ga_review.py audit local-jats-folder
python scripts/ga_review.py find "synapse" --pattern comparison
python scripts/ga_review.py examples output --width-mm 178
python scripts/ga_review.py check references/ga-review/sleep.json --xml article.xml
python scripts/ga_review.py render my-story.json output --xml article.xml
~~~

Use an unoccupied output folder. The six selected corpus papers use JATS XML. The plasma case uses a PMC BioC JSON document, the retinal case JATS. Include the exact source snapshot when checking a recorded checksum. With no article, only the graph and artwork binding can be checked. With an article, the script verifies identity, optional byte digest and a caption phrase for each node. Biological interpretation, the control choice and the direction of change remain author review items.

Copy one case JSON to create an internal story. Assign a unique ID, supply the new paper and recompute the SHA-256 digest from its bytes. Numeric PMC and DOI anchors are required for this published-paper workflow. Use the regular [overview process](overview-design.md) for unpublished work. Order nodes from earliest evidence to latest. A node records one figure ID, a short contiguous caption anchor, system, finding, control, concise display label and one available mark. Choose from mouse, runner, tube, liver, brain, eye, retina, worm, neuron, synapse, droplet, enzyme, plant, cell, fly, hydrated-fly, water, fat-body, lifespan, muscle-dense and muscle-sparse. Commission a specific vector object when none fits.

Each link has start, end, kind, display label and basis. Basis is the supporting endpoint ID. Use comparison, detail, association, transfer, sequence, intervention, rescue or causal. A rescue requires an earlier controlled disruption in the same system. A causal link also requires mechanism and perturbation fields. Keep them out of the narrative if the paper cannot establish them. Avoid causal links from a screen, co-occurrence, expression change or predicted interaction alone.

SVG, the story and the review JSON use the Python standard library. Installing resvg-py adds a PNG at 600 pixels per inch of requested width and a separate 360 px proof. The 178 mm default is an engineering preview size. Exact cases reuse bound illustrations. A new graph produces a draft with editable objects, connections, labels and embedded evidence. Graphs exceeding the available symbols, connected layers or label space need custom illustration. Check for overlaps and verify that glyphs depict the intended anatomy before accepting any draft.

## Audit scope

[The index](ga-review/index.csv) extends the [269 original image records](overview-index.csv) by PMC and DOI. Each source was programmatically checked for article identity, title, graphical abstract link, image hash and dimensions, main text, methods section and a caption with an in-text cross-reference. The candidate figure anchor ranks shared terms from the title, abstract, caption and referencing paragraphs. XML hashes identify the actual full-text snapshots. A match is a retrieval aid.

A visual pass over 269 thumbnails recorded focal objects, a suggested reading path and one primary composition per image. Counts were 87 comparisons, 68 sequences, 48 branches, 45 details and 21 single scenes. These are interpretive choices for reuse. The earlier layout index describes spatial arrangement and can classify the same image differently. Four rows marked case and two marked scene have study-specific evidence records. The other 263 rows remain screen-level visual references with unresolved arrow semantics. Never import a molecular relationship from one of those rows. Resolve it against the source or leave it out. Two additional non-Cell Press studies are separate from the 269. Local source XML, article text and original publisher images are excluded from the distribution.

## Decide what to draw

For each indexed article, [caption cues](ga-review/checks.json) retain exact words from its candidate panel. The optional referring paragraph and methods words belong to the same lexical category. Other panel IDs suggest further reading. An empty field indicates no detected match. The audit command needs the original numeric PMC filenames with an XML extension. It verifies article hashes, panel IDs, citation links and literal anchors. Neither a word match nor an indexed pattern establishes direction.

Use the verification prompts returned by find to check controls, assay, timing and spatial scale in the new paper. For instance, a genotype cue calls for the correct tissue and baseline. A modeled complex calls for distinguishing predicted and resolved structure. Select the layout from the verified relationships. Multiple endpoints branch before any detail enlargement. Single paths prioritize local detail, aligned comparisons, a two-object scene, then a sequence. Related PMCs in the review file are visual references only.

The draft checks reserved artwork, label, leader and connector regions, records their coordinates and rejects labels below a 5 pt engineering floor. Verify the target journal size separately. Arial metrics use Pillow when available. Otherwise check the approximate advances against the actual font in the exported proof. Recheck every custom object at final size and at 360 px.
