# Phrase readings

A polyphone inside a known word shows the word's reading instead of its default: 银行 shows háng on 行, 大腹便便 shows pián twice. Every word in `res/phonics/duo_yin_zi/phrases.txt` is a promise of what the reader sees. The generator files each word into one of three `rclt` lookups: single (`lookup_rclt_0`, one character changes), multi (`lookup_rclt_1`, two or more change), and overlap (`lookup_rclt_2`, a word inside another word with a different reading).

## Sub-features

- `phrase-single` changes one character of the word (银行 → 行 háng).
- `phrase-multi` changes two or more characters (大腹便便 → pián/pián).
- `phrase-overlap` keeps a longer word's reading over a shorter word inside it (着手 zhuó versus 背着手 zhe).
- `phrase-all` covers every word of base and head `phrases.txt` with no newly broken word.

## How to get to it (user POV)

- Type a word from `phrases.txt` in any app using either font.
- Type that word inside a longer sentence.

## Driving it with shape.py and phrase_check.py

Preconditions:

- Baseline preconditions in `README.md` hold.
- Expected readings come from `phrases.txt`: `grep -E '^(银行|大腹便便|着手|背着手):' res/phonics/duo_yin_zi/phrases.txt`. If `银行` is absent, it is still in `outputs/duoyinzi_single.txt` (`[... 银~]`); otherwise pick words with `python .claude/skills/phrase-pattern/scripts/where.py <word>`, which names the table a word is in.

- **Every phrase, base versus head.** The launch already ran it. In `$RUN/evidence/phrase_check.txt`, each style's `phrases:` line reads `newly broken 0`, numGlyphs is unchanged (or changed only as intended), and the run ends `RESULT: OK`. A broken word prints `BROKEN <word> exp=... got=...`.
- **One word per table.** Run `python .claude/skills/verify/scripts/shape.py --font "$RUN/build/head/han_serif.ttf" --font "$RUN/build/head/handwritten.ttf" --expect 银行=yín/háng --expect 大腹便便=dà/fù/pián/pián --expect 着手=zhuó/shǒu --expect 背着手=bèi/zhe/shǒu --out "$RUN/evidence/phrases.json" 2> "$RUN/evidence/phrases.txt"`. Exit 0 and eight `PASS` lines.
- **In running text.** Shape the word inside a sentence. Run `python .claude/skills/verify/scripts/shape.py --font "$RUN/build/head/han_serif.ttf" --expect 我去银行=wǒ/qù/yín/háng`. One `PASS` line.
- **A changed word.** For the word the change is about, add `--extra <file of "word: r/r" lines>` or `--chars <chars>` to a `phrase_check.py compare --base "$RUN/build/base" --head "$RUN/build/head"` run, and confirm it is listed under `fixed:` or passes in shape.py.
- **Rendered report.** For words that fail in both builds, run `(cd tools/yomilint && python -m yomilint check "$RUN/build/head/han_serif.ttf" --spec mengshen.toml --select context/ --format html) > "$RUN/evidence/context-han_serif.html"`. It draws expected and actual glyphs side by side.

## Gotchas

- The base must be `git merge-base HEAD origin/master` after `git fetch`. A stale local `master` compares against old data and reports thousands of `fixed` words and a glyph count change.
- `phrase_check.py` exits 1 on any glyph count change. Pass `--allow-glyph-change` only when the change adds or removes readings on purpose, and say so in the proof.
- `phrase_check.py` compares only characters with several readings. `shape.py` compares every character. Expectations for shape.py need the single-reading characters too.
- `where.py`, `sim_regress.py` and Font Studio's GSUB check predict readings from the tables. Only shaping the built font proves them.
- A selector after a character overrides context: `银行{U+E01E1}` reads yín/xíng. See [IVS alternates](./ivs-alternates.md).
