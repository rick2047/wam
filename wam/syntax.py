"""Shared lexical operations for WAM-family text formats."""
import re

from . import color as wcolor


class WamError(Exception):
    def __init__(self, msg, line_no=None, line=None):
        self.line_no = line_no
        self.line = line
        loc = " (line %d: %r)" % (line_no, line) if line_no else ""
        super().__init__(msg + loc)


def number(tok, line_no, line, percentages=True):
    """Parse a number, optionally allowing WAM-style percentage values."""
    tok = tok.strip()
    pct = percentages and tok.endswith("%")
    if pct:
        tok = tok[:-1]
    try:
        value = float(tok)
    except ValueError:
        raise WamError("expected a number, got %r" % tok, line_no, line)
    return value / 100.0 if pct else value


def vector(tok, line_no, line):
    """Parse a WAM vector, padding omitted trailing components with zero."""
    match = re.match(r"^\(([^)]*)\)$", tok)
    if not match:
        raise WamError("expected a tuple like (x,y,z), got %r" % tok, line_no, line)
    parts = [part for part in match.group(1).split(",") if part.strip() != ""]
    values = [number(part, line_no, line) for part in parts]
    while len(values) < 3:
        values.append(0.0)
    return tuple(values[:3])


def split_kv(tokens, line_no, line):
    """Split tokens into positional values, key-values, and word flags."""
    pos, kv, flags = [], {}, []
    for token in tokens:
        if "=" in token and not token.startswith("("):
            key, value = token.split("=", 1)
            kv[key] = value
        elif re.match(r"^[a-zA-Z_][\w.*]*$", token) and token not in ("",):
            flags.append(token)
        else:
            pos.append(token)
    return pos, kv, flags


def key_values(tokens, line_no, line):
    """Parse tokens that must all be ``key=value`` pairs."""
    out = {}
    for token in tokens:
        if "=" not in token:
            raise WamError("expected key=value, got %r" % token, line_no, line)
        key, value = token.split("=", 1)
        out[key] = value
    return out


def strip_comment(line):
    """Remove a comment while preserving six-digit hexadecimal colours."""
    return re.split(r"#(?![0-9a-fA-F]{6}\b)", line, 1)[0].rstrip()


def hex_color(tok, line_no, line):
    """Convert authored sRGB hex to the linear representation used internally."""
    rgb = wcolor.hex_to_linear(tok)
    if rgb is None:
        raise WamError("expected color like #rrggbb, got %r" % tok, line_no, line)
    return rgb
