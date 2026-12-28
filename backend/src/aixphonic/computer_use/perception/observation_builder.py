"""Compact Semantic DOM & Accessibility Tree parser for text-only & vision models."""
from html.parser import HTMLParser
from typing import Dict, List

from aixphonic.computer_use.contracts import Observation, SemanticElement
from security.protection.prompt_injection import inspect_untrusted_text


class _SemanticDOMParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.title = ""
        self._in_title = False
        self._current_btn_id: str | None = None
        self.elements: List[SemanticElement] = []
        self.text_chunks: List[str] = []
        self._counter = 0

    def handle_starttag(self, tag: str, attrs: List[tuple[str, str | None]]) -> None:
        attr_map = dict(attrs)
        if tag == "title":
            self._in_title = True
        if tag in {"button", "a", "input", "select", "textarea"}:
            self._counter += 1
            el_id = attr_map.get("id") or attr_map.get("name") or f"el_{self._counter}"
            role = attr_map.get("role") or (
                "button" if tag == "button"
                else "link" if tag == "a"
                else "textbox" if tag in {"input", "textarea"}
                else "combobox"
            )
            label = attr_map.get("aria-label") or attr_map.get("placeholder") or attr_map.get("name") or el_id
            val = attr_map.get("value") or ""
            self.elements.append(SemanticElement(element_id=el_id, role=role, label=label, tag=tag, value=val))
            if tag in {"button", "a"}:
                self._current_btn_id = el_id

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self._in_title = False
        if tag in {"button", "a"}:
            self._current_btn_id = None

    def handle_data(self, data: str) -> None:
        stripped = data.strip()
        if not stripped:
            return
        if self._in_title:
            self.title = stripped
        elif self._current_btn_id and self.elements:
            self.elements[-1].label = stripped
        self.text_chunks.append(stripped)


def build_semantic_observation(session_id: str, url: str, html: str) -> Observation:
    parser = _SemanticDOMParser()
    parser.feed(html or "")
    visible = " ".join(parser.text_chunks)[:3000]
    scan = inspect_untrusted_text(visible)
    return Observation(
        session_id=session_id,
        url=url,
        title=parser.title,
        elements=parser.elements,
        visible_text=visible if scan["safe"] else "[QUARANTINED_INJECTION_DETECTED]",
        untrusted_content=True,
        injection_flagged=not scan["safe"],
    )
