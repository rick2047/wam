#!/usr/bin/env python3
"""Shared lexical syntax stays compatible across WAM-family grammars."""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from wam import cinematic as wcine  # noqa: E402
from wam import parser as wparser  # noqa: E402
from wam import syntax as wsyntax  # noqa: E402
from wam import zone as wzone  # noqa: E402

fails = []
TOTAL = 0


def check(label, condition, detail=""):
    global TOTAL
    TOTAL += 1
    print(("PASS  " if condition else "FAIL  ") + label
          + ("\n        " + detail if detail and not condition else ""))
    if not condition:
        fails.append(label)


def error_text(call):
    try:
        call()
    except wsyntax.WamError as error:
        return str(error)
    return "no error"


check("WAM numbers still accept percentages",
      wsyntax.number("25%", 1, "height 25%") == 0.25)
check("cinematic numbers still reject percentages",
      error_text(lambda: wsyntax.number("25%", 3, "  fps 25%", percentages=False))
      == "expected a number, got '25%' (line 3: '  fps 25%')")
check("WAM vectors still pad trailing components",
      wsyntax.vector("(1,2)", 1, "marker a at=(1,2)") == (1.0, 2.0, 0.0))
check("shared token classification preserves flags and positions",
      wsyntax.split_kv(["name", "at=(1,2,3)", "shadow", "(4,5)"], 1, "")
      == (["(4,5)"], {"at": "(1,2,3)"}, ["name", "shadow"]))
check("required key-value parsing keeps its diagnostic context",
      error_text(lambda: wsyntax.key_values(["missing"], 4, "shot a missing"))
      == "expected key=value, got 'missing' (line 4: 'shot a missing')")
check("hex colours survive comment stripping",
      wsyntax.strip_comment("sky top=#1b2740 # dusk") == "sky top=#1b2740")

TMP = tempfile.mkdtemp(prefix="wamsyntax")
zone_path = os.path.join(TMP, "percent.zone")
with open(zone_path, "w") as handle:
    handle.write("zone percent\nsize 50% 25%\nsky top=#1b2740 horizon=#c4784a # dusk\n")
zone = wzone.parse_zone(zone_path)
check("zone parsing uses shared percentage, colour, and comment syntax",
      zone["size"] == (0.5, 0.25) and wsyntax.hex_color("#1b2740", 3, "")
      == zone["sky"][0])

model = wparser.parse("model percent\nheight 25%\n")
check("WAM parsing uses the shared percentage syntax", model.height == 0.25)

cine_path = os.path.join(TMP, "percent.cine")
with open(cine_path, "w") as handle:
    handle.write("cinematic percent\n  fps 25%\n")
check("cinematic diagnostic text is unchanged for invalid percentages",
      error_text(lambda: wcine.parse_cine(cine_path))
      == "expected a number, got '25%' (line 2: '  fps 25%')")

print("\n%d passed, %d failed" % (TOTAL - len(fails), len(fails)))
sys.exit(1 if fails else 0)
