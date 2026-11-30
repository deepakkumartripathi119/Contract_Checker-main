"""A PDF of the result page the client is looking at. No model call.

The five count cards and the findings are drawn in the page colours.
The filter, download, delete, and Check another buttons are not included.
"""

from __future__ import annotations

_PAGE_W = 842
_PAGE_H = 595
_MARGIN = 28

_PAPER = (0.969, 0.965, 0.996)
_INK = (0.110, 0.090, 0.200)
_MUTED = (0.427, 0.404, 0.533)
_BODY = (0.235, 0.212, 0.345)
_LINE = (0.925, 0.910, 0.973)

_CARDS = (
    ("#", "Total", "total", (0.906, 0.914, 1.0), (0.216, 0.188, 0.639)),
    ("check", "Compliant", "matches_the_policy", (0.898, 0.973, 0.925), (0.082, 0.478, 0.227)),
    ("dash", "Not in the contract", "not_in_the_contract", (1.0, 0.957, 0.878), (0.706, 0.325, 0.035)),
    ("bang", "Review", "needs_a_person_to_review", (1.0, 0.941, 0.902), (0.761, 0.255, 0.047)),
    ("cross", "Non-compliant", "bad", (0.992, 0.910, 0.910), (0.706, 0.137, 0.094)),
)
_SYMBOL = {
    "ok": (0.090, 0.541, 0.290),
    "missing": (0.851, 0.467, 0.024),
    "review": (0.761, 0.255, 0.047),
    "bad": (0.851, 0.176, 0.125),
}
_LABEL = {
    "ok": (0.082, 0.478, 0.227),
    "missing": (0.706, 0.325, 0.035),
    "review": (0.761, 0.255, 0.047),
    "bad": (0.706, 0.137, 0.094),
}
_PALE = {
    "ok": (0.945, 0.980, 0.957),
    "missing": (1.0, 0.973, 0.937),
    "review": (1.0, 0.965, 0.941),
    "bad": (1.0, 0.961, 0.961),
}


def report_pdf(job: dict) -> bytes:
    import pymupdf

    result = job.get("result") or {}
    document = pymupdf.open()
    state = {"document": document, "page": None, "y": 0.0}
    _new_page(state)
    _draw_cards(state, result)
    _draw_meta(state, result, job)
    present = [item for item in result.get("present_clauses") or [] if isinstance(item, dict)]
    missing = [item for item in result.get("missing_clauses") or [] if isinstance(item, dict)]
    for item in present:
        _draw_finding(state, item)
    if missing:
        _draw_heading(state, "Missing from the contract")
        for item in missing:
            _draw_finding(state, item)
    data = document.tobytes()
    document.close()
    return data


def _new_page(state: dict) -> None:
    import pymupdf

    page = state["document"].new_page(width=_PAGE_W, height=_PAGE_H)
    page.draw_rect(pymupdf.Rect(0, 0, _PAGE_W, _PAGE_H), color=None, fill=_PAPER)
    state["page"] = page
    state["y"] = _MARGIN


def _room(state: dict, height: float) -> None:
    if state["y"] + height > _PAGE_H - _MARGIN:
        _new_page(state)


def _non_compliant(summary: dict) -> int:
    return (
        int(summary.get("does_not_match_the_policy") or 0)
        + int(summary.get("only_partly_in_the_contract") or 0)
        + int(summary.get("conflicts_with_the_policy") or 0)
    )


def _draw_cards(state: dict, result: dict) -> None:
    import pymupdf

    summary = result.get("summary") or {}
    inactive = result.get("missing_clause_check") == "not_run"
    gap = 8
    width = (_PAGE_W - (_MARGIN * 2) - gap * 4) / 5
    height = 58
    y = state["y"]
    page = state["page"]
    for index, (mark, label, key, fill, ink) in enumerate(_CARDS):
        if key == "bad":
            value = _non_compliant(summary)
        else:
            value = int(summary.get(key) or 0)
        x = _MARGIN + index * (width + gap)
        rect = pymupdf.Rect(x, y, x + width, y + height)
        opacity = 0.4 if inactive and key == "not_in_the_contract" else 1
        page.draw_rect(rect, color=None, fill=fill, fill_opacity=opacity, radius=0.12)
        circle = pymupdf.Point(x + 22, y + height / 2)
        page.draw_circle(circle, 12, color=None, fill=(1, 1, 1))
        _mark(page, circle, mark, ink)
        page.insert_text((x + 40, y + 26), str(value), fontsize=16, fontname="hebo", color=ink)
        page.insert_textbox(
            pymupdf.Rect(x + 40, y + 28, x + width - 8, y + height - 6),
            label,
            fontsize=8,
            fontname="helv",
            color=ink,
            align=0,
        )
    state["y"] = y + height + 14


def _mark(page, center, kind: str, color) -> None:
    x, y = center.x, center.y
    if kind == "check":
        page.draw_line((x - 5, y), (x - 1, y + 4), color=color, width=1.6)
        page.draw_line((x - 1, y + 4), (x + 6, y - 5), color=color, width=1.6)
    elif kind == "dash":
        page.draw_line((x - 5, y), (x + 5, y), color=color, width=1.6)
    elif kind == "cross":
        page.draw_line((x - 4, y - 4), (x + 4, y + 4), color=color, width=1.6)
        page.draw_line((x - 4, y + 4), (x + 4, y - 4), color=color, width=1.6)
    elif kind == "bang":
        page.insert_text((x - 2, y + 4), "!", fontsize=12, fontname="hebo", color=color)
    else:
        page.insert_text((x - 4, y + 4), "#", fontsize=11, fontname="hebo", color=color)


def _draw_meta(state: dict, result: dict, job: dict) -> None:
    bits = []
    if result.get("document_name"):
        bits.append("File: " + str(result["document_name"]))
    taken = _elapsed(job)
    if taken:
        bits.append("Time: " + taken)
    if not bits:
        return
    state["page"].insert_text(
        (_MARGIN, state["y"] + 11),
        "  ·  ".join(bits),
        fontsize=10,
        fontname="helv",
        color=_MUTED,
    )
    state["y"] += 22


def _draw_heading(state: dict, title: str) -> None:
    _room(state, 28)
    state["page"].insert_text((_MARGIN, state["y"] + 16), title, fontsize=13, fontname="hebo", color=_INK)
    state["y"] += 26


def _tone(label: str) -> str:
    if label == "Matches the policy":
        return "ok"
    if label in {"Not in the contract", "Only partly in the contract"}:
        return "missing"
    if label == "Needs a person to review":
        return "review"
    return "bad"


def _repeats_review(reason: str, review_reason: str) -> bool:
    if not review_reason or not reason:
        return False
    return (
        reason.startswith("The checked internal policy contains no applicable rule for this clause.")
        or reason.startswith("Internal policy evidence could not be retrieved or inspected.")
        or reason.startswith("Reranker confidence")
    )


def _contract_text(item: dict) -> str:
    raw = str(item.get("clause_text") or "").strip()
    if not raw:
        return ""
    title = str(item.get("clause_title") or "").strip()
    lines = raw.splitlines()
    first = lines[0].strip()
    while first and first[0].isdigit():
        rest = first.lstrip("0123456789.")
        if rest == first:
            break
        first = rest.strip()
        break
    if title and first.lower() == title.lower():
        return "\n".join(lines[1:]).strip()
    return raw


def _finding_blocks(item: dict) -> list[tuple[str, str]]:
    label = str(item.get("reader_label") or "Needs a person to review")
    blocks = [("title", str(item.get("clause_title") or item.get("clause_type") or "Clause")), ("label", label)]
    sentence = _contract_text(item)
    if sentence:
        blocks.append(("text", "Contract text: " + sentence))
    reason = item.get("reason") or ""
    review = item.get("review_reason") or ""
    if reason and not _repeats_review(str(reason), str(review)):
        blocks.append(("text", str(reason)))
    if item.get("needs_review") and review:
        blocks.append(("text", str(review)))
    if item.get("exact_contract_quote"):
        blocks.append(("pale", "Contract quote: " + str(item["exact_contract_quote"])))
    if item.get("exact_policy_quote"):
        blocks.append(("pale", "Policy quote: " + str(item["exact_policy_quote"])))
    for place in item.get("clauses_internal") or []:
        blocks.append(("pale", "Policy: " + str(place)))
    if item.get("suggested_revision"):
        blocks.append(("pale", "Suggested revision: " + str(item["suggested_revision"])))
    return blocks


def _wrap(text: str, width: int) -> list[str]:
    lines = []
    for paragraph in str(text).splitlines() or [""]:
        current = ""
        for word in paragraph.split():
            trial = word if not current else current + " " + word
            if len(trial) > width and current:
                lines.append(current)
                current = word
            else:
                current = trial
        lines.append(current)
    return lines or [""]


def _draw_finding(state: dict, item: dict) -> None:
    import pymupdf

    label = str(item.get("reader_label") or "Needs a person to review")
    tone = _tone(label)
    blocks = _finding_blocks(item)
    wrapped = []
    for kind, text in blocks:
        size = 12 if kind == "title" else 10
        width = 96 if kind == "title" else 108
        for line in _wrap(text, width):
            wrapped.append((kind, line, size))
    height = 8 + max(22, 6 + sum(16 if kind != "pale" else 22 for kind, _line, _size in wrapped))
    _room(state, height + 8)
    page = state["page"]
    top = state["y"]
    page.draw_line(
        pymupdf.Point(_MARGIN, top + height),
        pymupdf.Point(_PAGE_W - _MARGIN, top + height),
        color=_LINE,
        width=0.6,
    )
    center = pymupdf.Point(_MARGIN + 11, top + 16)
    page.draw_circle(center, 10, color=None, fill=_SYMBOL[tone])
    _mark(page, center, {"ok": "check", "missing": "dash", "review": "bang", "bad": "cross"}[tone], (1, 1, 1))
    y = top + 14
    for kind, line, size in wrapped:
        if kind == "pale":
            rect = pymupdf.Rect(_MARGIN + 30, y - 10, _PAGE_W - _MARGIN, y + 8)
            page.draw_rect(rect, color=None, fill=_PALE[tone], radius=0.08)
            page.insert_text((_MARGIN + 36, y), line, fontsize=size, fontname="helv", color=_BODY)
            y += 22
        else:
            color = _INK if kind == "title" else (_LABEL[tone] if kind == "label" else _BODY)
            font = "hebo" if kind in {"title", "label"} else "helv"
            page.insert_text((_MARGIN + 30, y), line, fontsize=size, fontname=font, color=color)
            y += 16
    state["y"] = top + height + 4


def _elapsed(job: dict) -> str:
    start = job.get("created_at") or ""
    end = job.get("updated_at") or ""
    if not start or not end:
        return ""
    from datetime import datetime

    try:
        began = datetime.fromisoformat(str(start).replace("Z", "+00:00"))
        finished = datetime.fromisoformat(str(end).replace("Z", "+00:00"))
    except ValueError:
        return ""
    seconds = max(0, int((finished - began).total_seconds()))
    return f"{seconds} seconds"
