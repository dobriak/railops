"""Step 1: cut the documents into chunks a search engine can return.

    uv run chunk.py                    # by section  -> out/sections.jsonl
    uv run chunk.py --strategy fixed   # every 200 words -> out/fixed.jsonl
"""

import argparse
import json
import re
import statistics
import xml.etree.ElementTree as ET
from collections import Counter

import pypdfium2 as pdfium

from common import CORPUS, OUT, die

PARTS = ("215", "231", "232")
MANUAL_2026 = "Motive_Power_and_Equipment_Compliance_Manual_2026.pdf"
MANUAL_2013 = "MPEComplianceManual2013.pdf"
MAX_WORDS = 220

SKIP = {"HEAD", "CITA", "AUTH", "SOURCE", "SECAUTH", "img"}
BLOCKS = {"P", "FP", "FP-1", "FP-2", "FP1-2", "TR", "HD1", "HD2"}


def squash(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def paragraphs(node):
    """Yield the text blocks of a section. A table row becomes 'cell | cell'."""
    for child in node:
        if child.tag in SKIP:
            continue
        if child.tag == "TR":
            text = " | ".join(squash("".join(c.itertext())) for c in child)
        elif any(d.tag in BLOCKS for d in child.iter() if d is not child):
            yield from paragraphs(child)
            continue
        else:
            text = squash("".join(child.itertext()))
        if text.strip(" |"):
            yield text


def pack(blocks):
    """Group blocks into chunks of up to MAX_WORDS, never cutting a block in two.

    When a list is split, its opening line ("A railroad may not place or continue
    in service a car, if-") is repeated. Without it, "(d) has a crack" is no rule.
    """
    blocks = list(blocks)
    intro = blocks[0] if blocks and blocks[0].endswith(("—", ":", "-")) else ""
    group, words = [], 0
    for block in blocks:
        n = len(block.split())
        if group and words + n > MAX_WORDS:
            yield "\n".join(group)
            group = [intro] if intro else []
            words = len(intro.split())
        group.append(block)
        words += n
    if group:
        yield "\n".join(group)


def regulation():
    """Yield (section, heading, paragraphs) for each section of the CFR parts."""
    for part in PARTS:
        path = CORPUS / f"cfr-49-{part}.xml"
        if not path.exists():
            die(f"{path} is missing. Run 00-setup/fetch_documents.py first.")
        for node in ET.parse(path).iter():
            if node.tag in ("DIV8", "DIV9"):
                blocks = list(paragraphs(node))
                if blocks:
                    yield node.get("N"), squash("".join(node.find("HEAD").itertext())), blocks


CHAPTERS = {"4": "215", "11": "232"}  # manual chapter -> CFR part it explains
HEADING = re.compile(r"^§+ ?((?:215|232)\.\d+) +([A-Z][^.]*?)\.?$")
OTHER_HEADING = re.compile(r"^§+ ?\d{3}\.\d+[a-z]? +[A-Z]")
GUIDANCE = re.compile(r"^(Information|Guidance|Inspection Guidance|Background)$")
FOOTER = re.compile(r"Motive Power and Equipment Compliance Manual|Federal Railroad Administration$")
PAGE = re.compile(r"^(\d+) ?[–-] ?\d+$")


def manual(name: str, only: str = ""):
    """Yield (section, heading, page, text) for FRA's guidance on each section.

    Chapter 4 reprints each rule and then explains it under "Information". We keep
    only the explanation: the regulation is the better source for the rule itself.
    Chapter 11 is explanation throughout. PDFs rarely follow one layout.
    """
    path = CORPUS / name
    if not path.exists():
        die(f"{path} is missing. Run 00-setup/fetch_documents.py first.")
    section, heading, start_page, lines, keep = "", "", 0, [], False

    def flush():
        text = squash(" ".join(lines))
        lines.clear()
        if len(text.split()) >= 25 and section.startswith(only):
            yield section, heading, start_page, text

    pdf = pdfium.PdfDocument(path)
    for number in range(len(pdf)):
        text = pdf[number].get_textpage().get_text_range().replace("\ufffe", "-")
        page_lines = [squash(FOOTER.sub("", squash(line))) for line in text.splitlines()]
        chapter = next((m[1] for line in page_lines if (m := PAGE.match(line))), None)
        if chapter not in CHAPTERS:
            yield from flush()
            section, keep = "", False
            continue
        for line in page_lines:
            if not line or PAGE.match(line):
                continue
            if m := HEADING.match(line):
                yield from flush()
                section, heading, keep = m[1], f"§ {m[1]} {m[2]}", m[1].startswith("232")
            elif OTHER_HEADING.match(line):
                yield from flush()
                section, keep = "", False
            elif section and GUIDANCE.match(line):
                yield from flush()
                keep = True
            elif keep and section:
                if not lines:
                    start_page = number + 1
                lines.append(line)
                # Close a chunk at the end of a sentence once it is long enough.
                if sum(len(x.split()) for x in lines) > MAX_WORDS * 0.8 and line.endswith((".", ";")):
                    yield from flush()
    yield from flush()


def by_section():
    for section, heading, blocks in regulation():
        citation = f"49 CFR § {section}" if section[0].isdigit() else f"49 CFR Part {section[-3:]}, {section[:10]}"
        for text in pack(blocks):
            yield dict(source="regulation", edition="2026", current=True, section=section,
                       heading=heading, citation=citation, text=text)
    for name, edition, only in ((MANUAL_2026, "2026", ""), (MANUAL_2013, "2013", "232.2")):
        for section, heading, page, text in manual(name, only):
            yield dict(source="manual", edition=edition, current=edition == "2026", section=section, heading=heading,
                       citation=f"FRA MP&E Manual {edition}, PDF p. {page} (on § {section})", text=text)


def fixed_size(size: int = 200):
    """The naive way: join everything and cut every `size` words."""
    words = []  # (word, section it came from)
    for section, heading, blocks in regulation():
        words += [(w, section) for w in f"{heading} {' '.join(blocks)}".split()]
    for section, heading, _, text in manual(MANUAL_2026):
        words += [(w, section) for w in text.split()]
    for i in range(0, len(words), size):
        piece = words[i:i + size]
        # Credit the chunk to the section that fills most of it.
        section = Counter(s for _, s in piece).most_common(1)[0][0]
        yield dict(source="mixed", edition="2026", current=True, section=section, heading="",
                   citation=f"words {i}-{i + len(piece)} (mostly § {section})", text=" ".join(w for w, _ in piece))


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--strategy", choices=("sections", "fixed"), default="sections")
    p.add_argument("--show", metavar="SECTION", help="print the chunks of one section, such as 215.103")
    a = p.parse_args()

    chunks = list(by_section() if a.strategy == "sections" else fixed_size())
    OUT.mkdir(exist_ok=True)
    path = OUT / f"{a.strategy}.jsonl"
    path.write_text("".join(json.dumps(c, ensure_ascii=False) + "\n" for c in chunks), encoding="utf-8")

    if a.show:
        for c in (c for c in chunks if c["section"] == a.show):
            print(f"--- {c['citation']}\n{c['heading']}\n{c['text']}\n")
    sizes = [len(c["text"].split()) for c in chunks]
    print(f"{len(chunks)} chunks -> {path.relative_to(OUT.parent)}   words per chunk: "
          f"median {statistics.median(sizes):.0f}, largest {max(sizes)}")
    for (source, edition), n in Counter((c["source"], c["edition"]) for c in chunks).items():
        print(f"  {source} {edition}: {n}")


if __name__ == "__main__":
    main()
