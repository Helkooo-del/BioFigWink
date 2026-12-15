"""Inventory figure sources locally. A checksum does not establish scientific validity."""

import argparse
from collections import Counter, defaultdict
import csv
import hashlib
from pathlib import Path
import json

if __package__:
    from . import evidence
else:
    import evidence


def register(images):
    from PIL import Image

    regions = evidence.read("regions")
    readings = {r["id"]: r for r in evidence.read("readings")}
    uses = defaultdict(list)
    for card in evidence.read("atlas-choices"):
        uses[card["record"]].append(card)
    matches = 0
    for r in regions["records"]:
        i = r["id"]
        a = readings[i]
        if (r["doi"], r["fig"]) != (a["doi"], a["fig"]):
            raise ValueError(f"Figure record mismatch {i}")
        accession = r["accession"].removeprefix("PMC")
        if not accession.isdigit() or not str(r["fig"]).isdigit():
            raise ValueError("Unexpected filename component")
        source = images / (accession + "-" + str(r["fig"]) + ".jpg")
        integrity = "missing"
        if source.is_file():
            if hashlib.sha256(source.read_bytes()).hexdigest() != r["figure_sha256"]:
                integrity = "checksum mismatch"
            else:
                with Image.open(source) as im:
                    integrity = (
                        "verified"
                        if list(im.size) == r["figure_size_px"]
                        else "dimension mismatch"
                    )
                    im.verify()
        links = []
        flags = list(a["review_flags"])
        for card in uses[i]:
            if (
                integrity != "verified"
                or flags
                or (card["doi"], card["figure"], card["sha256"])
                != (r["doi"], r["fig"], r["figure_sha256"])
            ):
                raise ValueError(f"Invalid active source {i}")
            links.append(f"{card['letter']} -> {card['target']}")
            matches += 1
        state = (
            "hold"
            if flags or integrity != "verified"
            else ("linked" if links else "index")
        )
        yield dict(
            record=i,
            doi=a["doi"],
            figure=a["fig"],
            primary_panel=a["panel"],
            source=source.name,
            integrity=integrity,
            review_flags=", ".join(flags),
            source_form=regions["forms"][a["form_code"]]["form"],
            window_status=r["window_scope"],
            status=state,
            linked_panels=", ".join(links),
            linked_count=len(links),
            observation=a["style"],
            use_when=a["transfer"],
            avoid=a["avoid"],
            source_url="https://pmc.ncbi.nlm.nih.gov/articles/"
            + r["accession"]
            + "/#"
            + r["anchor"],
        )
    if matches != len(evidence.read("atlas-choices")):
        raise ValueError("Unresolved active reference")


def report(images, output):
    rows = list(register(images))
    output.mkdir(exist_ok=True, parents=True)
    with (output / "records.csv").open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    k: (
                        "'" + v
                        if isinstance(v, str)
                        and v.lstrip().startswith(("=", "-", "@", "+"))
                        else v
                    )
                    for k, v in row.items()
                }
            )
    stats = dict(
        papers=len({x["doi"] for x in rows}),
        records=len(rows),
        images=Counter(x["integrity"] for x in rows),
        status=Counter(x["status"] for x in rows),
        held_papers=len({x["doi"] for x in rows if x["status"] == "hold"}),
        linked_papers=len({x["doi"] for x in rows if x["status"] == "linked"}),
        mappings=sum(x["linked_count"] for x in rows),
        meaning="Image identity and v3 use only. Index status gives no permission to infer visual semantics automatically.",
    )
    (output / "summary.json").write_text(json.dumps(stats, indent=2), "utf8")
    return stats


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("images", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(report(args.images, args.output))
