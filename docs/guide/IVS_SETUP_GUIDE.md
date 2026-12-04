# IVS Setup Guide - Ideographic Variant Selector for Windows & macOS

## Overview

This guide explains how to use Ideographic Variant Selector (IVS) with the Mengshen pinyin font on both Windows and macOS. IVS allows you to manually switch between different pinyin readings for homograph characters (多音字).

You type the Chinese character and then, right after it, an invisible variation selector. The selector picks the reading.

## Which selector gives which reading

> [!IMPORTANT]
> Selectors start from U+E01E0. These codes are taken from the end of the IVS range (U+E0100–U+E01EF) to avoid conflicts with existing standardized IVS implementations.

The selector U+E01E0 + n shows the character's n-th reading; U+E01E0 itself shows the character without pinyin. The readings are counted in the order of the character's line in [outputs/merged-mapping-table.txt](../../outputs/merged-mapping-table.txt), and the first one is the default reading. To find the order for any character, search that file for its code point (for example `U+884C` for 行). A character with one reading has only U+E01E0.

| IVS Code | Glyph Type | Shows | macOS Unicode Hex Input |
| -------- | ---------- | ----- | ----------------------- |
| E01E0 | hanzi_glyf.ss00 | The character without pinyin | `DB40` `DDE0` |
| E01E1 | hanzi_glyf.ss01 | The 1st (default) reading. Same as the character without a selector, but not changed by context | `DB40` `DDE1` |
| E01E2 | hanzi_glyf.ss02 | The 2nd reading | `DB40` `DDE2` |
| E01E3 | hanzi_glyf.ss03 | The 3rd reading | `DB40` `DDE3` |
| E01E4 | hanzi_glyf.ss04 | The 4th reading | `DB40` `DDE4` |
| E01E5 | hanzi_glyf.ss05 | The 5th reading | `DB40` `DDE5` |
| E01E0 + n | hanzi_glyf.ssNN | The n-th reading (up to E01EA: one character has 10 readings) | `DB40` `DDE0 + n` |

For detailed information about IVS codes and their specifications, see the [Specifications (Constraints)](../spec/FONT_SPEC.md#specifications-constraints) section in the font specification.

### Example: 行

The line for 行 in the table is `U+884C: xíng,háng,héng,xìng,hàng`, so:

| Type | Shows |
| ---- | ----- |
| 行 + U+E01E0 | 行 without pinyin |
| 行 + U+E01E1 | xíng (the default reading) |
| 行 + U+E01E2 | háng |
| 行 + U+E01E3 | héng |
| 行 + U+E01E4 | xìng |
| 行 + U+E01E5 | hàng |

## Prerequisites

### For Windows

- Windows 10 or later
- Japanese language pack installed (see installation steps below)
- Microsoft IME installed
- Mengshen pinyin font installed

### For macOS

- macOS 10.12 or later
- Mengshen pinyin font installed

## Windows Instructions

### Method 1: IME Pad

#### Install Japanese Language Pack (If Needed)

If you don't see the Japanese IME in your language bar:

1. Open Settings (`Windows + I`) → Time & Language → Language
2. Click "Add a language" → Select "Japanese (Japan)" → Install
3. Sign out and sign back in

#### Open IME Pad

1. Right-click on the IME language indicator in the taskbar

   ![IME Language Bar](../../imgs/windows-ime-language-bar.png)

2. Select "IME Pad" from the context menu

   ![IME Context Menu](../../imgs/windows-ime-context-menu.png)

#### Insert the selector

1. Type the base Chinese character first
2. Right after it, insert the variation selector from IME Pad, as described in the article under [Reference](#reference)

### Method 2: Alt + X in Microsoft Word

`Alt + X` converts the hex code before the cursor into that character. It works in Microsoft Word and in apps built on the Windows rich edit control; most other apps do not support it.

1. Type the Chinese character
2. Type the IVS code (e.g., E01E1)
3. Press `Alt + X` to convert the hex code to the IVS character

## macOS Instructions

### Method 1: Character Viewer

#### Open Character Viewer

1. **Using keyboard shortcut (Recommended)**
   - Press `Control + Command + Space` to open Character Viewer
   - Or go to Edit menu → Emoji & Symbols in most applications
   - For detailed instructions, see [Apple's official guide](https://support.apple.com/en-us/102650#:~:text=Control%E2%80%93Command%E2%80%93Space%20bar)

2. **Alternative method**
   - Go to System Settings (System Preferences on older macOS) → Keyboard
   - Check "Show keyboard and emoji viewers in menu bar"
   - Click the keyboard icon in menu bar → Show Character Viewer

#### Find the variation selectors

1. In the Character Viewer:
   - Click on the gear icon (⚙️) in the top-left
   - Select "Customize List..."
   - Enable "Code Tables" category
   - Navigate to "Variation Selectors" or search for specific IVS codes

#### Insert the selector

1. Type the base Chinese character first
2. From Character Viewer, double-click the desired IVS character
3. The IVS character will be inserted (invisibly) after your Chinese character
4. The pinyin will change automatically in supported applications

### Method 2: Unicode Hex Input

The Unicode Hex Input source takes four-digit UTF-16 codes. A selector lies above U+FFFF, so you type it as its two-code surrogate pair, shown in the last column of the [table above](#which-selector-gives-which-reading).

1. Enable Unicode Hex Input in System Settings (System Preferences on older macOS) → Keyboard → Input Sources
2. Type the Chinese character
3. Switch to Unicode Hex Input, hold `Option` and type both codes of the pair (e.g., `DB40` then `DDE1` for E01E1)
4. Release `Option` to insert the IVS character

## Demo Videos

**Windows:**
<video src="https://github.com/user-attachments/assets/19b9a839-2504-4f44-96ea-ec28b3836865">
Your browser does not support the video tag.
</video>

**macOS:**
<video src="https://github.com/user-attachments/assets/62c5567e-5ba0-48b0-b196-fd3db5322dae">
Your browser does not support the video tag.
</video>

## Supported Applications

- Microsoft Word (the OpenType setting in the [Word guide](./MICROSOFT_WORD_SETUP.md) is for the readings chosen by context; a selector is read from the font's character map, not from an OpenType feature)
- Microsoft Excel
- Modern web browsers
- Text editors with Unicode support

## Troubleshooting

### IVS not working?

1. Ensure the Mengshen font is properly installed
2. Check that the application supports variation selectors (IVS)
3. Verify the IVS character was inserted correctly (should be invisible) and directly after the Chinese character
4. Check that the character has that many readings in [outputs/merged-mapping-table.txt](../../outputs/merged-mapping-table.txt)

## Reference

This guide is based on information from: [MS-IMEでIVSを利用する方法](https://qiita.com/Qiibow/items/997f9c6a95cd1286f8c3#4ms-ime%E3%81%A7ivs%E3%82%92%E5%88%A9%E7%94%A8%E3%81%99%E3%82%8B%E6%96%B9%E6%B3%95)

## See Also

- [Microsoft Word Setup for Homograph Features](./MICROSOFT_WORD_SETUP.md)
- [Supported Homographs List](../DUOYINZI_DICTIONARY.md)
