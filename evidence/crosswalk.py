"""Index OPP 1964–67 by ID and references. Python 3.10+ and pypdf.
Usage: python3 crosswalk.py path/to/pdf_directory output_directory
Inputs: opp-1964.pdf ... opp-1967.pdf, matching the release below.
Only identifiers, summary counts and page numbers are exported.
"""
from pathlib import Path
import csv
import hashlib
import io
import re
import sys
import unicodedata
from pypdf import PdfReader

EDITIONS = {
  1964: (325, 648, "9cfc6a55bfff04a282901e83e8a1a68d8c15110176d2f8d8df3c740832bb8243"),
  1965: (214, 425, "ce4339b31b864e4cf1a75702ae6114f9094a8c5a7d145deda93937a2b6cae409"),
  1966: (217, 432, "103285b14e674e17d8194884278271407112bc91090dc69ef3f02833243453b7"),
  1967: (276, 550, "87a130d20971adcdab406a10a08b0b7f043afaaec40764513e9c122bacb082b8"),
}
TERMS = ("shirt", "chemise", "camis", "sleeve", "pocket", "tissu", "cotton",
         "textile", "watanab", "takej", "takez", "okayama", "yakage", "japan",
         "japon", "lance", "javel", "spear", "sonia", "orwell", "7-july",
         "5-july", "5.7.65", "5.vii.65", "5-7-65", "5/7/65", "27-july", "7.7.65", "27.7.65")
# A boundary is essential: bare PP.65 would match EVERY OPP.65 identifier.
REF = re.compile(r"\b(OPP\.\d{2}|Z\.XXV|PP\.65):(\d+)\b")


def read_year(folder, year):
    npages, count, digest = EDITIONS[year]
    data = (folder / f"opp-{year}.pdf").read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"Different PDF for {year}. Check the archive date.")
    pdf = PdfReader(io.BytesIO(data))
    if len(pdf.pages) != npages:
        raise ValueError(year)
    hits = {t: [] for t in TERMS}
    rows = []
    for n, page in enumerate(pdf.pages, 1):
        s = unicodedata.normalize("NFKC", page.extract_text()).replace("\u00ad", "")
        norm = re.sub(r"\s+", "", s.casefold())
        for term in TERMS:
            if re.search((r"(?<!\d)" if term[0].isdigit() else "") + re.escape(term), norm):
                hits[term].append(n)
        slots = 0
        for line in s.splitlines():
            tokens = REF.findall(line)
            if not tokens:
                continue
            prefix, number = tokens[0]
            if prefix != f"OPP.{year % 100}" or len(dict(tokens)) != len(tokens):
                raise ValueError(f"Check cross-reference on {year} p. {n}")
            slots += 1
            refs = dict(tokens[1:])
            rows.append((year, n, slots, f"{prefix}:{number}",
                         refs.get("Z.XXV", ""), refs.get("PP.65", "")))
        if slots != (0 if n == 1 else 1 if year == 1965 and n == 214 else 2):
            raise ValueError((year, n, slots))
    if len(rows) != count or len(set(r[3] for r in rows)) != count:
        raise ValueError(f"ID count for {year}")
    return rows, [(year, k, len(v), " ".join(map(str, v))) for k, v in hits.items()]


def write(path, header, rows):
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(header.split())
        writer.writerows(rows)


def main(folder, out):
    rows, terms = [], []
    for year in EDITIONS:
        subset, results = read_year(folder, year)
        rows.extend(subset)
        terms.extend(results)
        print(year, len(subset), "Z.XXV", sum(bool(r[4]) for r in subset),
              "PP.65", sum(bool(r[5]) for r in subset))
    for column, last in ((4, 370), (5, 199)):
        if sorted(int(r[column]) for r in rows if r[column]) != list(range(1, last+1)):
            raise ValueError("Gap or duplicate in reference series")
    out.mkdir(parents=True, exist_ok=True)
    write(out / "crosswalk.csv", "opp_year pdf_page position opp_id Z.XXV PP.65",
          [r for r in rows if r[4] or r[5]])
    write(out / "search.csv", "opp_year substring pages_hit pdf_pages", terms)
    write(out / "opp-1965.csv", "pdf_page position_on_page catalogue_id",
          [r[1:4] for r in rows if r[0] == 1965])


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
