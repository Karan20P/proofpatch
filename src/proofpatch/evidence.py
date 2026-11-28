from collections import Counter

from .bundle import CITATION
from .models import Bundle, Claim, Finding


class SourceTools:
    def __init__(self, bundle: Bundle):
        self.bundle = bundle
        self.read_lines: dict[str, set[int]] = {}

    def list_sources(self) -> dict:
        return {key: {"title": source.entry.title, "available": source.text is not None,
                      "line_count": len(source.lines), "synthetic": source.entry.synthetic}
                for key, source in self.bundle.sources.items()}

    def read(self, source_id: str, start_line: int, end_line: int) -> dict:
        if type(start_line) is not int or type(end_line) is not int:
            raise ValueError("Line bounds must be integers")
        source = self.bundle.sources.get(source_id)
        if source is None or source.text is None:
            return {"source_id": source_id, "available": False, "error": "Source unavailable"}
        if start_line < 1 or end_line < start_line or end_line > len(source.lines) or end_line - start_line >= 120:
            raise ValueError("Invalid line range; read at most 120 existing lines")
        self.read_lines.setdefault(source_id, set()).update(range(start_line, end_line + 1))
        return {"source_id": source_id, "available": True, "lines": [
            {"line": i, "text": source.lines[i - 1]} for i in range(start_line, end_line + 1)]}


def validate_finding(finding: Finding, claim: Claim, tools: SourceTools) -> Finding:
    if finding.claim_id != claim.id:
        raise ValueError("Unknown claim ID")
    if finding.status in {"supported", "overstated", "contradicted"} and not finding.evidence:
        raise ValueError("An evidence assessment requires evidence")
    for span in finding.evidence:
        source = tools.bundle.sources.get(span.source_id)
        if span.source_id not in claim.citations or source is None or source.text is None:
            raise ValueError("Evidence must reference an available cited source")
        if span.end_line < span.start_line or span.end_line > len(source.lines):
            raise ValueError("Evidence line range is invalid")
        needed = set(range(span.start_line, span.end_line + 1))
        if not needed.issubset(tools.read_lines.get(span.source_id, set())):
            raise ValueError("Evidence lines must have been read")
        passage = "\n".join(source.lines[span.start_line - 1:span.end_line])
        if not span.quote.strip() or span.quote not in passage:
            raise ValueError("Quotation does not match source lines")
    if finding.replacement is not None:
        if claim.ambiguous:
            raise ValueError("Ambiguous claim boundaries cannot be patched")
        if finding.status not in {"overstated", "contradicted"} or not finding.evidence:
            raise ValueError("Only evidenced overstatements/contradictions can be revised")
        if not finding.replacement.strip() or "\n" in finding.replacement or "\r" in finding.replacement:
            raise ValueError("Replacement must be a single nonempty sentence")
        if Counter(CITATION.findall(finding.replacement)) != Counter(CITATION.findall(claim.text)):
            raise ValueError("Replacement must preserve citation identifiers")
    # Never trust a model-supplied verification flag.
    return finding.model_copy(update={"verified": False})
