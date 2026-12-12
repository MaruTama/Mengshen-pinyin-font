"""The name records of the three fonts (the OpenType `name` table).

Every record is a Windows Unicode record: current macOS reads them too. The
English records describe the font; the family and full name are also given in
Simplified Chinese, Traditional Chinese and Japanese.
"""

from enum import IntEnum
from typing import TypedDict

from .version import font_revision, font_version, get_project_version

# VERSION is the text the name table shows ("2.001"); FONT_REVISION is the same
# number for head.fontRevision.
VERSION = font_version(get_project_version())
FONT_REVISION = font_revision(get_project_version())


class FontNameEntry(TypedDict):
    """One name record, in the shape otfccbuild reads."""

    platformID: int
    encodingID: int
    languageID: int
    nameID: int
    nameString: str


class NameID(IntEnum):
    """The name IDs the fonts use."""

    COPYRIGHT = 0
    FAMILY = 1
    SUBFAMILY = 2
    UNIQUE_ID = 3
    FULL_NAME = 4
    VERSION = 5
    POSTSCRIPT_NAME = 6
    TRADEMARK = 7
    MANUFACTURER = 8
    DESIGNER = 9
    DESCRIPTION = 10
    VENDOR_URL = 11
    LICENSE = 13
    LICENSE_URL = 14


class Language(IntEnum):
    """Windows language IDs."""

    ENGLISH = 1033
    SIMPLIFIED_CHINESE = 2052
    TRADITIONAL_CHINESE = 1028
    JAPANESE = 1041


WINDOWS = 3
WINDOWS_UNICODE_BMP = 1

LICENSE = (
    "This Font Software is licensed under the SIL Open Font License, Version 1.1. "
    'This Font Software is distributed on an "AS IS" BASIS, WITHOUT WARRANTIES OR '
    "CONDITIONS OF ANY KIND, either express or implied. See the SIL Open Font "
    "License for the specific language, permissions and limitations governing your "
    "use of this Font Software."
)
VENDOR_URL = "http://www.mengshen-project.com/"


def name_table(
    family: dict[Language, str], about: dict[NameID, str]
) -> list[FontNameEntry]:
    """The records of one font: its family name in each language and `about` in English.

    The full name is the family name, since each font has only a Regular weight.
    """
    english = family[Language.ENGLISH]
    postscript = english.replace(" ", "") + "-Regular"
    names: dict[tuple[Language, NameID], str] = {
        (Language.ENGLISH, NameID.SUBFAMILY): "Regular",
        (Language.ENGLISH, NameID.UNIQUE_ID): f"{VERSION};MENGSHEN;{postscript}",
        (Language.ENGLISH, NameID.VERSION): f"Version {VERSION}",
        (Language.ENGLISH, NameID.POSTSCRIPT_NAME): postscript,
        (Language.ENGLISH, NameID.VENDOR_URL): VENDOR_URL,
    }
    for name_id, text in about.items():
        names[Language.ENGLISH, name_id] = text
    for language, text in family.items():
        names[language, NameID.FAMILY] = text
        names[language, NameID.FULL_NAME] = text
    return [
        {
            "platformID": WINDOWS,
            "encodingID": WINDOWS_UNICODE_BMP,
            "languageID": int(language),
            "nameID": int(name_id),
            "nameString": text,
        }
        for (language, name_id), text in sorted(names.items())
    ]


SERIF = name_table(
    {
        Language.ENGLISH: "Mengshen Serif",
        Language.SIMPLIFIED_CHINESE: "萌神宋体",
        Language.TRADITIONAL_CHINESE: "萌神宋體",
        Language.JAPANESE: "萌神明朝体",
    },
    {
        NameID.COPYRIGHT: "Copyright © 2017 Adobe Systems Incorporated (http://www.adobe.com/), with Reserved Font Name 'Source'.\n[萌神PROJECT] Copyright(c) 2020 mengshen project",
        NameID.TRADEMARK: "Source is a trademark of Adobe Systems Incorporated in the United States and/or other countries.",
        NameID.MANUFACTURER: "Adobe Systems Incorporated",
        NameID.DESIGNER: "[Source Han Sans]\nRyoko NISHIZUKA 西塚涼子 (kana & ideographs); Paul D. Hunt (Latin, Greek & Cyrillic); Wenlong ZHANG 张文龙 (bopomofo); Sandoll Communication 산돌커뮤니케이션, Soo-young JANG 장수영 & Joo-yeon KANG 강주연 (hangul elements, letters & syllables)\n[mengshen project] Yuya Maruyama 丸山裕也 (Tama)",
        NameID.DESCRIPTION: "Dr. Ken Lunde (project architect, glyph set definition & overall production); Masataka HATTORI 服部正貴 (production & ideograph elements)",
        NameID.LICENSE: LICENSE,
        NameID.LICENSE_URL: "http://scripts.sil.org/OFL",
    },
)

SANS = name_table(
    {
        Language.ENGLISH: "Mengshen Sans",
        Language.SIMPLIFIED_CHINESE: "萌神黑体",
        Language.TRADITIONAL_CHINESE: "萌神黑體",
        Language.JAPANESE: "萌神ゴシック体",
    },
    {
        NameID.COPYRIGHT: "Copyright (c) 2015-2025, Renzhi Li (aka. Belleve Invis, belleve@typeof.net). Portions Copyright (c) 2016 The Inter Project Authors. Portions Copyright (c) 2014-2021 Adobe Systems Incorporated (http://www.adobe.com/). Portions Copyright (c) 2012 Google Inc.\n[萌神PROJECT] Copyright(c) 2020 mengshen project",
        NameID.DESIGNER: "[Sarasa Gothic]\nRenzhi Li (aka. Belleve Invis)\n[mengshen project] Yuya Maruyama 丸山裕也 (Tama)",
        NameID.LICENSE: LICENSE,
        NameID.LICENSE_URL: "http://scripts.sil.org/OFL",
    },
)

HANDWRITTEN = name_table(
    {
        Language.ENGLISH: "Mengshen Handwritten",
        Language.SIMPLIFIED_CHINESE: "萌神手写体",
        Language.TRADITIONAL_CHINESE: "萌神手寫體",
        Language.JAPANESE: "萌神手書き体",
    },
    {
        NameID.COPYRIGHT: "[萌神PROJECT] Copyright © 2020 mengshen project with Copyright © 2020 LXGW",
        NameID.DESIGNER: "Nozomi Seto 瀬戸のぞみ \n[mengshen project] Yuya Maruyama 丸山裕也",
    },
)
