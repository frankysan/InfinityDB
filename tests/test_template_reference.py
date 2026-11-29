"""Shared/Direct/Impact Template source and normal-browser parity (VD-0021)."""
from __future__ import annotations

import hashlib
import re
from typing import Any
from zipfile import ZipFile

import pytest
from reference_acceptance_support import (
    FAQ_LABEL,
    FAQ_PIN,
    PDF_LABEL,
    PIN,
    WIKI,
    WIKI_PIN,
    api,
    browse,
    pdf_pages,
    published,
    records,
    selected_pdf,
)
from test_verify_ammunition_publication_browser import browser as browser

from tools.research.wiki_archive_members import resolve_page_member


def test_template_conditions_match_pinned_pdf_wiki_and_faq(
    require_source_files, reference_pdf_layout: str,
) -> None:
    pdf = selected_pdf(PDF_LABEL, PIN, layout=reference_pdf_layout)
    faq = selected_pdf(FAQ_LABEL, FAQ_PIN, layout=reference_pdf_layout)
    if pdf is None or faq is None:
        pytest.skip(f"Pinned Core/FAQ PDFs unavailable in {reference_pdf_layout} layout")
    require_source_files(WIKI)
    pages = pdf_pages((43, 44, 45, 46, 47, 49), pdf_path=pdf)
    for page, phrases in {
        43: ("main target", "automatically considered a failure", "half their width"),
        44: ("that shot is cancelled", "other shots", "can still declare aros",
             "use is still consumed", "only the main", "+3 mod"),
        45: ("every trooper involved", "do not require a bs roll", "only some of them",
             "must be placed", "any active trooper"),
        46: ("a single normal ph", "will not be affected"),
        47: ("independently", "main target", "targetless", "single roll"),
        49: ("blast focus", "total cover", "within the area of effect"),
    }.items():
        for phrase in phrases:
            assert phrase in pages[page], (page, phrase)
    assert hashlib.sha256(WIKI.read_bytes()).hexdigest() == WIKI_PIN
    with ZipFile(WIKI) as archive:
        for member, revision in {"Template_Weapons_and_Equipment": 3880,
                                 "Direct_Template_Weapons": 3881,
                                 "Impact_Template_Weapons": 3782}.items():
            assert re.search(r'"wgRevisionId"\s*:\s*' + str(revision),
                             archive.read(resolve_page_member(archive, member)).decode("utf-8"))
    assert hashlib.sha256(faq.read_bytes()).hexdigest() == FAQ_PIN
    import pymupdf
    with pymupdf.open(faq) as document:
        # File page 1 is the cover; printed FAQ page 1 is file page 2.
        first = " ".join(str(document[1].get_text("text")).casefold().split())
    assert "corners" in first and "secondary targets" in first


def test_template_procedures_and_source_identity_reach_api() -> None:
    current = records()
    for identity, path in {
        "rule:template-weapons-and-equipment": "/api/rules/template-weapons-and-equipment",
        "trait:direct-template": "/api/traits/direct-template",
        "trait:impact-template": "/api/traits/impact-template",
    }.items():
        published(identity, path, current[identity])
    search = api("/api/search?q=Template+Weapons+and+Equipment")
    assert any(item.get("href") == "/rules/template-weapons-and-equipment"
               for item in search["items"])
    for slug in ("direct-template", "impact-template"):
        assert current[f"trait:{slug}"]["facts"]["sourceIdentity"]["prefixes"] == [
            ("Direct" if slug == "direct-template" else "Impact") + " Template (",
        ]
    shared = current["rule:template-weapons-and-equipment"]["facts"]
    dimensions = shared["templateDimensions"]
    assert [(row["name"], row["dimension"], row["millimeters"], row["inches"])
            for row in dimensions] == [
        ("Circular Template", "diameter", 120, 4.7),
        ("Large Teardrop Template", "length", 260, 10.2),
        ("Small Teardrop Template", "length", 212, 8.3),
    ]
    assert "measuredWidthMillimeters" not in dimensions[0]
    assert dimensions[1]["measuredWidthMillimeters"] == 104.65
    assert dimensions[1]["estimatedNominalWidthMillimeters"] == 105
    assert dimensions[1]["estimatedHeadShape"] == "near-circular"
    assert dimensions[2]["measuredWidthMillimeters"] == 59.68
    assert dimensions[2]["estimatedNominalWidthMillimeters"] == 60
    assert dimensions[2]["estimatedHeadShape"] == "elliptical"
    assert dimensions[2]["estimatedHeadLengthMillimeters"] == [75, 80]
    text = " ".join(shared["requirements"] + shared["effects"] + shared["restrictions"])
    for phrase in ("affects no game element", "neither a PS value nor an imposed condition",
                   "Other shots", "cancelled shot", "Disposable", "every Trooper",
                   "+3", "Saving Roll"):
        assert phrase in text
    direct = current["trait:direct-template"]["facts"]
    assert any("corners" in s and "firing Trooper" in s for s in direct["restrictions"])
    assert any("skill:intuitive-attack" in s and "attribute:wip" in s
               for s in direct["clarifications"])
    impact = current["trait:impact-template"]["facts"]
    assert any("single" in s and "separately" in s for s in impact["clarifications"])
    assert any("trait:targetless" in s and "skill:speculative-attack" in s
               for s in impact["clarifications"])


@pytest.mark.parametrize("width", (1440, 390, 320))
def test_template_catalogs_links_and_conditional_prose(browser: Any, width: int) -> None:
    browse(browser, width, "rules", "template-weapons-and-equipment",
           "rule:template-weapons-and-equipment",
           ("affects no game element", "neither a PS value nor an imposed condition",
            "Other shots", "every Trooper", "Critical", "Blast Focus",
            "Template types and dimensions", "12 cm / 4.7″ diameter",
            "26 cm / 10.2″ length", "21.2 cm / 8.3″ length",
            "104.65 mm measured width", "59.68 mm measured width",
            "not official outline specifications", "elliptical", "75–80 mm"),
           ("/traits/direct-template", "/traits/impact-template"))
    browse(browser, width, "traits", "direct-template", "trait:direct-template",
           ("cannot fire around corners", "normally unopposed", "One unopposed",
            "Intuitive Attack", "Main Target"),
           ("/rules/template-weapons-and-equipment", "/skills/intuitive-attack"))
    browse(browser, width, "traits", "impact-template", "trait:impact-template",
           ("Compare that same Roll separately", "single", "Targetless", "Speculative Attack"),
           ("/rules/template-weapons-and-equipment", "/skills/speculative-attack"))
