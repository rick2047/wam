"""Named WAM style specifications.

The DSL has always had ``style <name>``.  Historically the mesh generator
interpreted three names directly (chunky/smooth/fine) as a side-count preset.
This module turns that existing hook into a real, generic style facility:

* ``defaults`` are generator decisions such as the default cross-section side
  count;
* ``constraints`` are declarative checks, evaluated by :mod:`wam.checks` at
  the mesh boundary using the earliest information required;
* ``aliases`` let a style's built-geometry checks talk about semantic-ish
  names (``head``, ``torso``) without changing the WAM language or requiring
  explicit role tags.

No compiler code should branch on an individual style name.  Adding a style is
supposed to mean adding one ``StyleSpec`` entry here, not teaching parser,
solver, mesh, lint, or CLI what that style is.
"""


class StyleSpec:
    """Immutable-by-convention bundle of generation defaults + constraints."""

    def __init__(self, name, defaults=None, constraints=(), aliases=None):
        self.name = str(name)
        self.defaults = dict(defaults or {})
        self.constraints = tuple(dict(c) for c in constraints)
        self.aliases = {str(k): tuple(v) for k, v in (aliases or {}).items()}

    def default(self, key, fallback=None):
        return self.defaults.get(key, fallback)


# Constraint constructors keep style entries compact while the evaluator stays
# generic in checks.py.  They are ordinary dictionaries on purpose: a future
# loader can populate the same schema from JSON/TOML without changing the
# compiler contract.
def part_value(property_name, *, maximum=None, minimum=None, kinds=(),
               default_key=None, stages=("authored",)):
    return {
        "kind": "part_value",
        "stages": tuple(stages),
        "property": str(property_name),
        "minimum": minimum,
        "maximum": maximum,
        "part_kinds": tuple(kinds),
        "default_key": default_key,
    }


def bone_length(names, minimum, maximum,
                stages=("authored", "solved")):
    return {
        "kind": "bone_length",
        "stages": tuple(stages),
        "names": tuple(names),
        "minimum": float(minimum),
        "maximum": float(maximum),
    }


def check_in(expr, minimum, maximum, label=None, stages=("built",)):
    return {
        "kind": "check",
        "stages": tuple(stages),
        "expr": str(expr),
        "op": "in",
        "lo": str(minimum),
        "hi": str(maximum),
        "label": label,
    }


STYLE_SPECS = {
    # Preserve the original WAM semantics exactly: these three styles only
    # choose default section resolution.  They gain no new aesthetic policy.
    "chunky": StyleSpec("chunky", defaults={"sides": 8}),
    "smooth": StyleSpec("smooth", defaults={"sides": 12}),
    "fine": StyleSpec("fine", defaults={"sides": 16}),

    # ``cute`` is deliberately only data in the generic system.  Nothing
    # outside this entry knows the name or contains cute-specific branches.
    "cute": StyleSpec(
        "cute",
        defaults={"sides": 8},
        aliases={
            "head": ("head", "skull"),
            "torso": ("torso", "body"),
        },
        constraints=(
            # Discrete generator choice: reject before a mesh can exist.
            part_value("sides", maximum=10, kinds=("loft", "sweep"),
                       default_key="sides"),

            # Fractions of declared model height.  Existing WAM naming
            # conventions are listed as data; unfamiliar/custom anatomy is
            # left alone rather than forcing a new semantic-role DSL.
            bone_length(("neck",), 0.00, 0.055),
            bone_length(("upperarm", "upper_arm", "arm_upper"), 0.07, 0.15),
            bone_length(("forearm", "fore_arm", "lowerarm", "lower_arm"),
                        0.06, 0.13),
            bone_length(("hand",), 0.03, 0.08),
            bone_length(("thigh", "upperleg", "upper_leg"), 0.10, 0.20),
            bone_length(("shin", "lowerleg", "lower_leg"), 0.09, 0.18),
            bone_length(("foot",), 0.05, 0.12),

            # These are genuinely emergent: only the built surface can answer
            # them.  checks.py evaluates the same expression vocabulary used
            # by a model's own checks section, then mesh.build refuses to
            # return an invalid result, before render/export sees it.
            check_in("height / height(head)", 2.35, 3.35,
                     label="head-heights"),
            check_in("width(head) / width(torso)", 0.85, 1.45,
                     label="head/torso width"),
            check_in("height(head) / height(torso)", 0.72, 1.35,
                     label="head/torso height"),
        ),
    ),
}


_EMPTY = StyleSpec("<unregistered>")


def resolve(name):
    """Return the registered ``StyleSpec`` for ``name``.

    Unknown style names intentionally remain legal, matching historical WAM:
    they get no constraints and generators use their normal fallback values.
    This also keeps old/custom files working while style registration stays a
    compiler concern rather than a DSL grammar change.
    """
    spec = STYLE_SPECS.get(name)
    if spec is not None:
        return spec
    # Preserve the authored name in diagnostics/debugging without mutating the
    # registry for every typo/experimental style a file happens to contain.
    return StyleSpec(name, defaults=_EMPTY.defaults,
                     constraints=_EMPTY.constraints, aliases=_EMPTY.aliases)


def default(style_name, key, fallback=None):
    """Convenience for generators: one style default with a fallback."""
    return resolve(style_name).default(key, fallback)
