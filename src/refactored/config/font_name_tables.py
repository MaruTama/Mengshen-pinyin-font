"""The name records of the two fonts (the OpenType `name` table).

A record is a string for one name ID on one platform. The Macintosh records
are in English; the Windows records carry the names in Chinese and Japanese.
"""

from enum import IntEnum
from typing import TypedDict

from ..utils.version_utils import font_revision, font_version, get_project_version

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


# (platformID, encodingID, languageID)
Platform = tuple[int, int, int]
MAC_ENGLISH: Platform = (1, 0, 0)
WINDOWS_ENGLISH: Platform = (3, 1, 1033)
WINDOWS_JAPANESE: Platform = (3, 1, 1041)
# The handwritten font has shipped its vendor URL with the symbol encoding.
WINDOWS_SYMBOL_ENGLISH: Platform = (3, 0, 1033)


def _records(platform: Platform, names: dict[NameID, str]) -> list[FontNameEntry]:
    platform_id, encoding_id, language_id = platform
    return [
        {
            "platformID": platform_id,
            "encodingID": encoding_id,
            "languageID": language_id,
            "nameID": int(name_id),
            "nameString": text,
        }
        for name_id, text in names.items()
    ]


HAN_SERIF: list[FontNameEntry] = [
    *_records(
        MAC_ENGLISH,
        {
            NameID.COPYRIGHT: "Copyright © 2017 Adobe Systems Incorporated (http://www.adobe.com/), with Reserved Font Name 'Source'.\n[Mengshen PROJECT] Copyright(c) 2020 mengshen project",
            NameID.FAMILY: "Mengshen-HanSerif",
            NameID.SUBFAMILY: "Regular",
            NameID.UNIQUE_ID: f"{VERSION};MENGSHEN;Mengshen-HanSerif",
            NameID.FULL_NAME: "Mengshen-HanSerif",
            NameID.VERSION: f"Version {VERSION}",
            NameID.POSTSCRIPT_NAME: "Mengshen-HanSerif-CN",
            NameID.TRADEMARK: "Source is a trademark of Adobe Systems Incorporated in the United States and/or other countries.",
            NameID.MANUFACTURER: "Adobe Systems Incorporated",
            NameID.DESIGNER: "[Source Han Sans]\nRyoko NISHIZUKA  (kana & ideographs); Frank Grießhammer (Latin, Greek & Cyrillic); Wenlong ZHANG  (bopomofo); Sandoll Communications , Soohyun PARK , Yejin WE  & Donghoon HAN  (hangul elements, letters & syllables)\n[mengshen project] Yuya Maruyama",
            NameID.DESCRIPTION: "Dr. Ken Lunde (project architect, glyph set definition & overall production); Masataka HATTORI  (production & ideograph elements)",
            NameID.VENDOR_URL: "http://www.mengshen-project.com/",
            NameID.LICENSE: 'This Font Software is licensed under the SIL Open Font License, Version 1.1. This Font Software is distributed on an "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the SIL Open Font License for the specific language, permissions and limitations governing your use of this Font Software.',
            NameID.LICENSE_URL: "http://scripts.sil.org/OFL",
        },
    ),
    *_records(
        WINDOWS_ENGLISH,
        {
            NameID.COPYRIGHT: "Copyright © 2017 Adobe Systems Incorporated (http://www.adobe.com/), with Reserved Font Name 'Source'.\n[萌神PROJECT] Copyright(c) 2020 mengshen project",
            NameID.FAMILY: "Mengshen-Regular",
            NameID.SUBFAMILY: "Regular",
            NameID.UNIQUE_ID: f"{VERSION};MENGSHEN;Mengshen-HanSerif",
            NameID.FULL_NAME: "Mengshen-HanSerif",
            NameID.VERSION: f"Version {VERSION}",
            NameID.POSTSCRIPT_NAME: "Mengshen-HanSerif-CN",
            NameID.TRADEMARK: "Source is a trademark of Adobe Systems Incorporated in the United States and/or other countries.",
            NameID.DESIGNER: "[Source Han Sans]\nRyoko NISHIZUKA 西塚涼子 (kana & ideographs); Paul D. Hunt (Latin, Greek & Cyrillic); Wenlong ZHANG 张文龙 (bopomofo); Sandoll Communication 산돌커뮤니케이션, Soo-young JANG 장수영 & Joo-yeon KANG 강주연 (hangul elements, letters & syllables)\n[mengshen project] Yuya Maruyama 丸山裕也 (Tama)",
            NameID.DESCRIPTION: "Dr. Ken Lunde (project architect, glyph set definition & overall production); Masataka HATTORI 服部正貴 (production & ideograph elements)",
            NameID.VENDOR_URL: "http://www.mengshen-project.com/",
            NameID.LICENSE: 'This Font Software is licensed under the SIL Open Font License, Version 1.1. This Font Software is distributed on an "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the SIL Open Font License for the specific language, permissions and limitations governing your use of this Font Software.',
            NameID.LICENSE_URL: "http://scripts.sil.org/OFL",
        },
    ),
    *_records(
        WINDOWS_JAPANESE,
        {
            NameID.FAMILY: "萌神 明朝体 CN",
            NameID.FULL_NAME: "萌神 明朝体 CN",
        },
    ),
]

HANDWRITTEN: list[FontNameEntry] = [
    *_records(
        MAC_ENGLISH,
        {
            NameID.COPYRIGHT: "[Mengshen PROJECT] Copyright(c) 2020 mengshen project with Copyright © 2020 LXGW",
            NameID.FAMILY: "Mengshen-Handwritten",
            NameID.SUBFAMILY: "Regular",
            NameID.UNIQUE_ID: f"{VERSION};MENGSHEN;Mengshen-Handwritten",
            NameID.FULL_NAME: "Mengshen-Handwritten",
            NameID.VERSION: f"Version {VERSION}",
            NameID.POSTSCRIPT_NAME: "Mengshen-Handwritten-SC",
            NameID.TRADEMARK: "Mengshen Handwritten SC",
            NameID.DESIGNER: "Nozomi Seto \n Yuya Maruyama",
            NameID.VENDOR_URL: "http://www.mengshen-project.com/",
        },
    ),
    *_records(
        WINDOWS_ENGLISH,
        {
            NameID.COPYRIGHT: "[萌神PROJECT] Copyright © 2020 mengshen project with Copyright © 2020 LXGW",
            NameID.FAMILY: "Mengshen-Handwritten",
            NameID.SUBFAMILY: "Regular",
            NameID.UNIQUE_ID: f"{VERSION};MENGSHEN;Mengshen-Handwritten",
            NameID.FULL_NAME: "Mengshen-Handwritten",
            NameID.VERSION: f"Version {VERSION}",
            NameID.POSTSCRIPT_NAME: "Mengshen-Handwritten-SC",
            NameID.TRADEMARK: "萌神 手写体 SC",
            NameID.DESIGNER: "Nozomi Seto 瀬戸のぞみ \n[mengshen project] Yuya Maruyama 丸山裕也",
        },
    ),
    *_records(
        WINDOWS_SYMBOL_ENGLISH,
        {
            NameID.VENDOR_URL: "http://www.mengshen-project.com/",
        },
    ),
    *_records(
        WINDOWS_JAPANESE,
        {
            NameID.FAMILY: "萌神 手写体 CN",
            NameID.FULL_NAME: "萌神 手写体 CN",
        },
    ),
]
