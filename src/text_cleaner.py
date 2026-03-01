"""Core text transformation pipeline for TrimmyWin."""

import re
from src.config import TrimConfig
from src.command_detector import should_flatten

BLANK_PLACEHOLDER = "__BLANK_SEP__"

BOX_CHARS = "\u2502\u2503\u254e\u254f\u2506\u2507\u250a\u250b\u257d\u257f\uff68\uff5c"
_RE_BOX_CHARS = re.compile(f"[{re.escape(BOX_CHARS)}]")
_RE_LEADING_GUTTER = re.compile(f"^\\s*[{re.escape(BOX_CHARS)}]+ ?", re.MULTILINE)
_RE_TRAILING_GUTTER = re.compile(f" ?[{re.escape(BOX_CHARS)}]+\\s*$", re.MULTILINE)
_RE_DOUBLE_BAR = re.compile(f"\u2502 \u2502")
_RE_BOX_AFTER_PIPE = re.compile(f"\\|\\s*[{re.escape(BOX_CHARS)}]+\\s*")
_RE_BOX_IN_PATH = re.compile(f"([:/])\\s*[{re.escape(BOX_CHARS)}]+\\s*")
_RE_BOX_MID_TOKEN = re.compile(f"(\\S)\\s*[{re.escape(BOX_CHARS)}]+\\s*(\\S)")
_RE_BOX_REMAINING = re.compile(f"\\s*[{re.escape(BOX_CHARS)}]+\\s*")
_RE_MULTI_SPACE = re.compile(r" {2,}")

_RE_PROMPT_CHAR = re.compile(r"^(\s*)([#$])\s+(.*)", re.DOTALL)
_RE_URL_SCHEME = re.compile(r"https?://")
_RE_URL_VALID = re.compile(r"^https?://[A-Za-z0-9._~:/?#\[\]@!$&'()*+,;=%{}-]+$")
_RE_PATH_START = re.compile(r"^(?:[/~.]\.?/)")
_RE_HAS_FLAG = re.compile(r"\s-[A-Za-z]")

_RE_HYPHEN_WRAP = re.compile(r"(?<=[A-Za-z0-9._~-])-\s*\n\s*([A-Za-z0-9._~-])")
_RE_CAPS_BREAK = re.compile(r"(?<!\n)([A-Z0-9_.-])\s*\n\s*([A-Z0-9_.-])(?!\n)")
_RE_PATH_BREAK = re.compile(r"(?<=[/~])\s*\n\s*([A-Za-z0-9._-])")
_RE_BACKSLASH_CONT = re.compile(r"\\\s*\n")
_RE_NEWLINES = re.compile(r"\n+")
_RE_WHITESPACE = re.compile(r"\s+")
_RE_BLANK_LINES = re.compile(r"\n\s*\n")


def clean_box_drawing_characters(text: str) -> str | None:
    """Strip terminal box-drawing characters using majority-based gutter detection."""
    if not _RE_BOX_CHARS.search(text):
        return None

    result = _RE_DOUBLE_BAR.sub(" ", text)

    lines = result.split("\n")
    non_empty = [l for l in lines if l.strip()]
    if not non_empty:
        return None

    majority = len(non_empty) // 2 + 1

    leading_count = sum(1 for l in non_empty if _RE_LEADING_GUTTER.match(l))
    if leading_count >= majority:
        result = _RE_LEADING_GUTTER.sub("", result)

    trailing_count = sum(1 for l in non_empty if _RE_TRAILING_GUTTER.search(l))
    if trailing_count >= majority:
        result = _RE_TRAILING_GUTTER.sub("", result)

    result = _RE_BOX_AFTER_PIPE.sub("| ", result)
    result = _RE_BOX_IN_PATH.sub(r"\1", result)
    result = _RE_BOX_MID_TOKEN.sub(r"\1 \2", result)
    result = _RE_BOX_REMAINING.sub(" ", result)
    result = _RE_MULTI_SPACE.sub(" ", result)

    cleaned = "\n".join(l.rstrip() for l in result.split("\n"))
    if cleaned.strip() == text.strip():
        return None
    return cleaned


def _is_likely_prompt_command(content: str) -> bool:
    """Check if content after a prompt character looks like a command."""
    if not content.strip():
        return False
    stripped = content.strip()
    if stripped[-1] in ".?!":
        return False

    has_cmd_punct = bool(re.search(r"[-./~$]|[0-9]", stripped))
    first_token = stripped.split()[0].lower() if stripped.split() else ""

    from src.command_detector import KNOWN_COMMAND_PREFIXES, is_likely_command_line
    has_known_prefix = any(
        first_token == p or first_token.startswith(p)
        for p in KNOWN_COMMAND_PREFIXES
    )

    return (has_cmd_punct or has_known_prefix) and is_likely_command_line(stripped)


def strip_prompt_prefixes(text: str) -> str | None:
    """Remove leading $ or # shell prompts using majority-based detection."""
    lines = text.split("\n")
    non_empty_indices = [i for i, l in enumerate(lines) if l.strip()]

    if not non_empty_indices:
        return None

    prompt_matches = {}
    for i in non_empty_indices:
        line = lines[i]
        match = _RE_PROMPT_CHAR.match(line)
        if match and _is_likely_prompt_command(match.group(3)):
            prompt_matches[i] = match

    majority = len(non_empty_indices) // 2 + 1
    if len(non_empty_indices) == 1:
        majority = 1

    if len(prompt_matches) < majority:
        return None

    new_lines = []
    for i, line in enumerate(lines):
        if i in prompt_matches:
            match = prompt_matches[i]
            new_lines.append(match.group(1) + match.group(3))
        else:
            new_lines.append(line)

    result = "\n".join(new_lines)
    if result == text:
        return None
    return result


def repair_wrapped_url(text: str) -> str | None:
    """Collapse whitespace in a broken URL if text is a single URL."""
    schemes = _RE_URL_SCHEME.findall(text)
    if len(schemes) != 1:
        return None

    stripped = text.strip()
    if not stripped.startswith("http://") and not stripped.startswith("https://"):
        return None

    collapsed = re.sub(r"\s+", "", stripped)
    if not _RE_URL_VALID.match(collapsed):
        return None

    if collapsed == stripped:
        return None

    return collapsed


def quote_path_with_spaces(text: str) -> str | None:
    """Wrap a bare file path containing spaces in double quotes."""
    stripped = text.strip()

    if "\n" in stripped:
        return None
    if stripped.startswith('"') or stripped.startswith("'"):
        return None
    if stripped.startswith("http://") or stripped.startswith("https://"):
        return None

    first_token = stripped.split()[0] if stripped.split() else ""
    is_path = bool(_RE_PATH_START.match(stripped)) or "/" in first_token

    if not is_path:
        return None
    if " " not in stripped:
        return None
    if _RE_HAS_FLAG.search(stripped):
        return None

    escaped = stripped.replace('"', '\\"')
    return f'"{escaped}"'


def flatten(text: str, preserve_blank_lines: bool = False) -> str:
    """
    Flatten multi-line text into a single line.

    Handles backslash continuations, broken paths, hyphen-wrapped tokens,
    and broken ALL-CAPS identifiers.
    """
    result = text

    if preserve_blank_lines:
        result = _RE_BLANK_LINES.sub(BLANK_PLACEHOLDER, result)

    result = _RE_HYPHEN_WRAP.sub(r"-\1", result)
    result = _RE_CAPS_BREAK.sub(r"\1\2", result)
    result = _RE_PATH_BREAK.sub(r"\1", result)
    result = _RE_BACKSLASH_CONT.sub(" ", result)
    result = _RE_NEWLINES.sub(" ", result)
    result = _RE_WHITESPACE.sub(" ", result)

    if preserve_blank_lines:
        result = result.replace(BLANK_PLACEHOLDER, "\n\n")

    return result.strip()


def transform(text: str, config: TrimConfig) -> str | None:
    """
    Run the full transformation pipeline on clipboard text.

    Returns the transformed text if any changes were made, otherwise None.
    """
    if not text or not text.strip():
        return None

    result = text
    changed = False

    if config.remove_box_drawing:
        cleaned = clean_box_drawing_characters(result)
        if cleaned is not None:
            result = cleaned
            changed = True

    stripped = strip_prompt_prefixes(result)
    if stripped is not None:
        result = stripped
        changed = True

    url_fixed = repair_wrapped_url(result)
    if url_fixed is not None:
        return url_fixed

    quoted = quote_path_with_spaces(result)
    if quoted is not None:
        return quoted

    aggressiveness = config.aggressiveness_enum
    if should_flatten(result, aggressiveness):
        flattened = flatten(result, config.preserve_blank_lines)
        if flattened != result.strip():
            return flattened

    if changed:
        return result

    return None
