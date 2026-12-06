from __future__ import annotations

from typing import Literal, cast

FieldCase = Literal[
    "snake_case",
    "SNAKE_CASE_UPPER",
    "kebab-case",
    "KEBAB-CASE-UPPER",
    "camelCase",
    "PascalCase",
    "words_lower",
    "words_sentence",
    "words_title",
    "words_upper",
]

FIELD_CASE_GROUPS: tuple[tuple[FieldCase, ...], ...] = (
    ("snake_case", "SNAKE_CASE_UPPER"),
    ("kebab-case", "KEBAB-CASE-UPPER"),
    ("camelCase", "PascalCase"),
    ("words_lower", "words_sentence", "words_title", "words_upper"),
)

FIELD_CASE_ORDER: tuple[FieldCase, ...] = tuple(style for group in FIELD_CASE_GROUPS for style in group)

FIELD_CASE_LABELS: dict[FieldCase, str] = {
    "snake_case": "snake_case",
    "SNAKE_CASE_UPPER": "SNAKE_CASE_UPPER",
    "kebab-case": "kebab-case",
    "KEBAB-CASE-UPPER": "KEBAB-CASE-UPPER",
    "camelCase": "camelCase",
    "PascalCase": "PascalCase",
    "words_lower": "lowercase words",
    "words_sentence": "Sentence case",
    "words_title": "Title Case",
    "words_upper": "UPPERCASE WORDS",
}

_STANDARD_SEPARATORS = frozenset({"_", "-"})

_WORD_STYLES: frozenset[FieldCase] = frozenset({"words_lower", "words_sentence", "words_title", "words_upper"})


def _is_hard_separator(char: str, *, spaces_as_boundaries: bool) -> bool:
    if spaces_as_boundaries and char.isspace():
        return False
    return not char.isalpha() and not char.isdigit() and char not in _STANDARD_SEPARATORS


def _is_word_boundary(char: str, *, spaces_as_boundaries: bool) -> bool:
    return char in _STANDARD_SEPARATORS or (spaces_as_boundaries and char.isspace())


def _split_standard_parts(text: str, *, spaces_as_boundaries: bool) -> list[str]:
    parts: list[str] = []
    current: list[str] = []
    for char in text:
        if _is_word_boundary(char, spaces_as_boundaries=spaces_as_boundaries):
            if current:
                parts.append("".join(current))
                current.clear()
            continue
        current.append(char)
    if current:
        parts.append("".join(current))
    return parts


def _split_cased_word(part: str) -> list[str]:
    if not part:
        return []

    words: list[str] = []
    start = 0
    for index in range(1, len(part)):
        prev = part[index - 1]
        char = part[index]
        next_char = part[index + 1] if index + 1 < len(part) else ""
        if not char.isalpha() or not char.isupper():
            continue
        if prev.isalpha() and prev.islower():
            words.append(part[start:index])
            start = index
            continue
        if prev.isdigit() and any(ch.isalpha() for ch in part[start:index]):
            words.append(part[start:index])
            start = index
            continue
        if prev.isalpha() and prev.isupper() and next_char.isalpha() and next_char.islower():
            words.append(part[start:index])
            start = index
    words.append(part[start:])
    return words


def _segment_words(text: str, *, spaces_as_boundaries: bool) -> list[str]:
    words: list[str] = []
    for part in _split_standard_parts(text, spaces_as_boundaries=spaces_as_boundaries):
        for word in _split_cased_word(part):
            if word:
                words.append(word.lower())
    return words


def _tokenize(name: str, *, spaces_as_boundaries: bool) -> list[tuple[str, str | list[str]]]:
    tokens: list[tuple[str, str | list[str]]] = []
    segment_chars: list[str] = []
    separator_chars: list[str] = []

    def flush_segment() -> None:
        nonlocal segment_chars
        if not segment_chars:
            return
        words = _segment_words("".join(segment_chars), spaces_as_boundaries=spaces_as_boundaries)
        if words:
            tokens.append(("segment", words))
        segment_chars = []

    def flush_separator() -> None:
        nonlocal separator_chars
        if not separator_chars:
            return
        tokens.append(("separator", "".join(separator_chars)))
        separator_chars = []

    for char in name.strip():
        if _is_hard_separator(char, spaces_as_boundaries=spaces_as_boundaries):
            flush_segment()
            separator_chars.append(char)
            continue
        flush_separator()
        segment_chars.append(char)

    flush_segment()
    flush_separator()
    return tokens


def _render_segment(words: list[str], target: FieldCase, *, first_segment: bool = True) -> str:
    if target == "snake_case":
        return "_".join(words)
    if target == "SNAKE_CASE_UPPER":
        return "_".join(words).upper()
    if target == "kebab-case":
        return "-".join(words)
    if target == "KEBAB-CASE-UPPER":
        return "-".join(words).upper()
    if target == "camelCase":
        head, *tail = words
        return head + "".join(word.capitalize() for word in tail)
    if target == "PascalCase":
        return "".join(word.capitalize() for word in words)
    if target == "words_lower":
        return " ".join(words)
    if target == "words_upper":
        return " ".join(words).upper()
    if target == "words_title":
        return " ".join(word.capitalize() for word in words)
    if target == "words_sentence":
        if first_segment and words:
            head, *tail = words
            return " ".join([head.capitalize(), *tail])
        return " ".join(words)
    return "".join(word.capitalize() for word in words)


def convert_field_name(name: str, target: FieldCase) -> str:
    tokens = _tokenize(name, spaces_as_boundaries=target not in _WORD_STYLES)
    if not any(kind == "segment" for kind, _ in tokens):
        return name

    converted: list[str] = []
    segment_index = 0
    for kind, value in tokens:
        if kind == "separator":
            converted.append(cast(str, value))
            continue
        converted.append(_render_segment(cast(list[str], value), target, first_segment=segment_index == 0))
        segment_index += 1
    return "".join(converted)


def _tokenized_words(name: str, *, spaces_as_boundaries: bool) -> list[str]:
    words: list[str] = []
    for kind, value in _tokenize(name, spaces_as_boundaries=spaces_as_boundaries):
        if kind == "segment":
            words.extend(cast(list[str], value))
    return words


def conversion_is_lossy(name: str, target: FieldCase) -> bool:
    """Return True when the converted name no longer tokenizes to the same words."""
    converted = convert_field_name(name, target)
    spaces_as_boundaries = target not in _WORD_STYLES
    return _tokenized_words(name, spaces_as_boundaries=spaces_as_boundaries) != _tokenized_words(
        converted, spaces_as_boundaries=spaces_as_boundaries
    )
