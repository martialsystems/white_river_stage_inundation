# Copyright (c) 2026 Martial Systems LLC

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
README = (ROOT / "README.md").read_text(encoding="utf-8")
LICENSE = (ROOT / "LICENSE").read_text(encoding="utf-8")


def test_license_mit_and_readme_lead() -> None:
    assert LICENSE.lstrip().startswith("MIT + NO CLAUDE License (MITNC-1.0)")
    assert "All rights reserved" not in README
    assert "03351000" in README
    assert "HAND" in README
    assert "P(sfha | hydro)" in README
    assert "not water at 11 ft" in README
    assert "721.51" in README
    assert "drain-to-reach" in README
    assert "1.09" in README
    assert "21.18" in README
    assert "three_wet_crest_2026-08-15.png" in README
    assert "leftover SFHA" in README
    assert "interview_note.pdf" in README
    assert "https://github.com/martialsystems/indiana_flood_completion" in README
    assert "https://gist.github.com/martialsystems/16584e78d079666f7e8994b4cc6158be" in README
    assert "## Summary" in README
    assert "white_river_fim_compare" in README
    assert "logs/nora_live/three_wet.png" in README
    assert "three_wet_crest_2026-08-15.png" in README
    assert "gitignored" in README
    assert "![Figure 1" in README
    assert "![Figure 2" in README
    assert ".venv/bin/python -m pytest tests -q" in README
