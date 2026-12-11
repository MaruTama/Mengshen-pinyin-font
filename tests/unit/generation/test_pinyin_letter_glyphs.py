"""Pinyin letter glyph naming and grapheme-aware layout."""

import json

from mengshen.config import FontType, style_of
from mengshen.generation.pinyin_glyphs import compose_pinyin, load_alphabet
from mengshen.scripts.retrieve_latin_alphabet import (
    ALPHABET,
    OPTIONAL_ALPHABET,
    REQUIRED_ALPHABET,
)

LEGACY_ALPHABET = [
    "a",
    "ā",
    "á",
    "ǎ",
    "à",
    "b",
    "c",
    "d",
    "e",
    "ē",
    "é",
    "ě",
    "è",
    "f",
    "g",
    "h",
    "i",
    "ī",
    "í",
    "ǐ",
    "ì",
    "j",
    "k",
    "l",
    "m",
    "ḿ",
    "n",
    "ń",
    "ň",
    "ǹ",
    "o",
    "ō",
    "ó",
    "ǒ",
    "ò",
    "p",
    "q",
    "r",
    "s",
    "t",
    "u",
    "ū",
    "ú",
    "ǔ",
    "ù",
    "ü",
    "ǖ",
    "ǘ",
    "ǚ",
    "ǜ",
    "v",
    "w",
    "x",
    "y",
    "z",
]


def _glyph(width: float = 500.0) -> dict:
    return {"advanceWidth": width, "contours": []}


def _letters(alphabet: list[str]) -> dict:
    return {name: {"advanceWidth": 500.0, "advanceHeight": 1000.0} for name in alphabet}


def _compose(alphabet: dict, pronunciations: set[str]) -> dict:
    """The letter references of each pronunciation, in the serif style."""
    config = style_of(FontType.SERIF).metadata
    letters, _ = compose_pinyin(alphabet, config, (1000.0, 1000.0), pronunciations)
    return letters


class TestAlphabet:
    def test_legacy_letters_kept_in_order(self):
        assert [c for c in ALPHABET if c not in OPTIONAL_ALPHABET] == LEGACY_ALPHABET

    def test_precomposed_eh_letters_added(self):
        assert OPTIONAL_ALPHABET == ("ê", "ế", "ề")
        for letter in OPTIONAL_ALPHABET:
            assert letter in ALPHABET

    def test_required_alphabet_excludes_optional(self):
        assert REQUIRED_ALPHABET == LEGACY_ALPHABET

    def test_all_single_code_point(self):
        assert all(len(c) == 1 for c in ALPHABET)


class TestLoadAlphabetGlyphs:
    def test_names_from_table(self, tmp_path):
        data = {
            letter: _glyph()
            for letter in [*LEGACY_ALPHABET, "ê", "ê̄", "ế", "ê̌", "ề", "m̄", "m̀"]
        }
        path = tmp_path / "alphabet.json"
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

        names = set(load_alphabet(path))

        for expected in [
            "py_alphabet_a",
            "py_alphabet_a1",
            "py_alphabet_v",
            "py_alphabet_v3",
            "py_alphabet_m2",
            "py_alphabet_n4",
            "py_alphabet_eh",
            "py_alphabet_eh1",
            "py_alphabet_eh2",
            "py_alphabet_eh3",
            "py_alphabet_eh4",
            "py_alphabet_m1",
            "py_alphabet_m4",
        ]:
            assert expected in names
        assert all(name.isascii() for name in names)
        assert len(names) == len(data) - 1  # ü and v share py_alphabet_v


class TestGraphemeLayout:
    ALPHABET = _letters(
        [
            "py_alphabet_v3",
            "py_alphabet_e1",
            "py_alphabet_eh1",
            "py_alphabet_m1",
            "py_alphabet_n",
            "py_alphabet_g",
            "py_alphabet_h",
            "py_alphabet_z",
            "py_alphabet_o1",
        ]
    )

    def test_multi_codepoint_letter_is_one_slot(self):
        letters = _compose(self.ALPHABET, {"ê̄", "ē", "m̄"})
        eh1 = letters["eh1"]
        e1 = letters["e1"]
        m1 = letters["m1"]
        assert [r["glyph"] for r in eh1] == ["py_alphabet_eh1"]
        assert [r["glyph"] for r in m1] == ["py_alphabet_m1"]
        assert eh1[0]["x"] == e1[0]["x"] == m1[0]["x"]

    def test_multi_codepoint_inside_syllable(self):
        e_circumflex_macron = "ê̄"
        letters = _compose(self.ALPHABET, {e_circumflex_macron + "ng", "ēng"})
        assert [r["glyph"] for r in letters["eh1ng"]] == [
            "py_alphabet_eh1",
            "py_alphabet_n",
            "py_alphabet_g",
        ]
        assert [r["x"] for r in letters["eh1ng"]] == [r["x"] for r in letters["e1ng"]]

    def test_existing_syllable_positions_unchanged(self):
        refs = _compose(self.ALPHABET, {"zhōng"})["zho1ng"]
        assert [r["glyph"] for r in refs] == [
            "py_alphabet_z",
            "py_alphabet_h",
            "py_alphabet_o1",
            "py_alphabet_n",
            "py_alphabet_g",
        ]
        # Characterization: captured from the pre-grapheme implementation
        assert [r["x"] for r in refs] == [101.58, 265.38, 429.18, 592.97, 756.76]


class TestMissingLetterWarning:
    def test_letter_without_glyph_is_warned_once(self, caplog):
        alphabet = _letters(["py_alphabet_v3", "py_alphabet_n"])
        with caplog.at_level("WARNING", logger="mengshen.generation.pinyin_glyphs"):
            letters = _compose(alphabet, {"ê̄", "nê̄"})
        warnings = [r.getMessage() for r in caplog.records if r.levelname == "WARNING"]
        assert len(warnings) == 1
        assert "py_alphabet_eh1" in warnings[0]
        assert "ê̄" in warnings[0]
        # The letter is still skipped (the glyph cannot be referenced)
        assert letters["eh1"] == []

    def test_no_warning_when_all_letters_exist(self, caplog):
        alphabet = _letters(["py_alphabet_v3", "py_alphabet_n"])
        with caplog.at_level("WARNING", logger="mengshen.generation.pinyin_glyphs"):
            _compose(alphabet, {"n"})
        assert not [r for r in caplog.records if r.levelname == "WARNING"]
