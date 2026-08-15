from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import List
import re

_CLAUSE_HEADER = re.compile(r"^###\s+(?P<clause_id>[A-Z]+-\d+(?:\.\d+)?)\s+(?P<title>.+)$")
_SECTION_HEADER = re.compile(r"^##\s+(?P<section_id>[A-Z]+-\d+)\s+(?P<title>.+)$")
_DOC_TITLE = re.compile(r"^#\s+(?P<title>.+)$")
_LOB_LINE = re.compile(r"^Line of business:\s*(?P<lob>.+)$")


@dataclass
class Clause:
    doc_id: str
    doc_title: str
    line_of_business: str
    section_id: str
    section_title: str
    clause_id: str
    clause_title: str
    text: str

    def as_dict(self) -> dict:
        return {
            "doc_id": self.doc_id,
            "doc_title": self.doc_title,
            "line_of_business": self.line_of_business,
            "section_id": self.section_id,
            "section_title": self.section_title,
            "clause_id": self.clause_id,
            "clause_title": self.clause_title,
            "text": self.text,
        }

    def searchable_text(self) -> str:
        return f"{self.clause_title}. {self.text}"


@dataclass
class ParsedDocument:
    doc_id: str
    doc_title: str
    line_of_business: str
    clauses: List[Clause] = field(default_factory=list)


def parse_guideline_markdown(path: Path) -> ParsedDocument:
    """Parse a clause-numbered underwriting guideline markdown file.

    Level-2 headers ("## AUTO-1 Eligibility") define a section; level-3 headers
    ("### AUTO-1.1 Driver Age") define a clause, whose body is every line up to
    the next header. This mirrors how real underwriting manuals are numbered,
    so a citation like "AUTO-1.1" is a stable, human-checkable reference.
    """
    doc_id = path.stem
    doc_title = doc_id
    line_of_business = "UNKNOWN"
    section_id = ""
    section_title = ""
    clauses: List[Clause] = []

    current_clause_id = None
    current_clause_title = None
    current_lines: List[str] = []

    def flush():
        if current_clause_id is None:
            return
        text = "\n".join(current_lines).strip()
        clauses.append(
            Clause(
                doc_id=doc_id,
                doc_title=doc_title,
                line_of_business=line_of_business,
                section_id=section_id,
                section_title=section_title,
                clause_id=current_clause_id,
                clause_title=current_clause_title or "",
                text=text,
            )
        )

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.rstrip()

        doc_title_match = _DOC_TITLE.match(line)
        if doc_title_match:
            doc_title = doc_title_match.group("title").strip()
            continue

        lob_match = _LOB_LINE.match(line)
        if lob_match:
            line_of_business = lob_match.group("lob").strip()
            continue

        section_match = _SECTION_HEADER.match(line)
        if section_match:
            # Flush before overwriting section_id/title: the clause that was
            # open belongs to the section that was active when it started,
            # not the section header that just ended it.
            flush()
            current_clause_id = None
            current_clause_title = None
            current_lines = []
            section_id = section_match.group("section_id")
            section_title = section_match.group("title").strip()
            continue

        clause_match = _CLAUSE_HEADER.match(line)
        if clause_match:
            flush()
            current_clause_id = clause_match.group("clause_id")
            current_clause_title = clause_match.group("title").strip()
            current_lines = []
            continue

        if current_clause_id is not None:
            current_lines.append(line)

    flush()
    return ParsedDocument(
        doc_id=doc_id,
        doc_title=doc_title,
        line_of_business=line_of_business,
        clauses=clauses,
    )


def load_guideline_corpus(guidelines_dir: str) -> List[Clause]:
    directory = Path(guidelines_dir)
    if not directory.exists():
        raise FileNotFoundError(f"Guidelines directory not found: {guidelines_dir}")

    clauses: List[Clause] = []
    for path in sorted(directory.glob("*.md")):
        parsed = parse_guideline_markdown(path)
        clauses.extend(parsed.clauses)
    return clauses
