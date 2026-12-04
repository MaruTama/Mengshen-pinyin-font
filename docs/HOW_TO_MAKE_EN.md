# How to make pinyin-font

## Requirements

- Display pinyin for both Simplified and Traditional Chinese
- The scope of Simplified Chinese characters is based on the *[Table of General Standard Chinese Characters](https://en.wikipedia.org/wiki/Table_of_General_Standard_Chinese_Characters)* ([通用规范汉字表](https://blogs.adobe.com/CCJKType/2014/03/china-8105.html))
- The scope of Traditional Chinese characters is based on the *[Big-5-2003](https://en.wikipedia.org/wiki/Big5)* ([五大碼-2003](https://moztw.org/docs/big5/))
- The scope of Japanese Kanji is based on the *[Jōyō_kanji](https://en.wikipedia.org/wiki/J%C5%8Dy%C5%8D_kanji)* ([常用漢字表（平成22年内閣告示第2号）](https://www.bunka.go.jp/kokugo_nihongo/sisaku/joho/joho/kijun/naikaku/kanji/))
- Hiragana (e.g.:あ) and katakana (e.g.:ア) are available

There are 16,026 characters targeted for pinyin display.

### Base Fonts

#### han-serif

The font used here is based on [Source-Han-TrueType](https://github.com/Pal3love/Source-Han-TrueType).
This is a TTF version of [Source Han Sans](https://github.com/adobe-fonts/source-han-sans)/[Source Han Serif](https://github.com/adobe-fonts/source-han-serif) with reduced file size. All required Chinese characters are included.
[M+ M Type-1's mplus-1m-medium.ttf](https://mplus-fonts.osdn.jp/about.html) is used for the pinyin part of this font.

#### handwritten

The font used here is based on [小赖字体/Xiaolai Font](https://github.com/lxgw/kose-font).
And remove Hangul characters(a960 #ꥠ ~ d7fb #ퟻ) from this font to reduce glyphs.
[SetoFontSP](https://ja.osdn.net/projects/setofont/releases/p14368) is used for the pinyin part of this font.

## Environment Requirements

### Python Environment

The Python version is managed by [uv](https://docs.astral.sh/uv/), following `.python-version` (and `pyproject.toml`'s `requires-python`).

```bash
uv python install
uv venv
```

Non-Python tool versions (Node.js, the Docker CLI, etc.) are managed by [mise](https://mise.jdx.dev/) (`.mise.toml`).

```bash
mise install
```

### External Tool Installation

#### otfcc (otfcc-rs)

The font is dumped to JSON and rebuilt with the otfcc-compatible `otfccdump` / `otfccbuild` CLI.
[caryll/otfcc](https://github.com/caryll/otfcc) v0.10.4 corrupts large GSUB alternate lookups (aalt) when writing the table ([MaruTama/otfcc-rs#5](https://github.com/MaruTama/otfcc-rs/pull/5)), so build the fixed Rust port [otfcc-rs](https://github.com/MaruTama/otfcc-rs) at a pinned commit. Its CLI is the same as caryll otfcc v0.10.4 (`--version` also prints `version 0.10.4`). The Docker image (`docker/Dockerfile`) builds the same commit.

Install Rust with [rustup](https://rustup.rs/). The toolchain (1.97.1) is pinned by otfcc-rs's `rust-toolchain.toml` and selected automatically. On Linux, `cc` is needed as the linker (on debian/ubuntu: `sudo apt-get install -y build-essential git`). Same steps on macOS and debian/ubuntu:

```shell
git clone https://github.com/MaruTama/otfcc-rs.git ~/otfcc-rs
cd ~/otfcc-rs
git checkout 9f512d836d16d4c155ceb6faf2e20d624c7b204f
cargo build --release --locked

# Put target/release first on PATH (ahead of brew's otfcc-mac64)
export PATH="$HOME/otfcc-rs/target/release:$PATH"

# Verify installation (should print the otfcc-rs paths)
which otfccdump otfccbuild
otfccdump --version
otfccbuild --version
```

Also add the `export PATH=...` line to your shell profile (e.g. `~/.zshrc`). If you installed `otfcc-mac64` with brew, you may `brew uninstall otfcc-mac64`.

#### jq

[jq](https://stedolan.github.io/jq/) can mangle the data format that you have into the one that you want with very little effort.

##### macOS

```shell
# Install Xcode by mas-cli
$ mas install 497799835
# Note: Xcode initially gets an error because the [Command line Tools:] list box is blank.
# The following solutions will fix this problem.
# Refer to [エラー：xcode-select: error: tool 'xcodebuild' requires Xcode, but active developer directory '/Library/Developer/CommandLineTools' is a command line tools instance](https://qiita.com/eytyet/items/59c5bad1c167d5addc68)

$ brew install jq
```

##### debian/ubuntu

```shell
sudo apt -y install jq
```

## Setup

### 1. Git Submodule Initialization

This project uses external Git submodules for pinyin data. You need to initialize submodules first:

```bash
# After cloning the project, initialize submodules
git submodule update --init --recursive
```

### 2. Dependencies Installation

```bash
# Install Python dependencies
pip install -e .
```

### 3. Development Environment Setup (Optional)

#### Install Development Dependencies

```bash
# Install development and testing tools
pip install -e ".[dev]"
```

#### Git Hooks (Lefthook)

For development quality management, Lefthook can be used to set up Git hooks:

```bash
# Install Lefthook (macOS)
brew install lefthook

# Install additional tools (markdownlint and cspell required)
npm install -g markdownlint-cli cspell

# Enable Git hooks
lefthook install

# Verify configuration
lefthook version
```

## Basic Build Steps

The recommended approach is using Docker.

#### Docker Version (Complete Pipeline)

Execute steps 1-5 below inside a Docker container.

```bash
cd <PROJECT ROOT>
# Generate han_serif font only
docker-compose -f docker/docker-compose.yml up pipeline-han-serif

# Generate handwritten font only
docker-compose -f docker/docker-compose.yml up pipeline-handwritten

# Generate both fonts
docker-compose -f docker/docker-compose.yml up pipeline-all
```

### 1. Make a Unicode table of the target Chinese characters (optional)

[Details](../res/phonics/unicode_mapping_table/README_EN.md)

```bash
cd res/phonics/unicode_mapping_table/
python make_unicode_pinyin_map_table.py
```

### 2. Making a polyphone dictionary (optional)

It reads the default readings in `outputs/merged-mapping-table.txt` from step 1, so run it after step 1.

[Details](../res/phonics/duo_yin_zi/README_EN.md)

```bash
cd res/phonics/duo_yin_zi/scripts/
python make_pattern_table.py
```

### 3. Dump base fonts to JSON

The glyf table is large and inconvenient for browsing, so separate from other tables.

#### Legacy Version

```bash
cd <PROJECT-ROOT>
python src/legacy/make_template_jsons.py <BASE-FONT-NAME>
# Example:
# python src/legacy/make_template_jsons.py ./res/fonts/han-serif/SourceHanSerifCN-Regular.ttf
```

#### Refactored Version

```bash
cd <PROJECT-ROOT>
# han-serif
PYTHONPATH=src python -m refactored.scripts.make_template_jsons --style han_serif
# handwritten
PYTHONPATH=src python -m refactored.scripts.make_template_jsons --style handwritten
```

### 4. Extract characters for pinyin display

**Note: Fixed-width Latin alphabet fonts only**

#### Legacy Version

```bash
cd <PROJECT-ROOT>
python src/legacy/retrieve_latin_alphabet.py <FONT-NAME-FOR-PINYIN>
# Example:
# python src/legacy/retrieve_latin_alphabet.py ./res/fonts/han-serif/mplus-1m-medium.ttf
```

#### Refactored Version

```bash
cd <PROJECT-ROOT>
# han-serif
PYTHONPATH=src python -m refactored.scripts.retrieve_latin_alphabet --style han_serif
# handwritten
PYTHONPATH=src python -m refactored.scripts.retrieve_latin_alphabet --style handwritten
```

### 5. Font Generation

The legacy builder (`src/legacy/main.py`) cannot read the current output tables (it does not support tables whose numbering skips, such as `outputs/duoyinzi_single.txt`), so it is not documented as a build step.

#### Refactored Version

```bash
time PYTHONPATH=src python -m refactored.cli.main -t han_serif
# or
time PYTHONPATH=src python -m refactored.cli.main -t handwritten
```

## Development & Test Commands

### Test Commands

```bash
# Run all tests
python -m pytest tests/ -v

# Run tests with coverage
python -m pytest tests/ --cov=src --cov-report=html

# Run security tests
python -m pytest tests/security/ -v

# Run specific test categories
python -m pytest tests/unit/ -v
python -m pytest tests/integration/ -v
python -m pytest tests/performance/ --benchmark-only

# Watch tests during development
pytest-watch --clear
```

### Font Development TDD Workflow (Complete Pipeline)

```bash
# 1. 🔴 Red: Create characterization tests for existing functionality
python -m pytest tests/integration/test_complete_pipeline.py

# 2. 🔴 Red: Write tests for new features/refactoring
python -m pytest tests/unit/test_new_feature.py  # Should fail (Red)

# 3. 🟢 Green: Implement minimum code to pass tests
# Edit source files...
python -m pytest tests/unit/test_new_feature.py  # Should pass (Green)

# 4. 🔵 Refactor: Improve code while keeping tests passing
# Refactor source files...
python -m pytest tests/unit/ tests/security/  # All should pass

# 5. 🧪 Pipeline: Complete pipeline validation
# Dictionary generation
cd res/phonics/unicode_mapping_table/
python make_unicode_pinyin_map_table.py

cd res/phonics/duo_yin_zi/scripts/
python make_pattern_table.py

# Dump base fonts to editable state (json)
# glyf table is large and inconvenient for browsing, so separate from other tables
# han-serif
PYTHONPATH=src python -m refactored.scripts.make_template_jsons --style han_serif
# handwritten
PYTHONPATH=src python -m refactored.scripts.make_template_jsons --style handwritten

# Extract characters for pinyin display
# Only fixed-width English fonts supported
# han-serif
PYTHONPATH=src python -m refactored.scripts.retrieve_latin_alphabet --style han_serif
# handwritten
PYTHONPATH=src python -m refactored.scripts.retrieve_latin_alphabet --style handwritten

# Font generation
# han-serif
time PYTHONPATH=src python -m refactored.cli.main -t han_serif
# handwritten
time PYTHONPATH=src python -m refactored.cli.main -t handwritten

# 6. 🎯 Integration: Run complete test suite
python -m pytest tests/ --cov=src

# 7. ✅ Validation: Ensure no regression
python -m pytest tests/integration/test_complete_pipeline.py
```

### Development Support Tools Used

#### Code Quality & Formatting

- **black** (>=22.0.0) - Code formatter
- **isort** (>=5.0.0) - Import statement organizer
- **flake8** (>=5.0.0) - Python linter
- **mypy** (>=1.0.0) - Type checker

#### Security

- **bandit** (>=1.7.0) - Security vulnerability detection

#### Documentation & Markdown

- **markdownlint-cli** - Markdown linting and auto-fixing
- **cspell** - Spell checking

```bash
# Install via npm
npm install -g markdownlint-cli cspell

# Or via yarn
yarn global add markdownlint-cli cspell
```

#### Testing

- **pytest** (>=7.0.0) - Testing framework
- **pytest-cov** (>=4.0.0) - Coverage measurement
- **pytest-mock** (>=3.0.0) - Mock functionality
- **pytest-benchmark** (>=4.0.0) - Performance testing
- **pytest-watch** (>=4.2.0) - File watching test execution
- **hypothesis** (>=6.0.0) - Property-based testing

#### Git Hook Management

- **lefthook** - Git hook management (auto-execution on pre-commit/pre-push)

### VS Code Configuration

When using VS Code, the following extensions are recommended:

```bash
# Recommended extensions (defined in .vscode/extensions.json)
- ms-python.black-formatter  # Black code formatter
- ms-python.isort           # Import statement organizer
- ms-python.flake8          # Linter
- ms-python.mypy-type-checker # Type checker
- streetsidesoftware.code-spell-checker # Spell checker
```

The project includes `.vscode/settings.json` with the following automatic configuration:

- Auto-format on save (Black + isort)
- Python 3.11 compatible type annotation settings
- Formatters configured to use environment tools

### Code Formatting Configuration

- **Black**: Code formatter (88 character width, auto-format)
- **isort**: Import statement organizer (Black-compatible profile)
- **flake8**: Code linter (.flake8 configuration file)
- **Configuration files**: `pyproject.toml`, `.flake8`
- **VS Code integration**: Auto-format on save

### Spell Check Configuration

- **VS Code integration**: Real-time spell checking (Code Spell Checker extension)
- **Configuration files**: `.vscode/settings.json`, `cspell.json`
- **Scope**: `src/`, `tests/`, `*.md` files

### VS Code Integration

**Automatic Setup**:

1. Install Code Spell Checker extension (included in recommended extensions)
2. Project settings are automatically applied

**VS Code Configuration Files**:

- `.vscode/settings.json` - Workspace settings and project-specific words
- `cspell.json` - Code Spell Checker detailed configuration
- `.vscode/extensions.json` - Recommended extensions

### Git Hooks (Lefthook)

For development quality management, Lefthook can be used to set up Git hooks:

```bash
# Install Lefthook (macOS)
$ brew install lefthook

# Install additional tools (markdownlint and cspell required)
$ npm install -g markdownlint-cli cspell

# Enable Git hooks
$ lefthook install

# Verify configuration
$ lefthook version
```

Configured hooks:

- **pre-commit**: Code formatting (Black + isort), linting (flake8), security checks, markdownlint (auto-fixing), spell checking
- **pre-push**: Core functionality tests (unit + security), basic quality checks (black / isort / flake8), security checks (bandit)

### Development Workflow

```bash
# Automatically executed before commit:
# - Python code formatting (isort + black)
# - Python syntax checking
# - Python linting (flake8)
# - Security checks (shell=True detection, etc.)
# - Markdown linting and auto-fixing (markdownlint)
# - Spell checking (cspell)

# Automatically executed before push:
# - Core functionality tests (unit + security)

# Spell checking is integrated with VS Code for real-time checking

# Manual formatting execution
python -m black src/ tests/
python -m isort src/ tests/
python -m flake8 src/ tests/

# Manual hook testing
lefthook run pre-commit
lefthook run pre-push
```

## Technical Notes

### How to set the canvas size of the pinyin display area

![Pinyin display area size configuration diagram](../imgs/outline.png)

```json
    # han_serif
    METADATA_FOR_PINYIN = {
        "pinyin_canvas":{
            "width"    : 850,   # The width of the canvas.
            "height"   : 283.3, # The height of the canvas.
            "base_line": 935,   # The height from the bottom of the Chinese character canvas to pinyin canvas.
            "tracking" : 22.145 # Character spacing in the pinyin display area (Tracking is about uniform spacing across a text selection).
        },
        "expected_hanzi_canvas":{
            "width" : 1000, # Expected Width of the Chinese character canvas.
            "height": 1000, # Expected height of the Chinese character canvas.
        }
    }
```

```json
    # handwritten
    METADATA_FOR_PINYIN = {
        "pinyin_canvas":{
            "width"    : 800,   # The width of the canvas.
            "height"   : 300,   # The height of the canvas.
            "base_line": 895,   # The height from the bottom of the Chinese character canvas to pinyin canvas.
            "tracking" : 5      # Character spacing in the pinyin display area (Tracking is about uniform spacing across a text selection).
        },
        "expected_hanzi_canvas":{
            "width" : 1000, # Expected Width of the Chinese character canvas.
            "height": 1000, # Expected height of the Chinese character canvas.
        }
    }
```

refer to [pinyin_glyph.py](https://github.com/MaruTama/Mengshen-pinyin-font/blob/e5d6e9e1770d849d6c17016683faf7c04d028473/src/pinyin_glyph.py#L10-L13), [config.py](https://github.com/MaruTama/Mengshen-pinyin-font/blob/e5d6e9e1770d849d6c17016683faf7c04d028473/src/config.py#L11-L41)

### Componentization of the glyfs

glyf can be componentized and referenced.
You can reduce the volume by reusing them, and since they are placed by affine transformation, you can easily set their size and position.

Reference usage examples:

```json
"cid48219": {
  "advanceWidth": 2048,
  "advanceHeight": 2628.2,
  "verticalOrigin": 1803,
  "references": [
    {
      "glyph": "arranged_ji1", "x": 0, "y": 0, "a": 1, "b": 0, "c": 0, "d": 1
    },
    {
      "glyph": "cid48219.ss00", "x": 0, "y": 0, "a": 1, "b": 0, "c": 0, "d": 1
    }
  ]
},
```

[Apple-The 'glyf' table](https://developer.apple.com/fonts/TrueType-Reference-Manual/RM06/Chap6glyf.html)
> The transformation entries determine the values of an affine transformation applied to the component prior to its being incorporated into the parent glyph. Given the component matrix [a b c d e f], the transformation applied to the component is:

In the reference, a-d is the value of the affine transformation.
In this tool, using a,d (scale) and x,y (move).

```math
\begin{align*}
  \begin{pmatrix}
    x' \\
    y' \\
  \end{pmatrix}
    =
  \begin{pmatrix}
    a & c & e \\
    b & d & f \\
  \end{pmatrix}
  \begin{pmatrix}
    x \\
    y \\
    1 \\
  \end{pmatrix}
\end{align*}
 ```

<!-- Ref.[extract rotation, scale values from 2d transformation matrix](https://stackoverflow.com/questions/4361242/extract-rotation-scale-values-from-2d-transformation-matrix)
Matrix can calculate the scale, rotation, and shift at one time by raising the dimension.   -->

> [!NOTE]
> Older notes claimed that otfccbuild or the OpenType specification makes glyphs disappear when `a` and `d` have the same value, which led to an offset (`DELTA_4_REFLECTION = 0.001`) being added to `d`. This could not be reproduced with otfcc v0.9.6 or v0.10.4: a full `han_serif` build with `a == d` kept the same glyph count, emptied no glyphs, and rendered all pinyin correctly with FreeType. The offset has therefore been removed and pinyin letters are scaled uniformly. It has not been checked with CoreText, DirectWrite or Android; if glyphs disappear there, please open an issue.

### feature tag

`aalt` is set to display the alternative characters.

- `aalt_0` is set to "gsub_single". In use case, a symbol character and when the pronunciation changes only one Chinese character.
- `aalt_1` is set to `gsub_alternate`. In use case, When the pronunciation changes two or more Chinese characters.

`rclt` is used for homograph substitution.
This feature is used for chaining contextual substitution

- Single substitution (`single`) is phrases where the pronunciation changes for 0 or 1 Chinese character.
- Multi substitution (`multi`) is phrases where the pronunciation changes for 2 or more Chinese characters.
- Overlapping phrases (`overlap`) is phrases that contain one another with conflicting readings, or where the longer phrase needs a substitution the shorter one does not make.
  [to details](../res/phonics/duo_yin_zi/README_EN.md)

The output files and GSUB lookup names are:

| Name | Output file | rclt lookup | Per-character lookup |
| --- | --- | --- | --- |
| Single substitution | `outputs/duoyinzi_single.txt` | `lookup_rclt_0` | `lookup_single_N` |
| Multi substitution | `outputs/duoyinzi_multi.json` | `lookup_rclt_1` | `lookup_multi_N` |
| Overlapping phrases | `outputs/duoyinzi_overlap.json` | `lookup_rclt_2` | `lookup_overlap_N` |

## Specifications (Constraints)

- This font assumes horizontal writing only
- The glyf table can only store up to 65536
- The glyf table is large, save it as another json
- Duplicately defined Chinese characters (⺎:U+2E8E, 兀:U+5140, 兀:U+FA0C and 嗀:U+55C0, 嗀:U+FA0D) share one pinyin glyph when the base font's cmap points them at the same glyph (han_serif). Where the base font has a separate glyph for each (U+FA0C and U+FA0D in handwritten), each one gets its own pinyin.
- The only font that can be used as a glyf is Fixed-width latin alphabet only
- The json of the standard python library becomes bloated and slow when converted to dict, so use [orjson](https://github.com/ijl/orjson)
    Refer to [Choosing a faster JSON library for Python](https://pythonspeed.com/articles/faster-json-library/),
    [PythonのJSONパーサのメモリ使用量と処理時間を比較してみる](https://postd.cc/memory-use-and-speed-of-json-parsers/)
- ssNN range from ss00 - 20
    Refer to [Tag: 'ss01' - 'ss20'](https://docs.microsoft.com/en-us/typography/opentype/spec/features_pt#-tag-ss01---ss20)
- Chinese Pinyin is simplified in the glyf table (yī -> yi1)
- Pinyin letters without a precomposed Unicode code point (e.g. 呣 m̀, 嘸 m̄, 欸 ê̄) are included in the readings. Letters the pinyin font lacks come from the bundled composed glyphs in [res/fonts/custom_pinyin_glyphs/](/res/fonts/custom_pinyin_glyphs) (regenerate with `python tools/make_bundled_pinyin_glyphs.py`)
- The pinyin letter a is always the single-story ɑ, as taught in Chinese schools (a ā á ǎ à, both styles). The `overrides` section of the same bundles replaces the fonts' own double-story glyphs: han_serif uses mplus's ɑ plus its tone marks; handwritten uses the body of the Seto font's ǎ plus the other tone marks

- [overwrite.txt](/res/phonics/unicode_mapping_table/overwrite.txt) has been added phrase for various purposes
    1. Register Pinyin that can not be acquired by pypinyin
    2. Adjust the priority of pronunciation
    3. Add the pronunciation of the "儿" as "r"
    4. Add light tone(轻声), Integrate pronounce of the duplicate Chinese characters

- IVS responds as follows:

| code | Pinyin glyf |
| ---: | :--- |
| 0xE01E0 | None. Chinese character only |
| 0xE01E1 | With the standard pronunciation |
| 0xE01E2 | With the variational pronunciation |

- The correspondence between ssNN and Pinyin is as follows:

    -> If you don't put the standard pronunciation in ssNN, GSUB will immediately return to the original state when reverting to the standard reading in cmap_uvs.
       Therefore, prepare a glyph for reverting to the standard pronunciation in ss01.

| Naming Rules | glyf type |
| :--- | :--- |
| hanzi_glyf | Chinese character glyf with the standard pronunciation |
| hanzi_glyf.ss00 | Chinese character glyf without Pinyin. Pinyin can be changed by simply changing the IVS code. |
| hanzi_glyf.ss01 | (When Chinese character has the variational pronunciation) Chinese character glyf with the standard pronunciation (duplicates with hanzi_glyf, but replaces it by overriding GSUB replacements) |
| hanzi_glyf.ss02 | (When Chinese character has the variational pronunciation) After that, Chinese character glyf with the variational pronunciation |

- The name of the lookup table is free, but it obeys the following rules to reveal the reference source

| lookup table name | reference source |
| ---: | :--- |
| lookup_single_N | single substitution (N is the reading number, starting at 2) |
| lookup_multi_N | multi substitution |
| lookup_overlap_N | overlapping phrases |

- The order of 1~n in [duoyinzi_single.txt](../outputs/duoyinzi_single.txt) follows [merged-mapping-table.txt](../outputs/merged-mapping-table.txt). Number 1 is the standard reading, and the order matches ss0N.

e.g.:

```csv
U+5F3A: qiáng,qiǎng,jiàng  #强
```

```csv
1, 强, qiáng, [~调|~暴|~度|~占|~攻|加~|~奸|~健|~项|~行|~硬|~壮|~盗|~权|~制|~盛|~烈|~化|~大|~劲]
2, 强, qiǎng, [~求|~人|~迫|~辩|~词夺理|~颜欢笑]
3, 强, jiàng, [~嘴|倔~]
```

- lookup rclt summarizes the reading pattern by. `lookup_rclt_0` is single substitution. `lookup_rclt_1` is multi substitution. `lookup_rclt_2` is overlapping phrases.
- [duoyinzi_multi.json](../outputs/duoyinzi_multi.json) and [duoyinzi_overlap.json](../outputs/duoyinzi_overlap.json) a notation similar to [Glyphs](https://glyphsapp.com/) and [OpenType™ Feature File](http://adobe-type-tools.github.io/afdko/OpenTypeFeatureFileSpecification.html#5.f)
- ignore tag specifies the phrase to be affected. And attach a single quote to a specific character that is affected.
    Refer to ignore tag in [duoyinzi_overlap.json](../outputs/duoyinzi_overlap.json).

## Terminology Used

![Typography terminology diagram](../imgs/terminology.png)

## References

## Heteronyms ([多音字](https://zh.wikipedia.org/wiki/%E5%A4%9A%E9%9F%B3%E5%AD%97))

- [中国語の多音字辞典（Chinese Duoyinzi Dictionary）](https://dokochina.com/duoyinzi.htm)
- [ユーウェン中国語講座 - 多音字](https://yuwen.zaich.com/intermediate/duoyinzi)
- [常用多音字表](http://xh.5156edu.com/page/18317.html)
- [104个汉字多音字一句话总结](http://news.sina.com.cn/c/2017-03-19/doc-ifycnikk1155875.shtml)

## Dictionary Sites

- [baidu汉语](https://hanyu.baidu.com/)
- [汉典](https://www.zdic.net/)

## Opentype Specification

- [OpenType™ Feature File Specification](http://adobe-type-tools.github.io/afdko/OpenTypeFeatureFileSpecification.html#5f-gsub-lookuptype-6-chaining-contextual-substitution)
- [西暦表記を元号による表記にするフォント](http://mottainaidtp.seesaa.net/article/425166883.html)
- [IVD/IVSとは](https://mojikiban.ipa.go.jp/1292.html)
- [OpenType フォント・フォーマット](https://aznote.jakou.com/prog/opentype/index.html)
