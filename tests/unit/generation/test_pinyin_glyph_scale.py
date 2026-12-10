"""Characterization tests for the scale matrix of pinyin letter references.

otfccbuild v0.9.6 / v0.10.4 keep glyphs whose references have ``a == d``
(verified with a full serif build), so no ``DELTA_4_REFLECTION`` offset is
needed: the pinyin letters must be scaled uniformly.
"""

from mengshen.generation import pinyin_glyphs


def test_pinyin_letters_are_scaled_uniformly(compose):
    letters, _ = compose({"nǐ"})

    references = letters["ni3"]
    assert references
    for ref in references:
        assert ref["a"] == ref["d"]
        assert ref["a"] > 0


def test_no_reflection_delta_offset_constant():
    assert not hasattr(pinyin_glyphs, "DELTA_4_REFLECTION")
