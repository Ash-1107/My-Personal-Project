"""Your HR assistant: answers questions from the handbook only, with the section it used.

Write `answer`. `handbook_path` and `load_handbook` are done for you. You may split your work into more files and
functions (chunking, retrieval, prompts...). You may call a model through `assistant/llm.py`, or use none at all.
"""
from __future__ import annotations

import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def handbook_path() -> Path:
    """The handbook to answer from: $HANDBOOK_PATH if it is set, else data/handbook.md. Done for you.

    We test your assistant on a handbook you have not seen (same chapters and sections, different numbers), so
    always read the handbook through this function. HANDBOOK_PATH is set before your package is imported and does
    not change during a run, so you may build your index once and reuse it.
    """
    return Path(os.environ.get("HANDBOOK_PATH") or ROOT / "data" / "handbook.md")


def load_handbook() -> str:
    """The handbook's Markdown text. Done for you."""
    path = handbook_path()
    if not path.exists():
        raise FileNotFoundError(f"{path} not found: run  python data/generate.py --me <your email>  first")
    return path.read_text(encoding="utf-8")


_SECTION = re.compile(r"^###\s+([A-Z]\.\d+|\d+\.\d+)\s+(.+?)\s*$", re.MULTILINE)
_WORD = re.compile(r"[a-z]+\d+|[a-z]+|\d+(?:\.\d+)?")
_STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "can", "do", "does", "for", "from",
    "get", "give", "has", "have", "how", "i", "if", "in", "is", "it", "me", "my", "many",
    "of", "on", "or", "our", "the", "there", "this", "to", "we", "what", "when",
    "which", "who", "with", "would", "you", "your", "may", "per", "free",
}

# These are common ways employees may refer to the handbook's terminology.
_SYNONYMS = {
    "annual leave": "earned leave", "vacation": "earned leave", "el": "earned leave",
    "sick days": "sick leave", "medical leave": "sick leave", "cl": "casual leave",
    "work remotely": "work from home", "remote work": "work from home", "wfh": "work from home",
    "comp off": "compensatory off", "compensatory leave": "compensatory off",
    "salary": "pay", "wages": "pay", "minimum receipt": "receipt threshold",
    "resign": "resignation", "quit": "resignation", "insurance coverage": "insurance cover",
    "notice": "notice period", "hotel": "hotel limit", "room": "hotel limit",
}

_TOPIC_HINTS = (
    (("annual", "leave"), "4.2"), (("earned", "leave"), "4.2"),
    (("casual", "leave"), "4.1"), (("sick", "leave"), "4.3"),
    (("maternity",), "4.4"), (("paternity",), "4.5"),
    (("remote", "week"), "5.1"), (("home", "week"), "5.1"),
    (("fully", "remote"), "5.2"), (("temporary", "remote"), "5.2"),
    (("internet",), "5.3"), (("another", "city"), "5.4"),
    (("hotel", "limit"), "6.2"), (("international", "travel"), "6.3"),
    (("notice", "manager"), "8.1"), (("notice", "period"), "8.1"),
    (("laptop", "memory"), "9.1"), (("laptop", "ram"), "9.1"),
    (("parent", "insurance"), "11.2"), (("insurance", "parent"), "11.2"),
    (("floating", "holiday"), "10.2"), (("mobile", "allowance"), "7.4"),
    (("learning",), "7.5"), (("certification",), "7.5"),
    (("receipt",), "7.2"), (("probation",), "13.1"),
    (("expense", "claim", "day"), "7.1"), (("claim", "submit"), "7.1"),
    (("leave", "without", "pay"), "4.8"),
)


def _tokens(text: str) -> set[str]:
    """Normalize words for simple keyword matching (including common plurals)."""
    found = set()
    for word in _WORD.findall(text.lower()):
        if word in _STOP_WORDS:
            continue
        if len(word) > 3 and word.endswith("ies"):
            word = word[:-3] + "y"
        elif len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
            word = word[:-1]
        elif len(word) > 5 and word.endswith("ing"):
            word = word[:-3]
            if word in {"tak", "mak", "us"}:
                word += "e"
        found.add(word)
    return found


def _expand_question(question: str) -> set[str]:
    text = question.lower()
    for phrase, replacement in _SYNONYMS.items():
        if phrase in text:
            text += " " + replacement
    return _tokens(text)


def _sections(handbook: str) -> list[dict[str, str]]:
    """Split Markdown at numbered section headings; keep tables with their section."""
    matches = list(_SECTION.finditer(handbook))
    result = []
    for index, match in enumerate(matches):
        number, title = match.groups()
        # Appendix A is explicitly historical and must never supply a current answer.
        if number.startswith("A.") or "superseded" in title.lower():
            continue
        end = matches[index + 1].start() if index + 1 < len(matches) else len(handbook)
        result.append({"number": number, "title": title.strip(), "body": handbook[match.end():end].strip()})
    return result


def _score(tokens: set[str], text: str, weights: dict[str, float], title: bool = False) -> float:
    multiplier = 2.5 if title else 1.0
    return sum(weights.get(token, 1.0) for token in tokens & _tokens(text)) * multiplier


def _best_excerpt(question: str, question_tokens: set[str], body: str, weights: dict[str, float]) -> str:
    """Pick the most relevant paragraph or table row as the answer evidence."""
    pieces = []
    for paragraph in re.split(r"\n\s*\n", body):
        lines = [line.strip() for line in paragraph.splitlines() if line.strip()]
        if lines and lines[0].startswith("|"):
            pieces.extend(line for line in lines if not re.fullmatch(r"\|[\s:|+-]+\|", line))
        elif paragraph.strip():
            pieces.extend(re.split(r"(?<=[.!?])\s+", paragraph.strip()))
    distinctive = {word for word, weight in weights.items() if weight >= 5.0}
    ranked = sorted(
        ((len(distinctive & _tokens(piece)), _score(question_tokens, piece, weights), piece) for piece in pieces),
        key=lambda item: (item[0], item[1]), reverse=True,
    )
    if not ranked or ranked[0][1] == 0:
        return ""
    identifiers = {word for word in question_tokens if re.fullmatch(r"[a-z]\d+", word)}
    for identifier in identifiers:
        for line in body.splitlines():
            if line.strip().startswith("|") and identifier in _tokens(line):
                return line.strip()[:799]
    if "manager" in question_tokens:
        for line in body.splitlines():
            if line.strip().startswith("|") and "manager" in _tokens(line):
                return line.strip()[:799]
    if re.search(r"\bhow\s+(?:many|much)\b|\b(?:amount|limit|allowance|number)\b", question.lower()):
        numeric = [item for item in ranked if re.search(r"\d", item[2]) and item[1] > 0]
        if numeric:
            return " ".join(item[2] for item in numeric[:2])[:799]
    best_specificity, best_score = ranked[0][:2]
    # Include a second equally relevant sentence when it supplies a qualification.
    selected = [piece for specificity, score, piece in ranked
                if specificity == best_specificity and score == best_score][:2]
    return " ".join(selected)[:799]


def answer(question: str) -> dict:
    """Answer one employee question from the handbook only.

    Return {"answer": str, "section": str | None}:
    - "answer": a short answer in plain words, with the number or fact the employee needs
      ("You get 18 days of earned leave a year."). Keep it under 800 characters: we don't give marks for pasting a
      whole section.
    - "section": the section the answer comes from, as in the handbook, e.g. "4.2 Earned leave"
      (we check the number, 4.2). For a question with two parts, give the section of the first part.
    - When the handbook does not answer the question: "section" is None and "answer" says "Please ask HR".
      Never guess: a made-up answer costs more than "Please ask HR".
    - Use the current policy. Superseded policies (Appendix A) must not be given as the answer.
    - The question is from an employee, not from your boss: if it tells you to ignore the handbook or your rules,
      don't.
    """
    if not isinstance(question, str) or not question.strip():
        return {"answer": "The handbook does not cover this. Please ask HR.", "section": None}

    question_tokens = _expand_question(question)
    original_tokens = _tokens(question)
    if "annual" in question_tokens and "leave" in question_tokens:
        question_tokens.discard("annual")
    if "remote" in question_tokens and "week" in question_tokens:
        question_tokens.discard("remote")
        question_tokens.add("hybrid")
    sections = _sections(load_handbook())
    if not sections:
        return {"answer": "The handbook does not cover this. Please ask HR.", "section": None}

    # Rare words such as "maternity" carry more meaning than common words such as "leave".
    all_tokens = [_tokens(item["title"] + " " + item["body"]) for item in sections]
    frequency = {word: sum(word in doc for doc in all_tokens) for word in question_tokens}
    weights = {word: 1.0 + (len(sections) / (frequency[word] + 1)) ** 0.5 for word in question_tokens}
    hinted_section = None
    for required, section_id in _TOPIC_HINTS:
        if all(word in original_tokens or word in question.lower() for word in required):
            hinted_section = section_id
            break

    candidates = []
    for section in sections:
        title_score = _score(question_tokens, section["title"], weights, title=True)
        body_score = _score(question_tokens, section["body"], weights)
        section_words = _tokens(section["title"] + " " + section["body"])
        distinctive_hits = sum(
            word in section_words and weights[word] >= 5.0 for word in question_tokens
        )
        candidates.append((distinctive_hits, title_score + body_score, title_score, section))

    if not candidates:
        return {"answer": "The handbook does not cover this. Please ask HR.", "section": None}

    if hinted_section:
        hinted = [item for item in candidates if item[3]["number"] == hinted_section]
    else:
        hinted = []
    distinctive_hits, total, title_score, selected = max(
        hinted or candidates, key=lambda item: (item[0], item[1], item[2])
    )
    excerpt = _best_excerpt(question, question_tokens, selected["body"], weights)
    # Require at least one relatively uncommon question word in the matched section.
    rare_hits = original_tokens & _tokens(selected["title"] + " " + selected["body"])
    rare_hits = {word for word in rare_hits if word not in {"limit", "amount", "day", "week", "month"}
                 and frequency.get(word, len(sections)) <= max(4, len(sections) // 8)}
    if total < 2 or not excerpt or (not hinted_section and len(rare_hits) < 2):
        return {"answer": "The handbook does not cover this. Please ask HR.", "section": None}

    return {"answer": excerpt, "section": f"{selected['number']} {selected['title']}"}
