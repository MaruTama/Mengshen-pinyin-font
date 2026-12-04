# How to make pinyin-font

What the font covers, its base fonts and its format constraints are in [FONT_SPEC.md](../spec/FONT_SPEC.md).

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

[Details](../../res/phonics/unicode_mapping_table/README_EN.md)

```bash
cd res/phonics/unicode_mapping_table/
python make_unicode_pinyin_map_table.py
```

### 2. Making a polyphone dictionary (optional)

It reads the default readings in `outputs/merged-mapping-table.txt` from step 1, so run it after step 1.

[Details](../../res/phonics/duo_yin_zi/README_EN.md)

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
