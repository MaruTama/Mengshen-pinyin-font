# Changelog

## [3.1.0](https://github.com/u21d4e/Mengshen-pinyin-font/compare/v3.0.0...v3.1.0) (2026-12-11)


### Features

* **webapp:** add an interactive link map of rclt substitutions ([#208](https://github.com/u21d4e/Mengshen-pinyin-font/issues/208)) ([b950f12](https://github.com/u21d4e/Mengshen-pinyin-font/commit/b950f127060062c78ba467d7f680b75e769ac206))


### Bug Fixes

* **webapp:** report the build progress when the server logs only warnings ([#218](https://github.com/u21d4e/Mengshen-pinyin-font/issues/218)) ([84d6014](https://github.com/u21d4e/Mengshen-pinyin-font/commit/84d6014945da907c14cb2f8c94586f9a4f7d45d2))


### Performance Improvements

* **phonics:** scan phrase containments once and drop per-glyph copies ([#212](https://github.com/u21d4e/Mengshen-pinyin-font/issues/212)) ([3e35b0d](https://github.com/u21d4e/Mengshen-pinyin-font/commit/3e35b0db8db7a868ad265b93dffcdda3a720649b))

## [3.0.0](https://github.com/MaruTama/Mengshen-pinyin-font/compare/v2.0.2...v3.0.0) (2026-12-09)


### ⚠ BREAKING CHANGES

* **fonts:** name the fonts Mengshen Serif and Mengshen Handwritten ([#205](https://github.com/MaruTama/Mengshen-pinyin-font/issues/205))

### Features

* **fonts:** name the fonts Mengshen Serif and Mengshen Handwritten ([#205](https://github.com/MaruTama/Mengshen-pinyin-font/issues/205)) ([32b04f0](https://github.com/MaruTama/Mengshen-pinyin-font/commit/32b04f0e564b40e531fc43f1c9ccd9403d9a68c4))


### Bug Fixes

* **name:** give the handwritten vendor URL the Unicode encoding ([#187](https://github.com/MaruTama/Mengshen-pinyin-font/issues/187)) ([f2444ae](https://github.com/MaruTama/Mengshen-pinyin-font/commit/f2444ae273acefe05e2c40afcd1ba78d2bf27c7d))
* **scripts:** stop when otfccdump or jq exits with an error ([#193](https://github.com/MaruTama/Mengshen-pinyin-font/issues/193)) ([f8db812](https://github.com/MaruTama/Mengshen-pinyin-font/commit/f8db8122e58a5d56d4574df0e801e3ee6d17d8e6))


### Performance Improvements

* **build:** build the font in an otfcc-rs v2 dump of the base font ([#199](https://github.com/MaruTama/Mengshen-pinyin-font/issues/199)) ([58d30ec](https://github.com/MaruTama/Mengshen-pinyin-font/commit/58d30ec563c3871fc0c9aa9d7ae237c8f7dcc86a))
* **scripts:** write the glyf template without pretty-printing ([#198](https://github.com/MaruTama/Mengshen-pinyin-font/issues/198)) ([3549e49](https://github.com/MaruTama/Mengshen-pinyin-font/commit/3549e49faeea1984697866674bf6a5b2dd8e354c))

## [2.0.2](https://github.com/MaruTama/Mengshen-pinyin-font/compare/v2.0.1...v2.0.2) (2026-12-06)


### Bug Fixes

* **build:** build the fonts with otfcc-rs v0.10.5 ([#159](https://github.com/MaruTama/Mengshen-pinyin-font/issues/159)) ([2f95cd6](https://github.com/MaruTama/Mengshen-pinyin-font/commit/2f95cd68d0afd40251239d541ac404b24a622027))
* **gsub:** keep both readings when two listed phrases overlap ([#163](https://github.com/MaruTama/Mengshen-pinyin-font/issues/163)) ([2cfe155](https://github.com/MaruTama/Mengshen-pinyin-font/commit/2cfe1559d8a86de77dda8635140ee54a53f83458))


### Performance Improvements

* **build:** share contours with the source glyph in the no-pinyin glyph ([#158](https://github.com/MaruTama/Mengshen-pinyin-font/issues/158)) ([ce5c764](https://github.com/MaruTama/Mengshen-pinyin-font/commit/ce5c764d41724b09809a8dfccecd867922b24605))

## [2.0.1](https://github.com/MaruTama/Mengshen-pinyin-font/compare/v2.0.0...v2.0.1) (2026-12-04)


### Bug Fixes

* **font-builder:** reject 65,536 glyphs, one more than a font can count ([952f93e](https://github.com/MaruTama/Mengshen-pinyin-font/commit/952f93e6237f79e0dfd56cad3ddac21d3bd70f11)), closes [#121](https://github.com/MaruTama/Mengshen-pinyin-font/issues/121)
* **glyph-manager:** give the no-pinyin glyph the width of its pinyin glyphs ([eb568f7](https://github.com/MaruTama/Mengshen-pinyin-font/commit/eb568f7f2abe82718003d46d18667dd20dc5d614)), closes [#127](https://github.com/MaruTama/Mengshen-pinyin-font/issues/127)
* **handwritten:** raise the pinyin 15 units clear of tall characters ([#135](https://github.com/MaruTama/Mengshen-pinyin-font/issues/135)) ([b4ad07d](https://github.com/MaruTama/Mengshen-pinyin-font/commit/b4ad07d72d5b6c2246f9e47c28ce67300ecc5cd3))
* **version:** give every project version its own font version ([#136](https://github.com/MaruTama/Mengshen-pinyin-font/issues/136)) ([6f86021](https://github.com/MaruTama/Mengshen-pinyin-font/commit/6f8602130ce28c5c39325eff4b19d878423477d5))
* **version:** read the version from the checkout's pyproject.toml first ([a3ce632](https://github.com/MaruTama/Mengshen-pinyin-font/commit/a3ce632ec9557174524d5b988adc1ae13def3e99))
