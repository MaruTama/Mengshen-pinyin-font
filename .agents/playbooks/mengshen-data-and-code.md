---
extends: feature, bug-fix, refactoring
when: A change to the readings data (res/phonics/unicode_mapping_table/overwrite.txt, res/phonics/duo_yin_zi/phrases.txt) or to code under src/ in the Mengshen pinyin font.
---

# Mengshen data and code

Two terms the changes below use.

- **Rule test.** A pytest test in the style of `tests/unit/data/test_*.py`: it names the characters or phrases and the readings the change must produce, keeps long lists in a fixture file next to it (`tests/unit/data/*.tsv`), and reads the committed data and `outputs/`. Run it and see it fail before you touch the data or the code.
- **Font proof.** Regenerate in order (`make_unicode_pinyin_map_table.py`, then `make_pattern_table.py`, then `tools/make_duoyinzi_dictionary.py`; the commands are in `CLAUDE.md`), build both styles for base and head, and shape them with `.claude/skills/reading-triage/scripts/phrase_check.py` as `.claude/skills/reading-triage/SKILL.md` describes. It passes with no newly broken phrase and no unintended glyph count change.

## Changes

- **After** "Trace the affected subsystem." add: when the change turns on reading or data policy (which reading is the default, whether to drop a reading, whether to add a phrase), put the choice to the operator with `AskUserQuestion` before you design. Make a reversible implementation choice yourself and report it.
- **Before** "Delegate code-writing to a subagent" add: write the failing rule test for the data or `src/` change and commit it first.
- **In** "Verify on the matching surface." the matching surface is the built fonts: run the font proof.
- **Before** "Plan the fix." add: when the fix turns on reading or data policy, put the choice to the operator with `AskUserQuestion`. Make a reversible implementation choice yourself and report it.
- **Replace** "Skip it when the test would be expensive, integration-heavy, or unclear." with: for `overwrite.txt`, `phrases.txt` and `src/` the failing rule test always lands first; do not skip it.
- **In** "Verify on the same surface." the surface is the built fonts: run the font proof, and the phrase or character from the report now reads as expected.
- **In** "Pin the behavior contract first." write the pin as a rule test.
- **In** "Prove behavior is unchanged on the real artifact" run the font proof; `phrase_check.py` reporting no newly broken phrase and an unchanged glyph count is the equivalence check.
