"""Verify the 25 July 2024 edition of the 1965 On-line Picasso Project catalogue.

Use Python 3.10+ and pypdf (tested with 6.21.4).
Read a PDF from stdin or a named file. No images or source text are exported.
Print a CSV of page positions and record identifiers to stdout.
Print file identity, validation counts and selected word searches to stderr.
"""
import csv
import hashlib
import io
from pathlib import Path
import re
import sys
from unicodedata import normalize

from pypdf import PdfReader

SHA256 = "ce4339b31b864e4cf1a75702ae6114f9094a8c5a7d145deda93937a2b6cae409"
ID = re.compile(r"\bOPP\.65:\d+\b")
TERMS = (
    "shirt", "chemise", "camis", "pocket", "garment", "sleeve", "cloth",
    "fabric", "textile", "coton", "cotton", "tissu", "soie", "vêtement",
    "watanab", "watanav", "watanabe", "takej", "takez", "yakage", "okayama",
    "japon", "japan", "lance", "spear", "javel", "july", "5-july", "5.7.65", "5.vii.65", "5-7-65", "5/7/65", "27-july", "27juillet",
    "27.7.65", "27.vii.65", "27-7-65", "27/7/65",
)


def inspect(source):
    digest = hashlib.sha256(source).hexdigest()
    print("SHA-256", digest, file=sys.stderr)
    if digest != SHA256:
        raise SystemExit("Different file. This check is specific to the 25 July 2024 PDF.")
    reader = PdfReader(io.BytesIO(source))
    pages = []
    rows = []
    for i, page in enumerate(reader.pages, 1):
        text = normalize("NFKC", page.extract_text()).replace("\u00ad", "")
        pages.append(re.sub(r"\s+", "", text.casefold()))
        ids = ID.findall(text)
        expected_count = 0 if i == 1 else (1 if i == 214 else 2)
        if len(ids) != expected_count:
            raise SystemExit(f"Unexpected identifier count on page {i}")
        for position, code in enumerate(ids, 1):
            rows.append((i, position, code))

    if (len(pages) != 214 or len(rows) != 425
            or sorted(row[2] for row in rows) != [f"OPP.65:{i:03}" for i in range(1, 426)]):
        raise SystemExit("Unexpected page count, missing record or duplicate record.")
    print(f"{len(pages)} pages, {len(rows)} records, all 425 IDs present once", file=sys.stderr)
    for term in TERMS:
        hits = [str(i) for i, page in enumerate(pages, 1) if re.search((r"(?<!\d)" if term[0].isdigit() else "") + re.escape(term), page)]
        print(f"{term}: {len(hits)} page(s)", ", ".join(hits), file=sys.stderr)
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(("pdf_page", "position_on_page", "catalogue_id"))
    writer.writerows(rows)


if __name__ == "__main__":
    inspect(Path(sys.argv[1]).read_bytes() if len(sys.argv) == 2 else sys.stdin.buffer.read())
