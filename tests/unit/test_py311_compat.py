"""Python 3.11 compatibility guard.

The app supports Python 3.11 (see pyproject.toml), but backslashes
inside f-string ``{}`` expressions are a SyntaxError before Python
3.12 (PEP 701). One slipped into ``lunchrush/web.py``
(``_why_not_html``) and broke the whole suite on the CI 3.11 job —
the module would not even import, so pytest exited 4 with a
conftest ImportError (Dec 9, 2026). This test scans every source
file for that exact pattern so it cannot recur. It works on 3.11 and
3.12 alike: it reads the f-string source from the AST and checks the
brace groups itself, instead of relying on the tokenizer.
"""

import ast
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent


def _backslash_in_fstring_segment(segment):
    """True if any backslash sits inside a {...} group of an f-string.

    Scans the raw f-string source tracking brace depth and string
    state: backslashes in the literal parts (depth 0) are fine, and
    ``{{`` / ``}}`` are escaped braces, not groups.
    """
    depth = 0
    i = 0
    n = len(segment)
    while i < n:
        ch = segment[i]
        if depth == 0:
            if ch == "{" and i + 1 < n and segment[i + 1] == "{":
                i += 2
                continue
            if ch == "}":
                i += 1
                continue
            if ch == "{":
                depth = 1
                i += 1
                continue
            i += 1
            continue
        # Inside a group: strings may contain anything, including
        # braces; a backslash inside a string here is the violation.
        if ch in ("'", '"'):
            quote = ch
            # Triple-quoted string inside the group.
            if segment[i:i + 3] == quote * 3:
                j = segment.find(quote * 3, i + 3)
                if j == -1:
                    return True
                if "\\" in segment[i + 3:j]:
                    return True
                i = j + 3
                continue
            j = i + 1
            while j < n:
                if segment[j] == "\\":
                    return True
                if segment[j] == quote:
                    break
                j += 1
            i = j + 1
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
        i += 1
    return False


def _fstring_violations(path):
    src = path.read_text()
    tree = ast.parse(src)
    bad = []
    for node in ast.walk(tree):
        if isinstance(node, ast.JoinedStr):
            segment = ast.get_source_segment(src, node)
            if segment and _backslash_in_fstring_segment(segment):
                bad.append(node.lineno)
    return bad


def test_no_backslash_in_fstring_expressions():
    checked = []
    violations = []
    for path in sorted(REPO_ROOT.joinpath("lunchrush").rglob("*.py")):
        checked.append(path)
        for line in _fstring_violations(path):
            violations.append(f"{path.relative_to(REPO_ROOT)}:{line}")
    for path in sorted(REPO_ROOT.joinpath("tests").rglob("*.py")):
        checked.append(path)
        for line in _fstring_violations(path):
            violations.append(f"{path.relative_to(REPO_ROOT)}:{line}")
    assert checked, "no source files found to scan"
    assert not violations, (
        "backslashes inside f-string {} groups are a SyntaxError "
        "before Python 3.12 (PEP 701) and this app supports 3.11: "
        + ", ".join(violations)
    )
