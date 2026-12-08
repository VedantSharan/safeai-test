"""Check whether a plain-text reference supports each claim in an AI answer."""

import argparse
import re
from dataclasses import dataclass
from pathlib import Path


STATEMENT_BOUNDARY = re.compile(r"(?<=[.!?])\s+|;\s*|\n+")
LIST_MARKER = re.compile(r"^\s*(?:[-*•]|\d+[.)])\s+")
CLAUSE_JOIN = re.compile(r",?\s+(?:and|but)\s+", re.IGNORECASE)
CLAUSE_PREDICATE = re.compile(
    r"^.+?\s+(?:am|is|are|was|were|has|have|can|cannot|could|may|must|"
    r"will|costs?|covers?|ships?|includes?|applies|apply)\b",
    re.IGNORECASE,
)
CONDITION = re.compile(r"\b(?:if|unless|when|except|provided that|as long as)\b", re.IGNORECASE)

# Full matches keep qualifiers and reject extra clauses or negated permissions.
RETURN_DEADLINE_PATTERNS = tuple(
    re.compile(pattern)
    for pattern in (
        r"(?P<items>.+?) can be returned within (?P<days>[0-9]+) days?",
        r"you can return (?P<items>.+?) within (?P<days>[0-9]+) days?",
        r"you have (?P<days>[0-9]+) days? to return (?P<items>.+)",
    )
)


@dataclass(frozen=True)
class Verdict:
    claim: str
    evidence: str | None

    @property
    def supported(self) -> bool:
        return self.evidence is not None


def normalize(text: str) -> str:
    return " ".join(text.casefold().split()).rstrip(".!?").rstrip()


def statements(text: str) -> list[str]:
    lines = (LIST_MARKER.sub("", line) for line in text.splitlines())
    result = []
    for part in STATEMENT_BOUNDARY.split("\n".join(lines)):
        statement = part.strip()
        if statement.endswith("?") or not normalize(statement):
            continue
        clauses = CLAUSE_JOIN.split(statement)
        if not CONDITION.search(statement) and all(CLAUSE_PREDICATE.match(clause) for clause in clauses):
            result.extend(clauses)
        else:
            result.append(statement)
    return result


def return_deadline(statement: str) -> tuple[str, str] | None:
    for pattern in RETURN_DEADLINE_PATTERNS:
        match = pattern.fullmatch(statement)
        if match:
            days = match["days"].lstrip("0") or "0"
            return match["items"], days
    return None


def check_answer(reference: str, answer: str) -> list[Verdict]:
    """Return claim verdicts in answer order, with matching reference text when found."""
    exact_matches = {}
    deadline_matches = {}
    for statement in statements(reference):
        normalized = normalize(statement)
        exact_matches.setdefault(normalized, statement)
        deadline = return_deadline(normalized)
        if deadline is not None:
            deadline_matches.setdefault(deadline, statement)

    verdicts = []
    for claim in statements(answer):
        normalized = normalize(claim)
        evidence = exact_matches.get(normalized)
        if evidence is None:
            evidence = deadline_matches.get(return_deadline(normalized))
        verdicts.append(Verdict(claim, evidence))
    return verdicts


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path, help="Path to a UTF-8 policy text file")
    parser.add_argument("answer", help="AI answer as a quoted string")
    args = parser.parse_args()

    try:
        reference = args.reference.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as error:
        parser.error(f"could not read the reference file: {error}")
    if not statements(reference):
        parser.error("the reference file must contain at least one statement")

    verdicts = check_answer(reference, args.answer)
    if not verdicts:
        parser.error("the answer must contain at least one claim")
    for verdict in verdicts:
        label = "SUPPORTED" if verdict.supported else "UNSUPPORTED"
        print(f"{label}\t{verdict.claim}")
        if verdict.evidence is not None:
            print(f"  Evidence: {verdict.evidence}")


if __name__ == "__main__":
    main()
