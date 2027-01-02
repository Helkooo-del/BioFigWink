"""Three separate decisions at print size. The check command never grants approval."""

from pathlib import Path
import argparse, json

if __package__:
    from .proof_review import digest, write, inspect_page
else:
    from proof_review import digest, write, inspect_page


def manifest(folder):
    return {
        p.relative_to(folder).as_posix(): digest(p)
        for p in sorted(folder.rglob("*"))
        if p.is_file()
        and p != folder / "editorial.json"
        and "__pycache__" not in p.parts
    }


def read(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def verify(folder):
    folder = Path(folder)
    report = read(folder / "visual_review.json")
    files = manifest(folder)
    if not report.get("sha256") or any(
        files.get(n) != sig for n, sig in report["sha256"].items()
    ):
        raise ValueError("The reviewed files changed. Review the new export.")
    if not all(
        n in files
        for n in (
            "proof.png",
            "grayscale.png",
            "figure.png",
            "figure.pdf",
            "figure.svg",
            "caption.txt",
        )
    ):
        raise ValueError("Incomplete proof")
    pages = inspect_page(folder, report["width_mm"])
    if report.get("source_hashes"):
        cfg = read(folder / "source/request.json")
        for role, checksum in report["source_hashes"].items():
            name = Path(cfg["files"][role])
            if (
                name.is_absolute()
                or ".." in name.parts
                or files.get((Path("source") / name).as_posix()) != checksum
            ):
                raise ValueError("Source no longer matches this proof")
    issues = report["flags"] + pages["inspect"]
    return dict(
        target=report.get("purpose"),
        files=files,
        issues=issues,
        checked=report.get("data_checks", []),
        read_at_mm=[pages["width_mm"], pages["height_mm"]],
        prompts=report["notes"],
    )


def review(folder, response):
    """An explicit reviewer signs the scientific reading, design and production separately."""
    folder = Path(folder)
    triage = verify(folder)
    if response.get("png_sha256") != triage["files"]["figure.png"]:
        raise ValueError("Wrong image")
    if response.get("role") not in ("assistant", "researcher"):
        raise ValueError("State who read the figure")
    for field in (
        "reader",
        "readback",
        "evidence",
        "ambiguity",
        "layout",
        "colour",
        "physical",
        "tradeoff",
    ):
        if not isinstance(response.get(field), str) or not response[field].strip():
            raise ValueError("Missing observation: " + field)
    states = {k: response.get(k) for k in ("science", "design", "production")}
    if not all(x in ("accept", "revise", "hold") for x in states.values()):
        raise ValueError("Resolve all three reviews")
    if (
        states["science"] == "accept"
        and not triage["checked"]
        and not response.get("independent_check")
    ):
        raise ValueError("State which independent check covered the requested result")
    if (
        triage["issues"]
        and states["production"] == "accept"
        and not response.get("resolution")
    ):
        raise ValueError("Explain every production flag")
    ready = set(states.values()) == {"accept"}
    record = dict(
        response=response,
        files=triage["files"],
        issues=triage["issues"],
        states=states,
        ready=ready,
    )
    with (folder / "editorial.json").open("x", encoding="utf8") as f:
        json.dump(record, f, indent=2, ensure_ascii=False, allow_nan=False)
    return record


def status(folder):
    folder = Path(folder)
    p = folder / "editorial.json"
    if (folder / "book.json").exists():
        path = folder / "selection.json"
        if not path.exists():
            return dict(ready=False, state="pending")
        selected = read(path)
        if selected["book"] != digest(folder / "book.json"):
            return dict(ready=False, state="changed")
        for name, checksum in selected["reports"].items():
            if (
                Path(name).name != name
                or name in (".", "..")
                or (folder / name).resolve().parent != folder.resolve()
            ):
                raise ValueError("Invalid selection")
            report = folder / name / "editorial.json"
            if (
                not report.exists()
                or digest(report) != checksum
                or status(folder / name)["state"] == "changed"
            ):
                return dict(ready=False, state="changed")
        if selected["option"] not in selected["reports"]:
            return dict(ready=False, state="changed")
        return dict(status(folder / selected["option"]), option=selected["option"])
    if not p.exists():
        return dict(ready=False, state="pending")
    r = read(p)
    if r["files"] != manifest(folder):
        return dict(ready=False, state="changed")
    good = all(
        r["states"].get(k) == "accept" and r["response"].get(k) == "accept"
        for k in ("science", "design", "production")
    )
    return dict(
        ready=bool(good and r["ready"]), state=r["states"], reader=r["response"]["role"]
    )


def choose(book, name, reason):
    folder = Path(book)
    index = read(folder / "book.json")
    if (
        not reason.strip()
        or name not in index["options"]
        or Path(name).name != name
        or name in (".", "..")
    ):
        raise ValueError("Name a draft and explain the trade-off.")
    leaf = folder / name
    if leaf.resolve().parent != folder.resolve():
        raise ValueError("Invalid draft location")
    for k, o in index["options"].items():
        if o["state"] != "inspect":
            continue
        if (
            Path(k).name != k
            or k in (".", "..")
            or (folder / k).resolve().parent != folder.resolve()
        ):
            raise ValueError("Invalid book entry")
        current = verify(folder / k)
        if any(current["files"].get(fn) != h for fn, h in o["files"].items()):
            raise ValueError("Candidate has changed")
        if (
            not (folder / k / "editorial.json").exists()
            or status(folder / k)["state"] == "changed"
        ):
            raise ValueError("Review all viable alternatives before choosing")
    if index["options"][name]["state"] != "inspect" or not status(leaf)["ready"]:
        raise ValueError("Selected option still needs work")
    out = dict(
        option=name,
        reason=reason,
        book=digest(folder / "book.json"),
        reports={
            n: digest(folder / n / "editorial.json")
            for n, o in index["options"].items()
            if o["state"] == "inspect"
        },
    )
    with (folder / "selection.json").open("x", encoding="utf8") as fp:
        json.dump(out, fp, ensure_ascii=False, indent=2)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action", choices=["inspect", "record", "status", "choose"])
    ap.add_argument("folder", type=Path)
    ap.add_argument("item", nargs="?")
    ap.add_argument("--reason", default="")
    args = ap.parse_args()
    if args.action in ("record", "choose") and not args.item:
        ap.error("Provide review file or option name")
    if args.action == "record":
        data = review(args.folder, read(Path(args.item)))
    elif args.action == "choose":
        data = choose(args.folder, args.item, args.reason)
    elif args.action == "status":
        data = status(args.folder)
    else:
        data = verify(args.folder)
    print(json.dumps(data, ensure_ascii=False, indent=2))
