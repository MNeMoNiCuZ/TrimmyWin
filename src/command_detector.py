"""Command detection and scoring for shell command identification."""

import re
from src.config import Aggressiveness


KNOWN_COMMAND_PREFIXES = [
    "sudo", "./", "~/", "apt", "brew", "git", "python", "pip", "pnpm",
    "npm", "yarn", "cargo", "bundle", "rails", "go", "make", "xcodebuild",
    "swift", "kubectl", "docker", "podman", "aws", "gcloud", "az", "ls",
    "cd", "cat", "echo", "env", "export", "open", "node", "java", "ruby",
    "perl", "bash", "zsh", "fish", "pwsh", "sh", "curl", "wget", "tar",
    "unzip", "chmod", "chown", "mkdir", "rm", "cp", "mv", "find", "grep",
    "sed", "awk", "ssh", "scp", "rsync",
]

SOURCE_CODE_KEYWORDS = {
    "import", "package", "namespace", "using", "template", "class", "struct",
    "enum", "extension", "protocol", "interface", "func", "def", "fn", "let",
    "var", "public", "private", "internal", "open", "protected", "if", "for",
    "while",
}

_RE_COMMAND_START = re.compile(r"^(?:sudo\s+)?[A-Za-z0-9./~_-]+(?:\s+|\Z)")
_RE_PIPE_OR_LOGIC = re.compile(r"[|&]{1,2}")
_RE_SHELL_PROMPT = re.compile(r"(?:^|\n)\s*\$\s")
_RE_COMMAND_TOKEN = re.compile(r"(?:^|\s)(?:sudo\s+)?[A-Za-z0-9./~_-]+")
_RE_PATH_SEGMENT = re.compile(r"[A-Za-z0-9._~-]+/[A-Za-z0-9._~-]+")
_RE_LONG_FLAG = re.compile(r"(?:^|\s)--[A-Za-z0-9][A-Za-z0-9_-]*")
_RE_SHORT_FLAG = re.compile(r"(?:^|\s)-[A-Za-z](?:\s|\Z)")
_RE_VAR_ASSIGN = re.compile(r"[A-Za-z_][A-Za-z0-9_]*=")
_RE_PATH_PREFIX = re.compile(r"(?:^|\s)[.~]?/")
_RE_DOTFILE = re.compile(r"(?:^|\s)\.[A-Za-z0-9_-]+")
_RE_REDIRECT = re.compile(r"[<>]")
_RE_BULLET = re.compile(r"^[-*\u2022]\s+\S")
_RE_NUMBERED = re.compile(r"^[0-9]+[.)]\s+\S")
_RE_SHELL_TEST = re.compile(r"^\s*\[\[")
_RE_CONTINUATION_PREFIX = re.compile(r"^\s*(?:[|]|&&|[|][|]|;|>|2>|<|--|-)(?:\s|$)")


def is_likely_command_line(line: str) -> bool:
    """Check if a single line looks like a shell command."""
    stripped = line.strip()
    if not stripped:
        return False
    if _RE_SHELL_TEST.match(stripped):
        return True
    if stripped.endswith("."):
        return False
    return bool(_RE_COMMAND_START.match(stripped))


def has_command_punctuation(text: str) -> bool:
    """Check if text contains command-like punctuation."""
    if "@" in text:
        return True
    if _RE_LONG_FLAG.search(text):
        return True
    if _RE_SHORT_FLAG.search(text):
        return True
    if _RE_VAR_ASSIGN.search(text):
        return True
    if _RE_PATH_PREFIX.search(text):
        return True
    if _RE_DOTFILE.search(text):
        return True
    if _RE_REDIRECT.search(text):
        return True
    return False


def has_known_command_prefix(text: str) -> bool:
    """Check if text starts with a known command prefix."""
    first_token = text.strip().split()[0].lower() if text.strip() else ""
    for prefix in KNOWN_COMMAND_PREFIXES:
        if first_token == prefix or first_token.startswith(prefix):
            return True
    return False


def is_likely_list(lines: list[str]) -> bool:
    """Detect if lines form a bulleted or numbered list."""
    non_empty = [l for l in lines if l.strip()]
    if len(non_empty) < 2:
        return False

    list_count = 0
    for line in non_empty:
        stripped = line.strip()
        if _RE_BULLET.match(stripped) or _RE_NUMBERED.match(stripped):
            list_count += 1
        elif len(stripped.split()) == 1 and len(stripped) >= 4 and "/" not in stripped and "$" not in stripped and "." not in stripped:
            list_count += 1

    majority = len(non_empty) // 2 + 1
    return list_count >= majority


def is_likely_source_code(text: str) -> bool:
    """Detect if text looks like programming source code."""
    has_braces = "{" in text or "}" in text or "begin" in text.lower()
    if not has_braces:
        return False

    words = set(re.findall(r"\b[a-z]+\b", text.lower()))
    return bool(words & SOURCE_CODE_KEYWORDS)


def is_single_command_with_indented_continuations(lines: list[str]) -> bool:
    """Detect a single command spanning multiple lines with indented args."""
    non_empty = [l for l in lines if l.strip()]
    if len(non_empty) < 2:
        return False

    if not is_likely_command_line(non_empty[0]):
        return False

    has_indented = False
    for line in non_empty[1:]:
        if line[0:1] in (" ", "\t"):
            has_indented = True
        elif not _RE_CONTINUATION_PREFIX.match(line):
            return False

    return has_indented


def _has_explicit_line_join(text: str) -> bool:
    """Check if text has explicit line joining characters."""
    return "\\\n" in text or bool(_RE_PIPE_OR_LOGIC.search(text))


def compute_command_score(text: str, lines: list[str]) -> int:
    """Score text on how likely it is to be a shell command (0-7)."""
    score = 0

    if "\\\n" in text:
        score += 1
    if _RE_PIPE_OR_LOGIC.search(text):
        score += 1
    if _RE_SHELL_PROMPT.search(text):
        score += 1
    if is_single_command_with_indented_continuations(lines):
        score += 1

    non_empty = [l for l in lines if l.strip()]
    if non_empty and all(is_likely_command_line(l) for l in non_empty):
        score += 1
    if _RE_COMMAND_TOKEN.match(text.strip()):
        score += 1
    if _RE_PATH_SEGMENT.search(text):
        score += 1

    return score


def should_flatten(text: str, aggressiveness: Aggressiveness) -> bool:
    """
    Master decision function: should this text be flattened?

    Applies early exit conditions and score thresholds.
    """
    lines = text.split("\n")
    non_empty = [l for l in lines if l.strip()]

    if len(non_empty) < 2:
        return False

    if len(non_empty) > 10:
        return False

    if len(non_empty) > aggressiveness.max_lines:
        return False

    is_high = aggressiveness == Aggressiveness.HIGH
    has_join = _has_explicit_line_join(text)

    if not is_high and is_likely_list(non_empty):
        return False

    if not is_high and len(non_empty) >= 3:
        all_commands = all(is_likely_command_line(l) for l in non_empty)
        if all_commands and not has_join:
            return False

    has_strong_signals = (
        "\\\n" in text
        or _RE_PIPE_OR_LOGIC.search(text)
        or _RE_SHELL_PROMPT.search(text)
        or _RE_PATH_SEGMENT.search(text)
    )

    if not is_high:
        any_known_prefix = any(has_known_command_prefix(l) for l in non_empty)
        any_cmd_punct = has_command_punctuation(text)

        if not has_strong_signals and not any_known_prefix and not any_cmd_punct:
            return False

        if is_likely_source_code(text) and not has_strong_signals:
            return False

    score = compute_command_score(text, lines)
    return score >= aggressiveness.score_threshold
