"""Search open articles by public query. Rank figure captions for visual review."""

import argparse
import hashlib
import json
import re
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

ROOT = "https://www.ebi.ac.uk/europepmc/webservices/rest/"
LIMIT = 12_000_000


def request(path, cache, offline):
    key = hashlib.sha256(path.encode()).hexdigest()
    dest = cache / (key + ".bin")
    if dest.is_file():
        data = dest.read_bytes()
    elif offline:
        raise FileNotFoundError("Missing cached response")
    else:
        req = Request(
            ROOT + path,
            headers={"User-Agent": "BioFigWink/0.3 (public figure metadata)"},
        )
        for attempt in range(3):
            try:
                with urlopen(req, timeout=25) as f:
                    data = f.read(LIMIT + 1)
                break
            except OSError:
                if attempt == 2:
                    raise
                time.sleep(1 + attempt)
        time.sleep(0.35)
    if len(data) > LIMIT:
        raise ValueError("Response exceeds size limit")
    if path.startswith("search?"):
        json.loads(data)["resultList"]
    else:
        if b"<!ENTITY" in data or ET.fromstring(data).tag.split("}")[-1] != "article":
            raise ValueError("Unexpected article format")
    if not dest.exists():
        cache.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
    return data


def figures(xml, record, terms):
    root = ET.fromstring(xml)
    for elem in root.iter():
        elem.tag = elem.tag.split("}")[-1]
    ids = {
        a.get("pub-id-type"): a.text
        for a in root.findall("./front/article-meta/article-id")
    }
    doi = record.get("doi") or ids.get("doi")
    if doi and ids.get("doi") and doi.casefold() != ids["doi"].casefold():
        raise ValueError("Article DOI mismatch")
    pmcid = record["pmcid"]
    for key in ("pmc", "pmcid"):
        if ids.get(key) and ids[key].removeprefix("PMC") != pmcid[3:]:
            raise ValueError("Article PMCID mismatch")
    for fig in root.iter("fig"):
        label = fig.findtext("label")
        caption = fig.find("caption")
        if caption is None or not label or not fig.get("id"):
            continue
        words = " ".join(" ".join(caption.itertext()).casefold().split())
        matches = [
            term
            for term in terms
            if re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", words)
        ]
        if matches:
            yield dict(
                pmcid=pmcid,
                doi=doi,
                label=label,
                figure_id=fig.get("id"),
                url=f"https://pmc.ncbi.nlm.nih.gov/articles/{pmcid}/figure/{quote(fig.get('id'), safe='')}/",
                matches=matches,
                article_sha256=hashlib.sha256(xml).hexdigest(),
                visual_review="pending",
            )


def search(query, terms, limit, cache, offline=False):
    terms = sorted({" ".join(t.casefold().split()) for t in terms if t.strip()})
    if not terms or not query.strip() or not 1 <= limit <= 10:
        raise ValueError("Provide a public query, search terms and 1 to 10 articles")
    params = {
        "query": f"({query}) AND OPEN_ACCESS:Y",
        "format": "json",
        "pageSize": limit,
    }
    data = request("search?" + urlencode(params, quote_via=quote), cache, offline)
    records = json.loads(data)["resultList"].get("result", [])
    hits = []
    errors = []
    processed = set()
    for rec in records[:limit]:
        uid = rec.get("pmcid") or ""
        if not re.fullmatch("PMC[0-9]+", uid):
            errors.append({"reason": "missing PMCID"})
            continue
        if uid in processed:
            continue
        processed.add(uid)
        try:
            xml = request(uid + "/fullTextXML", cache, offline)
            hits.extend(list(figures(xml, rec, terms)))
        except (OSError, ValueError, ET.ParseError) as e:
            errors.append({"pmcid": uid, "reason": type(e).__name__})
    hits.sort(key=lambda x: (-len(x["matches"]), x["pmcid"], x["figure_id"]))
    return dict(
        query=query,
        terms=terms,
        articles_returned=len(records),
        candidates=hits,
        errors=errors,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--public-query",
        required=True,
        help="Only public terms or DOI. Sent to Europe PMC unless offline.",
    )
    parser.add_argument(
        "--term",
        action="append",
        required=True,
        help="Local caption term. Repeat for additional terms.",
    )
    parser.add_argument("--limit", type=int, default=3)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    report = search(args.public_query, args.term, args.limit, args.cache, args.offline)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    if report["errors"] and not report["candidates"]:
        raise SystemExit(1)
