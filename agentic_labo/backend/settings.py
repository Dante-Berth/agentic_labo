"""Change one number in a settings XML and leave every other byte alone.

Why not an XML parser: `ElementTree` rewrites the whole document. It drops the comments, reorders
nothing but re-quotes everything, and turns an empty element into a self-closing one. The file then
differs from the stock file in a hundred places, and the one place that matters — the number a
calibration proposed — is no longer visible in a diff. Worse, a configuration that is compared byte
for byte between two runs ([gate B](gates.py)) would compare two re-serializations rather than two
configurations.

So every function here is a scoped, narrow substitution that **must match exactly once**. Zero
matches raises, and so do two: a cycle model with several phases has several `<rate>` elements, and
silently writing the first one is the same class of mistake as reading the first row that carries a
duplicated label name (`results/cells.py`). An ambiguous target is named, with its count, and
`occurrence` is how a caller says which one it meant.
"""

from __future__ import annotations

import re

CELL_DEFINITION = r'<cell_definition\s+name="{name}"[^>]*>'
USER_PARAMETERS = "user_parameters"


class SettingNotFoundError(KeyError):
    """The element to change is not in the file, or not inside the scope that was asked for."""


class SettingAmbiguousError(KeyError):
    """The element occurs more than once inside the scope and no occurrence was named."""


def _format(value: float | int | str) -> str:
    """Numbers are written the way the stock file writes them: a float keeps its exponent."""
    if isinstance(value, str):
        return value
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    return repr(float(value))


def block_of(xml_text: str, tag: str) -> tuple[int, int]:
    """The span inside `<tag> … </tag>`, exclusive of the tags themselves.

    Raises rather than returning an empty span: a scope that is not there is not an empty scope,
    and a substitution applied to the whole document instead of a missing block is how a rewrite
    that was meant for one cell type reaches every cell type.
    """
    opening = re.search(rf"<{tag}\b[^>]*>", xml_text)
    closing = xml_text.find(f"</{tag}>", opening.end()) if opening else -1
    if opening is None or closing < 0:
        raise SettingNotFoundError(f"<{tag}> does not open and close in this file")
    return opening.end(), closing


def cell_definition_of(xml_text: str, cell_type: str) -> tuple[int, int]:
    """The span of one `<cell_definition name="...">`, so an edit cannot leave that cell type."""
    pattern = re.compile(CELL_DEFINITION.format(name=re.escape(cell_type)))
    found = list(pattern.finditer(xml_text))
    if not found:
        declared = re.findall(r'<cell_definition\s+name="([^"]+)"', xml_text)
        raise SettingNotFoundError(
            f"no cell definition is named {cell_type!r}; this file declares {declared}"
        )
    if len(found) > 1:
        raise SettingAmbiguousError(
            f"{len(found)} cell definitions are named {cell_type!r}; the engine loads the last one "
            "and a rule written against the first one would never fire"
        )
    opening = found[0]
    closing = xml_text.find("</cell_definition>", opening.end())
    if closing < 0:
        raise SettingNotFoundError(f"the cell definition {cell_type!r} does not close")
    return opening.end(), closing


def set_number(
    xml_text: str,
    element: str,
    value: float | int | str,
    *,
    span: tuple[int, int] | None = None,
    occurrence: int | None = None,
) -> str:
    """Write `value` into `<element>` inside `span`, refusing an ambiguous target.

    `occurrence` is 0-based and only needed where the element legitimately repeats — the several
    `<rate>` elements of a multi-phase cycle, for instance.
    """
    start, end = span if span is not None else (0, len(xml_text))
    scope = xml_text[start:end]
    pattern = re.compile(rf"(<{re.escape(element)}\b[^>]*>)([^<]*)(</{re.escape(element)}>)")
    found = list(pattern.finditer(scope))
    if not found:
        raise SettingNotFoundError(
            f"<{element}> is not inside the span that was given "
            f"({'the whole file' if span is None else f'characters {start}..{end}'})"
        )
    if len(found) > 1 and occurrence is None:
        values = [match.group(2).strip() for match in found]
        raise SettingAmbiguousError(
            f"<{element}> occurs {len(found)} times in this span, holding {values}. Writing the "
            "first one would be a guess; pass occurrence=0.." + str(len(found) - 1)
        )
    index = 0 if occurrence is None else occurrence
    if not 0 <= index < len(found):
        raise SettingNotFoundError(
            f"occurrence={occurrence} and <{element}> occurs {len(found)} times in this span"
        )
    match = found[index]
    replaced = (
        scope[: match.start()]
        + match.group(1)
        + _format(value)
        + match.group(3)
        + scope[match.end() :]
    )
    return xml_text[:start] + replaced + xml_text[end:]


def set_cell_parameter(
    xml_text: str,
    *,
    cell_type: str,
    element: str,
    value: float | int | str,
    occurrence: int | None = None,
) -> str:
    """Change one number of one cell type. The scope is that cell definition and nothing else."""
    return set_number(
        xml_text,
        element,
        value,
        span=cell_definition_of(xml_text, cell_type),
        occurrence=occurrence,
    )


def set_secretion_rate(
    xml_text: str, *, cell_type: str, substrate: str, value: float | int | str
) -> str:
    """Write one cell type's secretion rate of one substrate, and nothing else.

    Every cell type lists every substrate in its `<secretion>` block, so `<secretion_rate>` occurs
    once per substrate per cell type: writing "the" secretion rate hits the wrong substrate or the
    wrong cell. The scope is the cell definition, then the `<substrate name="...">` block of that
    substrate; a substrate the cell type does not list is refused, not created.
    """
    start, end = cell_definition_of(xml_text, cell_type)
    pattern = re.compile(rf'<substrate\s+name="{re.escape(substrate)}"[^>]*>')
    found = [m for m in pattern.finditer(xml_text, start, end)]
    if not found:
        declared = re.findall(r'<substrate\s+name="([^"]+)"', xml_text[start:end])
        raise SettingNotFoundError(
            f"cell type {cell_type!r} lists no substrate {substrate!r}; it lists {declared}"
        )
    if len(found) > 1:
        raise SettingAmbiguousError(
            f"cell type {cell_type!r} lists substrate {substrate!r} {len(found)} times"
        )
    closing = xml_text.find("</substrate>", found[0].end(), end)
    if closing < 0:
        raise SettingNotFoundError(f"the substrate block {substrate!r} does not close")
    return set_number(xml_text, "secretion_rate", value, span=(found[0].end(), closing))


def set_user_parameter(xml_text: str, *, name: str, value: float | int | str) -> str:
    """Change one `<user_parameters>` entry.

    A user parameter that no C++ line reads is inert: the model this was written against declares
    `growth_rate`, which no source file mentions, so writing it changes nothing. This function
    cannot know that, which is why a parameter study states where the parameter is read.
    """
    return set_number(xml_text, name, value, span=block_of(xml_text, USER_PARAMETERS))


def set_seed(xml_text: str, seed: int) -> str:
    """The seed is what makes two runs replicates rather than the same run twice."""
    return set_number(xml_text, "random_seed", int(seed))


def set_max_time(xml_text: str, minutes: float) -> str:
    return set_number(xml_text, "max_time", minutes, span=block_of(xml_text, "overall"))


def set_save_interval(xml_text: str, minutes: float, *, section: str = "full_data") -> str:
    """The interval of `full_data` or of `SVG`. The two carry the same element name."""
    return set_number(xml_text, "interval", minutes, span=block_of(xml_text, section))


def enable_save(xml_text: str, enabled: bool, *, section: str = "SVG") -> str:
    """Turn one output stream off. SVG costs more than the frames a summary actually reads."""
    return set_number(xml_text, "enable", enabled, span=block_of(xml_text, section))


def set_cells_file(xml_text: str, filename: str) -> str:
    """Which initial-condition file the engine reads, under `<initial_conditions>`.

    This is how a study drives one arm of a model that declares several: the arm's file travels
    with the run as an extra config file, and the settings name it. Writing over `cells.csv`
    instead would work and would also erase which arm ran, since every arm would arrive under the
    same name; here the name in the settings and the name in the run directory are the same word,
    and both end up in the record.

    `<filename>` appears once in this element and nowhere else in the file, so no occurrence has to
    be chosen; `set_number` refuses an ambiguous element rather than writing the first one it sees.
    """
    if not filename.strip():
        raise SettingNotFoundError("an initial-condition file needs a name")
    return set_number(
        xml_text, "filename", filename.strip(), span=block_of(xml_text, "cell_positions")
    )
