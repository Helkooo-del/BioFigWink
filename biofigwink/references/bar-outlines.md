# Choosing bar outlines at print size

Keep the measured values, baseline, category order, uncertainty, point layer and group colors fixed. Use only a boundary needed to distinguish a fill from its background or its neighbour. Choose one treatment per comparable set and match the legend. Review the PDF and grayscale PNG at final width.

## Visual precedents

The following are local observations of individual panels in the literature index. They illustrate choices, not a publisher rule.

- [PMC7267778, Fig. 2A](https://pmc.ncbi.nlm.nih.gov/articles/PMC7267778/#fig2) uses open paired columns and group-colored outlines with individual observations. Keep an explicit template’s colored edges when the edge itself encodes identity.
- [PMC8116309, Fig. 4A](https://pmc.ncbi.nlm.nih.gov/articles/PMC8116309/#fig4) separates paired gray and blue fills with fine dark boundaries. [PMC10869272, Fig. 1a](https://pmc.ncbi.nlm.nih.gov/articles/PMC10869272/#Fig1) uses outlines across several fill colors with overlaid points and caps. Preserve the experiment’s own summary and error definition.
- [PMC9240327, Fig. 3A](https://pmc.ncbi.nlm.nih.gov/articles/PMC9240327/#fig3) separates pale stacked segments with fine boundaries. [PMC11113010, Fig. 1A](https://pmc.ncbi.nlm.nih.gov/articles/PMC11113010/#F1) shows a dense signed series. Dense profiles need a readable envelope at print size.

## Implementation

Studio accepts optional bar_outline on the request. The default auto uses actual bar geometry after layout, including horizontal bars. The engine applies these engineering heuristics, which are adjustable implementation choices.

1. Preserve user-defined visible strokes, zero line widths, hatches, zero-height bars and non-bar marks. Respect frozen artwork. Old explicit library recipes keep their styling by default.
2. Avoid a stripe pattern in contiguous bins, along residue sequences and when the median printed thickness is under 3 pt. Flag insufficient background contrast for review where outlines would make the marks too dense.
3. With independent fill segments, use the background and the actual fill after alpha compositing. A luminance contrast ratio below 1.85 triggers a contour for discrete groups. Adjacent stacked fills with ratio below 1.4 can use finer boundaries. Test grayscale and color-deficiency previews separately. A shared dark stroke cannot encode group identity.
4. Give grouped comparisons and bar summaries with uncertainty or individual observations a thin neutral edge. Use a maximum of 0.55 pt, 0.38 pt for stacks. Limit by axes weight, printed width and spacing. Leave well-separated high-contrast counts unoutlined.
5. Compare matching legend handles and the rendered SVG styles. Read metrics.bar_outlines in result.json or bar_outlines in figure.qc.json. Unresolved pale fills require visual review. Correct the colors only when the project allows it.

Use on or off for an explicit author instruction. Use preserve for exact source styling. Do not ask a researcher to specify this option for ordinary requests. For Prism, Origin, MATLAB or R, apply the same decision within the native project if supported. Preserve native exports when style controls are unavailable. The automatic Python renderer acts on Matplotlib bar containers only.
