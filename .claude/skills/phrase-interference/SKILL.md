---
name: phrase-interference
description: Exhaustive check that the phrases in res/phonics/duo_yin_zi/phrases.txt keep their readings when two of them overlap in a running text (处分 + 分外 in 处分外), shaped with HarfBuzz on the built fonts. Use after a change to phrases.txt, the default reading of a character that appears in a phrase, phrase_source.py, make_pattern_table.py, or the rclt code in src/refactored/tables/gsub_table_generator.py, and when asked whether one phrase rule can break another, why a word reads wrong inside a sentence but right alone, or to check phrase interference.
---

<!-- cspell:words rclt uharfbuzz otfcc oneline worktrees -->

# phrase-interference

The fonts change a character's reading inside a listed phrase with `rclt` rules. The other checks in this repository shape each phrase alone (`phrase_check.py`, yomilint `context/phrase`) or between two filler characters (`context/phrase-in-sentence`). A reader meets phrases next to each other, and there one rule can stop another. This check shapes every way two listed phrases can overlap.

## The property

**When every listed phrase that occurs in a text agrees on the reading of each character, the font shows those readings, and the default reading for every character no phrase covers.**

Harm when it breaks: a learner reads a word with the wrong pinyin although `phrases.txt` lists the word correctly, and no other check notices.

Details of the statement:

- A phrase inside a longer listed phrase of the same text is overruled by the longer one (着手 inside 背着手). `phrase_source.classify` implements it: a nested phrase whose reading disagrees with the longer phrase goes into one family with it (`containment_pairs`).
- When two phrases that are not nested disagree on a shared character (挨着 `āi/zhe` and 着凉 `zháo/liáng` in 挨着凉), the text has no agreed reading. It is counted as `ambiguous` and is not checked.
- Only characters with more than one reading in `outputs/merged-mapping-table.txt` are compared.

## Scope and what a pass means

Every text below is shaped on both built fonts. Nothing is sampled.

- each phrase of `phrases.txt` alone
- each text made of two phrases where the end of one is the start of the other (处分 + 分外 gives 处分外), a phrase overlapped with itself included

At the sync commit that is 2,249 phrases and 12,248 texts: 8,118 checked and 4,130 ambiguous.

Not covered: three or more phrases chained, phrases that only touch without sharing a character, words that are not in `phrases.txt`, the ambiguous texts, and any shaper other than the HarfBuzz the project's `uharfbuzz` ships. A pass says nothing about those. This is an exhaustive check of a bounded set of texts on the real fonts, not a proof over all texts. No verifier runs on this Python code and on a compiled GSUB table, so the real artifact is shaped with generated inputs instead of a hand-written model of GSUB.

## Run it

From the repository root (the worktree root in `.claude/worktrees/*`). About 25 seconds.

```bash
sh .claude/skills/phrase-interference/scripts/run.sh
```

It builds `han_serif` and `handwritten` from the working tree, uncommitted edits included, into `.claude/tmp/phrase-interference/<time>/` (gitignored) and runs `scripts/check.py --fonts <that dir>`. Options after `run.sh` go to `check.py` (`--limit N`, `--styles han_serif`). To check fonts that are already built, for example a `verify` run, call `check.py --fonts "$RUN/build/head"` directly.

The build reads `outputs/`. After a change to `phrases.txt`, `overwrite.txt` or the generation scripts, regenerate first (the commands are in `CLAUDE.md`), otherwise the fonts show the old rules.

Afterwards run `git status --short`. If it lists tracked `tmp/json` files, run `git checkout -- tmp/json`.

## Read the result

One line per font, then the comparison with the known findings:

```text
han_serif: 2249 phrases, 4130 ambiguous, 8118 checked, 0 violations
handwritten: 2249 phrases, 4130 ambiguous, 8118 checked, 0 violations
known findings still violated: 0
RESULT: OK (no violation beyond the known findings)
```

- `RESULT: OK`, exit 0: the violations are exactly the ones in `known-findings.tsv`. Your change added none and fixed none.
- `RESULT: CHANGED`, exit 1: a list of `NEW violations`, a list of known findings that now read right, or both. Each new violation is one sentence, for example: `处分外: holds 处分 chǔ/fèn (multi, lookup_rclt_1) and 分外 fèn/wài (single, lookup_rclt_0). They agree, so it should read chǔ/fèn/wài, but the font shows chù/fèn/wài.` (this text broke before the rules took one-glyph inputs; see below)
- Exit 2: no font at the path, or `phrases.txt` fails `phrase_source.check`. Fix that first.

### The known findings

`known-findings.tsv` holds no text: the fonts keep the property in every text of the scope. If a change brings a violation back, record it with `--write-known` only after the operator decided, as below.

How the rules avoid the interference, in the code's terms:

1. The three lookups run one after another over the whole text: `lookup_rclt_0` (single), then `lookup_rclt_1` (multi), then `lookup_rclt_2` (overlap) (`_make_lookup_order`). Inside a lookup the shaper walks the text one rule input at a time, and at each position the first rule that matches applies.
2. Every rule's input is the one glyph it changes (`inputBegins` = the changed position, `inputEnds` = that + 1). A single phrase gives one rule (`_make_rclt0_feature`). A multi or overlap phrase gives one rule per changed character, with the rest of the phrase as backtrack and lookahead (`_phrase_rules`, called by `_make_rclt1_feature` and `_make_rclt2_feature`). So no rule consumes a character that another rule starts on (乐曲 + 曲子 in 乐曲子).
3. A context position of a multi or overlap rule matches the original glyph and the glyph of the reading that phrase gives the character there. A character that an agreeing rule already changed, in an earlier lookup or earlier in the same walk, still counts as context (处分 + 分外 in 处分外: 分外 changes 分 to `fèn` in `lookup_rclt_0`, and the rule for 处 in `lookup_rclt_1` accepts that glyph). Context positions where the phrase keeps the default reading match only the original glyph, as in every single rule.
4. The input matches only the original glyph. A character that already shows a reading, set by an earlier rule or chosen with an IVS selector, is never replaced.
5. A nested phrase is overruled because the longer phrase's rules come first (`phrase_source.rule_order`) and sit on every position the nested phrase changes: a substitution where the longer phrase changes the character, an `ignore` rule where it keeps the default (背着手). `phrase_source._rule_for` stops generation for a family where neither holds. Only phrases whose readings disagree form a family. A nested phrase that agrees with the longer one stays in single or multi, possibly in an earlier lookup than the longer phrase, and item 3 keeps the longer phrase's rules matching (强嘴 in `lookup_rclt_0`, 强嘴拗舌 in `lookup_rclt_1`).

Before this shape (the sync commit `3ceee80`) a multi or overlap rule consumed every character from its first to its last change and matched only original glyphs, and the fonts broke the property in 366 texts: 323 single with multi, 14 multi with multi, 29 with an overlap-family phrase.

### A new violation: bug or modeling error

Check in this order.

1. **Stale outputs.** Run `python -m pytest tests/unit/data/test_pattern_table_consistency.py -q`. If it fails, regenerate and rerun.
2. **Expectation.** Shape the text yourself: `python .claude/skills/verify/scripts/shape.py --font <dir>/han_serif.ttf 处分外`. Compare with the readings of both phrases in `phrases.txt`. If the font shows what the phrases say, `check.py` is wrong (how it finds occurrences, the nesting rule, or the default reading); fix the script, not the fonts.
3. **Cause.** If the font really shows another reading, it is a real violation.
   - After a `phrases.txt` change: the new phrase stops, or is stopped by, a listed phrase it overlaps. This is a data policy fork. Put it to the operator with `AskUserQuestion` (keep the phrase and record the finding, drop or reword the phrase), as `CLAUDE.md` requires.
   - After a code change to the covered files: the change made rules interfere more. Treat it as a regression of that change.
4. Known findings that now read right are good news. Confirm one with `shape.py`, then update the record.

Update `known-findings.tsv` only with `check.py --fonts <dir> --write-known`, never by hand, and only after the operator decided about new violations or after you confirmed the fixed ones. Say in the PR body how the count changed.

## What it covers, and keeping it in step

Sync commit: `3ceee80` (master, 2026-12-05). At this commit the check and this file describe the code.

| Covered | What the check relies on |
| --- | --- |
| `res/phonics/duo_yin_zi/phrases.txt`, `outputs/merged-mapping-table.txt` | the phrases, their readings, and each character's default reading (data; changes move the counts and the known findings) |
| `res/phonics/duo_yin_zi/scripts/phrase_source.py`: `classify`, `containment_pairs`, `rule_order`, `derive_overlap`, `_rule_for`, `_inner_marks` | a nested phrase whose reading disagrees is overruled by the longer one; rules are ordered longest first; every position a nested phrase changes is one the longer phrase changes or marks `ignore`; a nested phrase that agrees forms no family and relies on context that matches the reading glyph |
| `res/phonics/duo_yin_zi/scripts/make_pattern_table.py`: `make_single_table`, `compress_single_table`, `make_multi_table`, `make_overlap_table` | one rule per phrase with a non-default reading |
| `src/refactored/tables/gsub_table_generator.py`: `_make_rclt0_feature`, `_make_rclt1_feature`, `_make_rclt2_feature`, `_phrase_rules`, `_make_lookup_order` | one-glyph inputs that match only the original glyph; context that also matches the phrase's reading glyph; the order `lookup_rclt_0`, `_1`, `_2` |
| `.claude/skills/reading-triage/scripts/phrase_check.py`: `Shaper`, `build` | building the fonts and decoding a shaped glyph to a reading |

See what changed since the sync commit:

```bash
git log --oneline 3ceee80..HEAD -- res/phonics/duo_yin_zi/scripts src/refactored/tables/gsub_table_generator.py .claude/skills/reading-triage/scripts/phrase_check.py
```

- Data-only changes (`phrases.txt`, readings) need a run, not a sync.
- If that log lists commits, read them against the table. When a row no longer holds (a fourth lookup, inputs longer than one glyph, a different nesting rule), update `check.py`, the mechanism above, and this table, then rerun.
- Move the sync commit forward only after you confirmed, at the new commit, that the table and the mechanism describe the code and the run ends as you expect. `/maintain-formal-verification-skill` does this pass.

## Shown to fail

Each part of the property was seen failing on a broken copy of the code, then passing again after the change was dropped. The first two rows were run at the sync commit and again on the one-glyph-input rules; the counts are from the second run.

| Broken variant | Result |
| --- | --- |
| `_make_rclt0_feature`: `inputBegins: 0`, `inputEnds: len(match_cids)` (a single rule consumes its whole phrase) | 198 new violations, e.g. 一哄而起哄 shows `hǒng` for the second 哄 |
| `phrase_source.rule_order`: shortest phrase first, then `make_pattern_table.py` | 1 new violation, a phrase alone: 背着手 shows `zhuó` (the `ignore` rule comes after the 着手 rule). At the sync commit it was 5; agreeing nested phrases no longer depend on the order |
| `_phrase_rules`: a context position matches only the original glyph | 465 new violations, phrases alone among them: 一哄而上 shows `hǒng`, because the rule for 哄 no longer accepts the changed 一 before it |
