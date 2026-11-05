#!/usr/bin/env python3
"""Parse and hash optional symbol-level business-wiki evidence anchors."""

import hashlib
import json
import re
from pathlib import Path

EVIDENCE_REF_RE = re.compile(
    r"`(?P<path>[^`\n]+/[^`\n]+\.[A-Za-z0-9]+)" r"(?:#(?P<symbol>[^`\n]+))?`"
)


class EvidenceAnchorError(RuntimeError):
    pass


def parse_evidence_refs(text: str) -> list[dict[str, str | None]]:
    refs = []
    seen = set()
    for match in EVIDENCE_REF_RE.finditer(text):
        path = match.group("path")
        symbol = (match.group("symbol") or "").strip() or None
        key = (path, symbol)
        if key in seen:
            continue
        seen.add(key)
        refs.append({"path": path, "symbol": symbol})
    return refs


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def symbol_token(symbol: str) -> str:
    value = symbol.strip().removesuffix("()")
    if "#" in value:
        value = value.rsplit("#", 1)[1]
    if "::" in value:
        value = value.rsplit("::", 1)[1]
    if "(" in value:
        value = value.split("(", 1)[0]
    return value.strip()


def _line_offsets(text: str) -> list[int]:
    offsets = [0]
    for match in re.finditer(r"\n", text):
        offsets.append(match.end())
    return offsets


def _line_index(offsets: list[int], position: int) -> int:
    low = 0
    high = len(offsets)
    while low + 1 < high:
        middle = (low + high) // 2
        if offsets[middle] <= position:
            low = middle
        else:
            high = middle
    return low


def _declaration_candidates(text: str, token: str) -> list[int]:
    escaped = re.escape(token)
    patterns = (
        rf"\b(?:class|interface|enum|record)\s+{escaped}\b",
        (
            rf"^[ \t]*(?:(?:public|protected|private|static|final|abstract|"
            rf"synchronized|native|default|strictfp)\s+)*"
            rf"(?:<[^>\n]+>\s+)?"
            rf"(?!return\b|throw\b|new\b|assert\b)[A-Za-z_$][A-Za-z0-9_$<>, ?.\[\]]*\s+{escaped}\s*\("
        ),
        rf"^\s*(?:def|async\s+def|function)\s+{escaped}\b",
        rf"^\s*{escaped}\s*:",
    )
    positions = []
    for pattern in patterns:
        positions.extend(
            match.start() for match in re.finditer(pattern, text, flags=re.MULTILINE)
        )
    return sorted(set(positions))


def _balanced_block(text: str, start: int) -> str | None:
    brace = text.find("{", start)
    line_end = text.find("\n", start)
    if brace < 0 or (line_end >= 0 and brace > line_end + 400):
        return None
    depth = 0
    quote = None
    escaped = False
    for index in range(brace, len(text)):
        char = text[index]
        if quote:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == quote:
                quote = None
            continue
        if char in {'"', "'"}:
            quote = char
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return text[start : index + 1]
    return None


def extract_symbol_anchor(text: str, symbol: str) -> str:
    token = symbol_token(symbol)
    if not token:
        raise EvidenceAnchorError(f"无效符号锚点: {symbol!r}")
    candidates = _declaration_candidates(text, token)
    if not candidates:
        raise EvidenceAnchorError(f"未找到符号锚点: {symbol}")

    offsets = _line_offsets(text)
    candidate_lines = sorted(
        {_line_index(offsets, position) for position in candidates}
    )
    if len(candidate_lines) != 1:
        raise EvidenceAnchorError(
            f"符号锚点不唯一: {symbol}，匹配 {len(candidate_lines)} 处"
        )
    line_index = candidate_lines[0]
    start = offsets[line_index]
    block = _balanced_block(text, start)
    if block is None:
        lines = text.splitlines()
        end = min(len(lines), line_index + 3)
        block = "\n".join(lines[line_index:end])
    return "\n".join(line.rstrip() for line in block.strip().splitlines()) + "\n"


JAVA_TOKEN_VERSION = "java-lexical-v2"
JAVA_WHITESPACE = " \t\r\n\f"
JAVA_OPERATORS = tuple(
    sorted(
        {
            ">>>=",
            ">>=",
            "<<=",
            ">>>",
            "...",
            "::",
            "->",
            "==",
            "!=",
            "<=",
            ">=",
            "&&",
            "||",
            "++",
            "--",
            "<<",
            ">>",
            "+=",
            "-=",
            "*=",
            "/=",
            "&=",
            "|=",
            "^=",
            "%=",
            "(",
            ")",
            "{",
            "}",
            "[",
            "]",
            ";",
            ",",
            ".",
            "@",
            "=",
            ">",
            "<",
            "!",
            "~",
            "?",
            ":",
            "+",
            "-",
            "*",
            "/",
            "&",
            "|",
            "^",
            "%",
        },
        key=lambda token: (-len(token), token),
    )
)
JAVA_IDENTIFIER_RE = re.compile(r"[A-Za-z_$][A-Za-z0-9_$]*")
JAVA_NON_SEALED_RE = re.compile(r"non-sealed(?![A-Za-z0-9_$])")
# Keep adjacent numeric spelling together. This deliberately does not claim to
# validate Java numeric syntax; splitting a literal must never preserve tokens.
JAVA_NUMBER_RE = re.compile(r"(?:[0-9]|\.[0-9])(?:[A-Za-z0-9_.]|(?<=[eEpP])[+-])*")


def _java_lexemes(text: str) -> list[tuple[str, str]] | None:
    """Conservative lexical scan, not an AST or a semantic-equivalence proof.

    Unicode escapes are processed before Java lexing; text blocks and non-ASCII
    identifiers need rules this scanner does not implement. Keep them unknown.
    """
    if re.search(r"\\u", text):
        return None
    tokens = []
    position = 0
    while position < len(text):
        start = position
        char = text[position]
        if char in JAVA_WHITESPACE:
            position += 1
            while position < len(text) and text[position] in JAVA_WHITESPACE:
                position += 1
            kind = "space"
        elif text.startswith("//", position):
            position += 2
            while position < len(text) and text[position] not in "\r\n":
                position += 1
            kind = "comment"
        elif text.startswith("/*", position):
            end = text.find("*/", position + 2)
            if end < 0:
                return None
            position = end + 2
            kind = "comment"
        elif char in {'"', "'"}:
            if text.startswith('"""', position):
                return None
            quote = char
            position += 1
            closed = False
            while position < len(text):
                current = text[position]
                if current in "\r\n":
                    return None
                if current == "\\":
                    position += 1
                    if (
                        position >= len(text)
                        or text[position] not in "btnfrs\"'\\01234567"
                    ):
                        return None
                elif current == quote:
                    position += 1
                    closed = True
                    break
                position += 1
            if not closed:
                return None
            kind = "literal"
        else:
            # Java's contextual non-sealed keyword requires adjacent spelling;
            # it must not compare equal to the three tokens non - sealed.
            match = JAVA_NON_SEALED_RE.match(
                text, position
            ) or JAVA_IDENTIFIER_RE.match(text, position)
            if match:
                position = match.end()
                kind = "identifier"
            else:
                match = JAVA_NUMBER_RE.match(text, position)
                if match:
                    position = match.end()
                    kind = "number"
                else:
                    operator = next(
                        (
                            value
                            for value in JAVA_OPERATORS
                            if text.startswith(value, position)
                        ),
                        None,
                    )
                    if operator is None:
                        return None
                    position += len(operator)
                    kind = "operator"
        tokens.append((kind, text[start:position]))
    return tokens


def _is_java(language: str | None) -> bool:
    return isinstance(language, str) and language.lower().lstrip(".") == "java"


def supports_cosmetic_comparison(text: str, language: str | None = None) -> bool:
    return _is_java(language) and _java_lexemes(text) is not None


def strip_comments(text: str, language: str | None = None) -> str:
    tokens = _java_lexemes(text) if _is_java(language) else None
    if tokens is None:
        return text
    # A comment is a token separator: int/* comment */value is not intvalue.
    return "".join(" " if kind == "comment" else value for kind, value in tokens)


def semantic_normalize(text: str, language: str | None = None) -> str:
    tokens = _java_lexemes(text) if _is_java(language) else None
    if tokens is None:
        return "raw-v2:" + text
    # JSON preserves token boundaries and the exact spelling of every literal,
    # annotation and call (including logging arguments with possible effects).
    significant = [value for kind, value in tokens if kind not in {"space", "comment"}]
    return (
        JAVA_TOKEN_VERSION
        + ":"
        + json.dumps(significant, ensure_ascii=False, separators=(",", ":"))
    )


def classify_code_drift(
    old_code: str, new_code: str, language: str | None = None
) -> dict:
    if old_code == new_code:
        return {
            "is_semantic_change": False,
            "classification": "identical",
            "reasons": [],
        }

    old_tokens = _java_lexemes(old_code) if _is_java(language) else None
    new_tokens = _java_lexemes(new_code) if _is_java(language) else None
    if old_tokens is None or new_tokens is None:
        return {
            "is_semantic_change": True,
            "classification": "semantic_change",
            "reasons": [
                "unsupported_syntax" if _is_java(language) else "unknown_language"
            ],
        }

    if semantic_normalize(old_code, language) == semantic_normalize(new_code, language):
        old_nonspace = [token for token in old_tokens if token[0] != "space"]
        new_nonspace = [token for token in new_tokens if token[0] != "space"]
        return {
            "is_semantic_change": False,
            "classification": "cosmetic_change",
            "reasons": [
                "whitespace_only" if old_nonspace == new_nonspace else "comments_only"
            ],
        }

    return {
        "is_semantic_change": True,
        "classification": "semantic_change",
        "reasons": ["logic_change"],
    }


def semantic_anchor_sha256(path: Path, symbol: str) -> str:
    try:
        text = path.read_bytes().decode("utf-8")
    except UnicodeDecodeError as exc:
        raise EvidenceAnchorError(f"符号锚点文件不是 UTF-8 文本: {path}") from exc
    if not _is_java(path.suffix) or _java_lexemes(text) is None:
        # Unsupported languages/syntax retain the entire source, including
        # significant indentation, line breaks and text-block whitespace.
        return sha256_bytes(("raw-source-v2:" + text).encode("utf-8"))
    anchor = extract_symbol_anchor(text, symbol)
    return sha256_bytes(semantic_normalize(anchor, path.suffix).encode("utf-8"))


def anchor_sha256(path: Path, symbol: str) -> str:
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise EvidenceAnchorError(f"符号锚点文件不是 UTF-8 文本: {path}") from exc
    return sha256_bytes(extract_symbol_anchor(text, symbol).encode("utf-8"))


def evidence_fingerprint(path: Path, symbol: str | None) -> dict[str, str | None]:
    payload: dict[str, str | None] = {
        "sha256": sha256_file(path),
        "symbol": symbol,
        "anchor_sha256": None,
        "semantic_anchor_sha256": None,
    }
    if symbol:
        payload["anchor_sha256"] = anchor_sha256(path, symbol)
        payload["semantic_anchor_sha256"] = semantic_anchor_sha256(path, symbol)
    return payload
