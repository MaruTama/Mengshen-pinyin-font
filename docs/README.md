# Documentation

Every document in this repository, grouped by who reads it.

## Using the font

- [IVS Setup Guide](guide/IVS_SETUP_GUIDE.md): choose a reading by hand with Ideographic Variation Sequences.
- [Microsoft Word Setup](guide/MICROSOFT_WORD_SETUP.md): turn on the OpenType features Word needs for phrase readings.
- [Android](guide/HOW_TO_APPLY_FONT_ON_ANDROID.md): install the font on Android with zFont.
- [Donate](guide/DONATE.md): support the project.
- [Homograph List](DUOYINZI_DICTIONARY.md): every phrase whose reading the font switches (generated).

## Building the font and editing its data

- [Build Guide](dev/BUILD.md): environment, setup, build steps, tests and development tools.
- [Docker](../docker/DOCKER.md): build both fonts in Docker (Japanese).
- [Tests](../tests/README.md): how to run the test suites (Japanese).
- [Pinyin table](../res/phonics/unicode_mapping_table/README.md): how the reading table is built from pinyin-data and `overwrite.txt`.
- [Homograph phrases](../res/phonics/duo_yin_zi/README.md): the phrase table `phrases.txt` and how it becomes the GSUB pattern tables.
- [yomilint](../tools/yomilint/README.md): the tool that checks every reading in a built font (Japanese).
- [Font Studio](../webapp/README.md): the local web app that runs the build pipeline from a browser (Japanese).

## Font format and design

- [Font Specification](spec/FONT_SPEC.md): scope, base fonts, technical notes, format constraints, terminology and references.
- [Annotation font lint design](spec/ANNOTATION_FONT_LINT_DESIGN.md): the design of yomilint (Japanese).

## Archive

Notes from early development, kept for history (Japanese). They do not describe the font as it is built now.

- [NOTE.md](archive/note2myself/NOTE.md): build errors, the choice of GSUB feature and the otfcc `inputBegins` / `inputEnds` study.
- [REFERENCE.md](archive/note2myself/REFERENCE.md): links and notes collected while researching.
- [res/fonts/NOTE.md](archive/note2myself/res/fonts/NOTE.md): early otfcc and ttx command notes.
- [res/phonics/duo_yin_zi/NOTE.md](archive/note2myself/res/phonics/duo_yin_zi/NOTE.md): early notes on polyphonic-character logic.
