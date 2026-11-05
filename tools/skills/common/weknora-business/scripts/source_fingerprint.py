"""Conservative Java member fingerprint; no local Wiki dependency."""

import hashlib, json, re
from datetime import date
from evidence_anchor import EvidenceAnchorError, _java_lexemes, symbol_token


def java_member_envelope(text, symbols):
    """Keep class context and selected method bodies; unknown grammar fails closed.

    Other method signatures/annotations remain because overload resolution and
    interface contracts can affect the selected behavior. Nested types, enums,
    records and unsupported lexemes deliberately use the entire file instead.
    """
    lexemes = _java_lexemes(text)
    if lexemes is None:
        raise EvidenceAnchorError("Java 词法结构不受支持")
    tokens = [value for kind, value in lexemes if kind not in {"space", "comment"}]
    pairs = {}
    stack = []
    closing = {")": "(", "]": "[", "}": "{"}
    for index, token in enumerate(tokens):
        if token in {"(", "[", "{"}:
            stack.append((token, index))
        elif token in closing:
            if not stack or stack[-1][0] != closing[token]:
                raise EvidenceAnchorError("Java 括号不完整")
            _, start = stack.pop()
            pairs[start] = index
            pairs[index] = start
    if stack:
        raise EvidenceAnchorError("Java 括号不完整")
    declarations = [
        i
        for i, token in enumerate(tokens)
        if token in {"class", "interface", "enum", "record"}
        and (i == 0 or tokens[i - 1] != ".")
    ]
    if len(declarations) != 1 or tokens[declarations[0]] not in {"class", "interface"}:
        raise EvidenceAnchorError("嵌套或多类型声明需要整文件证据")
    declaration = declarations[0]
    owner = tokens[declaration + 1]
    opening = next(
        (i for i in range(declaration + 2, len(tokens)) if tokens[i] == "{"), None
    )
    if opening is None or pairs.get(opening) != len(tokens) - 1:
        raise EvidenceAnchorError("类型边界不明确")
    names = []
    for symbol in symbols:
        token = symbol_token(symbol)
        prefix = (
            re.split(r"#|::", symbol)[0] if "#" in symbol or "::" in symbol else None
        )
        if token == owner:
            raise EvidenceAnchorError("类或构造器锚点必须使用整文件证据")
        if not token or (prefix and prefix != owner):
            raise EvidenceAnchorError(f"符号所属类型不匹配: {symbol}")
        names.append(token)
    if len(set(names)) != len(names):
        raise EvidenceAnchorError("符号重复或重载未唯一定位")

    def member_method(start, end):
        cursor = start
        candidate = None
        while cursor < end:
            token = tokens[cursor]
            if token == "@":
                cursor += 1
                if cursor >= end:
                    return None
                cursor += 1
                while cursor + 1 < end and tokens[cursor] == ".":
                    cursor += 2
                if cursor < end and tokens[cursor] == "(":
                    cursor = pairs[cursor] + 1
                continue
            if token == "=":
                return None
            if token in {"(", "["}:
                if token == "(" and cursor > start:
                    candidate = tokens[cursor - 1]
                cursor = pairs[cursor] + 1
                continue
            cursor += 1
        if candidate and re.fullmatch(r"[A-Za-z_$][A-Za-z0-9_$]*", candidate):
            return candidate
        return None

    found = {name: 0 for name in names}
    result = tokens[: opening + 1]
    member_start = opening + 1
    position = member_start
    bound = pairs[opening]
    while position < bound:
        token = tokens[position]
        if token in {"(", "["}:
            position = pairs[position] + 1
            continue
        if token == ";":
            method = member_method(member_start, position)
            if method in found:
                found[method] += 1
            result.extend(tokens[member_start : position + 1])
            member_start = position + 1
        elif token == "{":
            end = pairs[position]
            header = tokens[member_start:position]
            # Assignments, annotations and initialization blocks are not
            # methods. Constructors retain their full bodies below.
            method = member_method(member_start, position)
            result.extend(header)
            if method in found:
                found[method] += 1
            if method and method != owner and method not in found:
                result.extend(["{", "<omitted-method-body>", "}"])
            else:
                result.extend(tokens[position : end + 1])
            position = end
            member_start = end + 1
        position += 1
    result.extend(tokens[member_start:])
    if any(count != 1 for count in found.values()):
        raise EvidenceAnchorError("方法不存在、为接口声明或存在重载，需整文件证据")
    return json.dumps(result, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def _complete_review(review):
    if not isinstance(review, dict) or review.get("status") != "complete":
        return False
    if not all(
        isinstance(review.get(key), str) and review[key].strip()
        for key in ("reviewer", "reviewed_at", "rationale")
    ):
        return False
    try:
        if date.fromisoformat(review["reviewed_at"]) > date.today():
            return False
    except (ValueError, TypeError):
        return False
    dependencies = review.get("dependencies")
    return isinstance(dependencies, list) and all(
        isinstance(path, str) and path for path in dependencies
    )
