"""Render a real alternative and verify evidence invariants before visual review.

Run on a writable local job directory. All config changes are confined to
temporary sibling files, which preserve the job's relative input paths.
"""

import argparse
import json
import tempfile
from pathlib import Path

if __package__:
    from .render import choose_kind, run
else:
    from render import choose_kind, run


def variants(job):
    """Only compare layouts compatible with the same reader question."""
    kind = choose_kind(job)
    if (
        kind == "field"
        and job.get("reader_goal") == "localization"
        and not job.get("roi_profile")
    ):
        return (
            "detail_channels",
            (False, True),
            "Do separate magnified channels change the localization judgment?",
        )
    if kind == "survival":
        return (
            "risk_table",
            ("supplement", "inline"),
            "Does tail support change interpretation at the requested time?",
        )
    if kind == "paired" and job.get("reader_goal") == "change":
        return (
            "change_view",
            ("ranked", "ecdf"),
            "Can small changes and ties be read at final width? Is individual order meaningful?",
        )
    raise ValueError(
        "No second compatible layout registered. Compare alternatives from the decision guide."
    )


def compare(config, dest):
    config = Path(config).resolve(strict=True)
    dest = Path(dest)
    initial = config.read_bytes()
    job = json.loads(initial.decode("utf-8-sig"))
    key, choices, question = variants(job)
    dest.mkdir(exist_ok=False, parents=True)
    results = []
    records = []
    for choice in choices:
        test = dict(job, **{key: choice})
        folder = dest / str(choice).lower()
        temp = None
        try:
            with tempfile.NamedTemporaryFile(
                dir=config.parent,
                suffix=".json",
                mode="w",
                encoding="utf8",
                delete=False,
            ) as stream:
                temp = Path(stream.name)
                json.dump(test, stream, ensure_ascii=False)
            record = run(temp, folder)
            (folder / "job.json").write_bytes(temp.read_bytes())
        finally:
            if temp is not None:
                temp.unlink(missing_ok=True)
        results.append(
            {
                "variant": choice,
                "structure": record["structure"],
                "flags": record["flags"],
                "size": record["size_mm"],
                "seconds": record["elapsed_seconds"],
            }
        )
        records.append(record)
    a, b = records
    if initial != config.read_bytes() or a["inputs"] != b["inputs"]:
        raise ValueError("Source changed between runs")
    for row in records:
        if key == "detail_channels":
            row["metrics"] = {
                k: v
                for k, v in row["metrics"].items()
                if k not in ("layout", "initial_dpi")
            }
    if a["metrics"] != b["metrics"]:
        raise ValueError("Draft evidence changed")
    identical = a["outputs"]["png"] == b["outputs"]["png"]
    report = {
        "variable": key,
        "question": question,
        "inputs": a["inputs"],
        "drafts": results,
        "identical_png": identical,
        "status": "redesign" if identical else "inspect_at_final_size",
    }
    (dest / "comparison.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False),
        encoding="utf8",
    )
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config")
    parser.add_argument("dest")
    print(
        json.dumps(compare(**vars(parser.parse_args())), indent=2, ensure_ascii=False)
    )
