# Changelog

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
