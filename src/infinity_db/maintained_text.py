"""Parse and validate inline semantic tokens in maintained editorial text."""

from __future__ import annotations

import re
from collections.abc import Iterator
from decimal import Decimal, InvalidOperation
from typing import Any

from infinity_db.domain_slugs import validate_typed_domain_id
from infinity_db.template_dimensions import (
    CIRCULAR_TEMPLATE_DIAMETER_CM,
    CIRCULAR_TEMPLATE_DIAMETER_INCH_LABEL,
)


def validate_source_note_annotations(facts: dict[str, Any], context: str) -> None:
    """Validate explicit evidence status and exact fact targets, not source prose."""
    if "sourceNoteAnnotations" not in facts:
        return
    annotations = facts["sourceNoteAnnotations"]
    notes = facts.get("sourceNotes", [])
    if (
        not isinstance(annotations, list) or not annotations
        or not isinstance(notes, list) or len(annotations) != len(notes)
    ):
        raise ValueError(f"{context}.sourceNoteAnnotations must match sourceNotes")
    for annotation in annotations:
        if (
            not isinstance(annotation, dict) or set(annotation) != {"status", "targets"}
            or annotation["status"] not in ("context", "needs-verification", "reviewed-resolution")
            or not isinstance(annotation["targets"], list)
        ):
            raise ValueError(f"{context}.sourceNoteAnnotations has an invalid annotation")
        seen: set[tuple[str, int]] = set()
        for target in annotation["targets"]:
            if not isinstance(target, dict) or set(target) != {"field", "index"}:
                raise ValueError(f"{context}.sourceNoteAnnotations has an invalid target")
            field, index = target["field"], target["index"]
            if (
                field not in ("requirements", "effects", "restrictions", "clarifications")
                or type(index) is not int or index < 0
                or not isinstance(facts.get(field), list)
                or index >= len(facts[field])
                or not isinstance(facts[field][index], str)
                or (field, index) in seen
            ):
                raise ValueError(f"{context}.sourceNoteAnnotations has an unknown fact target")
            seen.add((field, index))


MAINTAINED_REFERENCE_KINDS = frozenset(
    {
        "skill",
        "equipment",
        "weapon",
        "weapon-property",
        "ammunition",
        "trait",
        "state",
        "hacking-program",
        "attribute",
        "term",
        "rule",
    }
)
DISPLAY_FORMS = frozenset({"plural"})
DISTANCE_UNITS = frozenset({"cm", "inch"})
DISTANCE_CENTIMETERS_PER_INCH = Decimal("2.5")
_REVIEW_REASON_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_DISTANCE_PATTERN = re.compile(
    r"^distance:(?P<value>[+-]?(?:\d+(?:\.\d+)?|\.\d+)):(?P<unit>cm|inch)$"
)
_UNMARKED_DISTANCE_PATTERN = re.compile(
    r"(?<![\w.])[+-]?\d+(?:\.\d+)?\s*(?:cm\b|inches?\b|[\"″])",
    re.IGNORECASE,
)
_TOKEN_DELIMITER_PATTERN = re.compile(r"\\\[\[|\[\[|\]\]")


def _number(value: Decimal) -> int | float:
    integral = value.to_integral_value()
    if value == integral:
        return int(integral)
    return float(value)


def _parse_distance(body: str, context: str) -> dict[str, Any] | None:
    if body == "template-diameter:circular":
        return {
            "type": "distance",
            "centimeters": CIRCULAR_TEMPLATE_DIAMETER_CM,
            "physical_inches": CIRCULAR_TEMPLATE_DIAMETER_INCH_LABEL,
            "positive_sign": False,
        }
    match = _DISTANCE_PATTERN.fullmatch(body)
    if match is None:
        if body.startswith("distance:"):
            raise ValueError(
                f"{context}: distance token must use [[distance:<number>:cm|inch]]"
            )
        return None
    raw_value = match.group("value")
    try:
        value = Decimal(raw_value)
    except InvalidOperation as exc:  # pragma: no cover - guarded by the regex
        raise ValueError(f"{context}: invalid distance value {raw_value!r}") from exc
    if value < 0:
        raise ValueError(f"{context}: distance values must be nonnegative")
    centimeters = (
        value
        if match.group("unit") == "cm"
        else value * DISTANCE_CENTIMETERS_PER_INCH
    )
    return {
        "type": "distance",
        "centimeters": _number(centimeters),
        "positive_sign": raw_value.startswith("+"),
    }


def _parse_review_needed(body: str, context: str) -> dict[str, Any] | None:
    prefix = "review-needed:"
    if not body.startswith(prefix):
        return None

    payload = body[len(prefix) :]
    reason, separator, display_text = payload.partition("|")
    reason = reason.strip()
    if not reason:
        raise ValueError(f"{context}: review-needed token must include a reason")
    if not _REVIEW_REASON_PATTERN.fullmatch(reason):
        raise ValueError(
            f"{context}: review-needed reason must be a lowercase kebab-case code"
        )

    token: dict[str, Any] = {"type": "review-needed", "reason": reason}
    if separator:
        display_text = display_text.strip()
        if not display_text:
            raise ValueError(
                f"{context}: review-needed display text must not be empty"
            )
        if "[[" in display_text or "]]" in display_text:
            raise ValueError(
                f"{context}: review-needed display text must not contain token delimiters"
            )
        token["text"] = display_text
    return token


def _parse_reference(body: str, context: str) -> dict[str, Any]:
    target_text, separator, display_text = body.partition("|")
    target_text = target_text.strip()
    if separator:
        display_text = display_text.strip()
        if not display_text:
            raise ValueError(f"{context}: maintained-text display text must not be empty")
        if "[[" in display_text or "]]" in display_text:
            raise ValueError(
                f"{context}: maintained-text display text must not contain token delimiters"
            )
    else:
        display_text = ""

    display_form = None
    for form in DISPLAY_FORMS:
        suffix = f":{form}"
        if target_text.endswith(suffix):
            display_form = form
            target_text = target_text[: -len(suffix)]
            break

    kind, separator, _ = target_text.partition(":")
    if not separator or kind not in MAINTAINED_REFERENCE_KINDS:
        raise ValueError(
            f"{context}: unsupported maintained-text reference namespace {kind!r}; "
            f"expected one of {sorted(MAINTAINED_REFERENCE_KINDS)}"
        )
    validate_typed_domain_id(
        target_text,
        expected_domain=kind,
        context=f"{context} maintained-text target",
    )
    token: dict[str, Any] = {"type": "reference", "target": target_text}
    if display_form is not None:
        token["display_form"] = display_form
    if display_text:
        token["display_text"] = display_text
    return token


def parse_maintained_text(value: str, *, context: str = "maintained text") -> list[dict[str, Any]]:
    """Parse maintained inline tokens while preserving ordinary text verbatim.

    ``[[skill:jump]]`` references a semantic rules identity. ``:plural`` is a
    supported display-form suffix and ``|Custom text`` overrides the visible label.
    ``[[distance:2:inch]]`` stores a typed distance that the browser can render in
    the active cm/in preference. ``[[template-diameter:circular]]`` uses the
    shared official physical labels, not the gameplay conversion.
    ``[[review-needed:reason|Text]]`` marks reviewed
    ambiguity explicitly without choosing a semantic target. A literal opening token
    delimiter is escaped as ``\\[[``.
    """

    if not isinstance(value, str):
        raise ValueError(f"{context}: maintained text must be a string")

    tokens: list[dict[str, Any]] = []
    buffer: list[str] = []

    def flush() -> None:
        if buffer:
            tokens.append({"type": "text", "text": "".join(buffer)})
            buffer.clear()

    index = 0
    while index < len(value):
        # Find delimiters without visiting every prose character in Python.
        # Escaped openings retain precedence over unescaped openings.
        match = _TOKEN_DELIMITER_PATTERN.search(value, index)
        if match is None:
            buffer.append(value[index:])
            break
        if match.start() > index:
            buffer.append(value[index:match.start()])
        index = match.start()
        if match.group() == r"\[[":
            end = value.find("]]", index + 3)
            if end < 0:
                buffer.append("[[")
                index += 3
            else:
                buffer.append(value[index + 1 : end + 2])
                index = end + 2
            continue
        if match.group() == "[[":
            flush()
            end = value.find("]]", index + 2)
            if end < 0:
                raise ValueError(f"{context}: unclosed maintained-text token")
            body = value[index + 2 : end].strip()
            if not body:
                raise ValueError(f"{context}: maintained-text token must not be empty")
            token = _parse_review_needed(body, context)
            if token is None:
                token = _parse_distance(body, context)
            tokens.append(token if token is not None else _parse_reference(body, context))
            index = end + 2
            continue
        raise ValueError(f"{context}: unmatched maintained-text closing delimiter")
    flush()
    return tokens


def maintained_text_fields(document: dict[str, Any]) -> Iterator[tuple[str, str]]:
    """Yield every maintained editorial text field in one curated rules document."""

    for index, skill_type in enumerate(document.get("skillTypes", [])):
        descriptions = skill_type.get("descriptions") if isinstance(skill_type, dict) else None
        if not isinstance(descriptions, dict):
            continue
        for form in ("singular", "plural"):
            value = descriptions.get(form)
            if isinstance(value, str):
                yield f"skillTypes[{index}].descriptions.{form}", value

    for index, label in enumerate(document.get("labels", [])):
        if isinstance(label, dict) and isinstance(label.get("description"), str):
            yield f"labels[{index}].description", label["description"]

    for component_index, component in enumerate(
        document.get("scenarioComponents", {}).get("definitions", [])
    ):
        payload = component.get("payload", {})
        if not isinstance(payload, dict):
            continue
        condition = payload.get("condition", {})
        if isinstance(condition, dict) and isinstance(condition.get("text"), str):
            yield (
                f"scenarioComponents.definitions[{component_index}].payload.condition.text",
                condition["text"],
            )
        if component.get("kind") == "objective":
            if isinstance(payload.get("name"), str):
                yield (
                    f"scenarioComponents.definitions[{component_index}].payload.name",
                    payload["name"],
                )
            for award_index, award in enumerate(payload.get("awards", [])):
                condition = award.get("condition", {})
                if isinstance(condition, dict) and isinstance(condition.get("text"), str):
                    yield (
                        f"scenarioComponents.definitions[{component_index}].payload.awards[{award_index}].condition.text",
                        condition["text"],
                    )

    for index, record in enumerate(document.get("records", [])):
        if not isinstance(record, dict):
            continue
        summary = record.get("summary")
        if isinstance(summary, str):
            yield f"records[{index}].summary", summary
        facts = record.get("facts")
        if not isinstance(facts, dict):
            continue
        for note_index, note in enumerate(facts.get("sourceNotes", [])):
            if isinstance(note, str):
                yield f"records[{index}].facts.sourceNotes[{note_index}]", note
        mission = facts.get("mission") if record.get("kind") == "scenario" else None
        if isinstance(mission, dict):
            fixed_setup = mission.get("fixedSetup")
            if isinstance(fixed_setup, dict):
                for dep_index, deployment in enumerate(fixed_setup.get("deployments", [])):
                    if isinstance(deployment, dict) and isinstance(
                        deployment.get("description"), str
                    ):
                        yield (
                            f"records[{index}].facts.mission.fixedSetup.deployments"
                            f"[{dep_index}].description",
                            deployment["description"],
                        )
            for profile_index, profile in enumerate(mission.get("localProfiles", [])):
                if not isinstance(profile, dict):
                    continue
                base = f"records[{index}].facts.mission.localProfiles[{profile_index}]"
                for field in ("skills", "weapons", "characteristics", "notes"):
                    for text_index, text in enumerate(profile.get(field, [])):
                        if isinstance(text, str):
                            yield f"{base}.{field}[{text_index}]", text
                for field in ("activeTree", "reactiveTree"):
                    for node_index, node in enumerate(profile.get(field, [])):
                        if isinstance(node, dict):
                            for key in ("text", "spanishReading"):
                                if isinstance(node.get(key), str):
                                    yield f"{base}.{field}[{node_index}].{key}", node[key]
            for key in (
                "sides", "objectives", "rules", "endConditions", "sourceIssues",
                "victoryConditions",
            ):
                components = mission.get(key)
                if not isinstance(components, list):
                    continue
                for component_index, component in enumerate(components):
                    if not isinstance(component, dict):
                        continue
                    base = f"records[{index}].facts.mission.{key}[{component_index}]"
                    for text_key in ("name", "description"):
                        text = component.get(text_key)
                        if isinstance(text, str):
                            yield f"{base}.{text_key}", text
                    paragraphs = component.get("paragraphs", [])
                    if isinstance(paragraphs, list):
                        for paragraph_index, text in enumerate(paragraphs):
                            if isinstance(text, str):
                                yield f"{base}.paragraphs[{paragraph_index}]", text
                    condition = component.get("condition")
                    if isinstance(condition, dict) and isinstance(condition.get("text"), str):
                        yield f"{base}.condition.text", condition["text"]
                    awards = component.get("awards", [])
                    if isinstance(awards, list):
                        for award_index, award in enumerate(awards):
                            condition = award.get("condition") if isinstance(award, dict) else None
                            if isinstance(condition, dict) and isinstance(
                                condition.get("text"), str
                            ):
                                yield (
                                    f"{base}.awards[{award_index}].condition.text",
                                    condition["text"],
                                )
        for key in ("requirements", "effects", "restrictions", "clarifications", "rules"):
            values = facts.get(key)
            if not isinstance(values, list):
                continue
            for value_index, text in enumerate(values):
                if isinstance(text, str):
                    yield f"records[{index}].facts.{key}[{value_index}]", text
        basis = facts.get("basis")
        if isinstance(basis, str):
            yield f"records[{index}].facts.basis", basis
        terminology = facts.get("terminology")
        if isinstance(terminology, list):
            for term_index, term in enumerate(terminology):
                if isinstance(term, dict) and isinstance(term.get("meaning"), str):
                    yield (
                        f"records[{index}].facts.terminology[{term_index}].meaning",
                        term["meaning"],
                    )
        levels = facts.get("levels")
        if isinstance(levels, list):
            for level_index, level in enumerate(levels):
                if not isinstance(level, dict):
                    continue
                requirement = level.get("requirement")
                if isinstance(requirement, str):
                    yield (
                        f"records[{index}].facts.levels[{level_index}].requirement",
                        requirement,
                    )
                for key in ("bonuses", "effects"):
                    values = level.get(key)
                    if not isinstance(values, list):
                        continue
                    for value_index, text in enumerate(values):
                        if isinstance(text, str):
                            yield (
                                f"records[{index}].facts.levels[{level_index}]"
                                f".{key}[{value_index}]",
                                text,
                            )


def validate_maintained_text_syntax(document: dict[str, Any]) -> None:
    """Validate token syntax in every maintained editorial field of one document."""

    for context, text in maintained_text_fields(document):
        tokens = parse_maintained_text(text, context=context)
        literal_text = "".join(
            token.get("text", "")
            for token in tokens
            if token["type"] in {"text", "review-needed"}
        )
        match = _UNMARKED_DISTANCE_PATTERN.search(literal_text)
        if match is not None:
            raise ValueError(
                f"{context}: distance literal {match.group(0)!r} must use a "
                "[[distance:<number>:cm|inch]] token"
            )


def maintained_text_targets(value: str, *, context: str = "maintained text") -> set[str]:
    """Return semantic reference targets from one maintained text value."""

    return {
        token["target"]
        for token in parse_maintained_text(value, context=context)
        if token["type"] == "reference"
    }
