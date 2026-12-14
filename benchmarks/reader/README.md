# Single-reader blinded comparison

[中文评测方法](README.zh-CN.md)　[Blank score sheet](ballot.csv)

**Status** — public protocol and blank ballot. No individual votes or comparative results are published here.

The question for each task is **Which first draft would you put in a paper with the least revision, and why?** The reader sees anonymous figures. The person or system generating them knows which skill ran. Report a project contributor's preferences as such.

## Check the brief before freezing it

Before freezing the task, [check the brief](../../biofigwink/scripts/brief.py) and save its checksum. Separate the reader’s question from the coordinator’s checks. Give every arm the same source values, study design, endpoints and delivery constraints. Keep the numerical answer key outside the art brief. Check coordinates, intervals, annotations, captions and supplied tables against that key. Requiring a number in an audit file does not require printing it on a figure.

When testing layout judgment, leave the number of panels, plot form and label placement open unless an actual submission or user constraint fixes them. A task prescribing those decisions measures compliance. Record that limitation and exclude it from claims about autonomous design. Record an all-rejected set without assigning a winner. A revision informed by the reader belongs to development.

Give the same brief on data structure, measurement meaning and the reader question. Keep technical settings and verification records separate. Offer equal public search access or a shared offline collection for inspecting original panels. Record actual figure use. Label offline tests without access to comparable artwork separately from evaluations of the full literature workflow.

## Prepare a round

1. Pick a small set of real tasks supported by both skills. For example, use paired measurements, a single-cell map with markers, a microscopy crop and a sensor trace. Prefer studies the reader has never seen. Mark familiar gallery examples as practice. Record the intended comparison, biological unit, expected values and final width before drawing.
2. Freeze the data files and checksums, user prompt, model version, settings, time and tool budgets, software, network access and output requirements. Record each skill's version. Start clean sessions without unrelated skills, personal preferences or prior drafts. Change only the active skill and its invocation. Run each model as a separate comparison.
3. Save the first delivered figure and caption per condition. Keep failures and timeouts. No manual retouching or best-of selection. Compare only outputs produced within the same budget.
4. Have a coordinator or script assign A and B independently for each task. Keep the key outside the review folder. Use neutral file names, strip identifying metadata from review copies, and show both figures at the requested physical size. Keep scientific labels, scales and necessary attribution. Log any visible identity clue or familiar design.

## Read before revealing

- **First look.** Read the task and both figures. Write one sentence about the direction, pattern or exception you see. Record A, B, tie, neither or unsure and one reason. Check label size, overlap, hierarchy and color meaning. A tie means both are usable.
- **Evidence check.** Review the captions and source values under the same masking. Check IDs, units, denominators, omitted observations and image calibration. Record each figure as pass, fail or unresolved. Keep the initial preference. A factual error rules that draft out of the paper-ready choice. Record missing output separately.
- **Lock the votes.** Save the completed [score sheet](ballot.csv) before revealing any mapping. Use one row per task. Summarize first impressions and final choices separately, including ties, neither, uncertainty and missing outputs. Count shared datasets once when describing study coverage.

Report model, skill versions, task selection, reader role and any broken masking. Keep a single reader's results descriptive. Independent multi-reader evaluation needs separate reviewers and new held-out tasks. Never publish a reader's identity or raw comments without permission.

## Example prompt for a practice run

> Use GSE52778.csv to show how CRISPLD2 CPM differs between untrt and trt for each matched cell line. Preserve every measured value. Prepare an 89 mm wide PNG, an editable figure and a short caption for a paper. Use the supplied analysis and avoid adding hypothesis tests.

Use the [public table](../../examples/geo/GSE52778.csv) alone in each run. The repository already shows this task, so it is suitable for rehearsal. Do not send a sample rendering or the evaluation key with the prompt.
