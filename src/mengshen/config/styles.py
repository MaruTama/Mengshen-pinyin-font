"""The built-in styles: the fonts each is made from, its output and its layout.

Everything that differs between serif and handwritten is here. Code that
needs one of these takes it from the style, not from a branch on the name.
"""

from dataclasses import dataclass
from pathlib import Path

from .font_config import FontMetadata, FontType, HanziCanvas, PinyinCanvas
from .font_name_tables import HANDWRITTEN, SANS, SERIF, FontNameEntry
from .paths import ProjectPaths

_FONTS = ProjectPaths().fonts_dir


@dataclass(frozen=True)
class Style:
    """One font this project builds."""

    font_type: FontType
    # How Font Studio lists it
    label: str
    # The CJK font the pinyin is added to
    base_font: Path
    # The font the pinyin letters are taken from
    alphabet_font: Path
    output_file: str
    metadata: FontMetadata
    name_table: list[FontNameEntry]

    @property
    def name(self) -> str:
        """The name the commands take (`--style serif`)."""
        return self.font_type.value


STYLES: dict[FontType, Style] = {
    FontType.SERIF: Style(
        font_type=FontType.SERIF,
        label="Source Han Serif (宋体)",
        base_font=_FONTS / "serif" / "SourceHanSerifCN-Regular.ttf",
        alphabet_font=_FONTS / "serif" / "mplus-1m-medium.ttf",
        output_file="Mengshen-Serif.ttf",
        metadata=FontMetadata(
            pinyin_canvas=PinyinCanvas(
                width=850.0,  # ピンイン表示部の幅
                height=283.3,  # ピンイン表示部の高さ
                base_line=935.0,  # ベースラインからの高さ
                tracking=22.145,  # 拼音の標準空白幅： Tracking is about uniform spacing across a text selection.
            ),
            hanzi_canvas=HanziCanvas(
                width=1000.0,  # 基準にする漢字の表示部の幅
                height=1000.0,  # 基準にする漢字の表示部の高さ
            ),
            # ピンインが 5~6 文字以上(最大は6のはず)のとき、文字が重なることがある。この時にx軸を縮小して重なりを避けるモード
            is_avoid_overlapping_mode=False,  # serif では重なり回避モードを無効
            x_scale_reduction_for_avoid_overlapping=0.1,  # 上記のモードの際に x軸をどれだけ縮小するか
        ),
        name_table=SERIF,
    ),
    FontType.HANDWRITTEN: Style(
        font_type=FontType.HANDWRITTEN,
        label="Xiaolai (手写体)",
        base_font=_FONTS / "handwritten" / "XiaolaiMonoSC-without-Hangul-Regular.ttf",
        alphabet_font=_FONTS / "handwritten" / "latin-alphabet-of-SetoFont-SP.ttf",
        output_file="Mengshen-Handwritten.ttf",
        metadata=FontMetadata(
            pinyin_canvas=PinyinCanvas(
                width=800.0,  # ピンイン表示部の幅
                height=300.0,  # ピンイン表示部の高さ
                base_line=895.0,  # ベースラインからの高さ。880 だと g・j・q・y が背の高い字の枠に重なる (#126)
                tracking=5.0,  # 拼音の標準空白幅： Tracking is about uniform spacing across a text selection.
            ),
            hanzi_canvas=HanziCanvas(
                width=1000.0,  # 基準にする漢字の表示部の幅
                height=1000.0,  # 基準にする漢字の表示部の高さ
            ),
            # ピンインが 5~6 文字以上(最大は6のはず)のとき、文字が重なることがある。この時にx軸を縮小して重なりを避けるモード
            is_avoid_overlapping_mode=True,  # handwritten では重なり回避モードを有効 - 文字配置に重要
            x_scale_reduction_for_avoid_overlapping=0.1,  # 上記のモードの際に x軸をどれだけ縮小するか
        ),
        name_table=HANDWRITTEN,
    ),
    FontType.SANS: Style(
        font_type=FontType.SANS,
        label="Sarasa Gothic SC (黑体)",
        # Sarasa Gothic SC carries the pinyin letters itself (its Latin is Inter)
        base_font=_FONTS / "sans" / "SarasaGothicSC-Regular.ttf",
        alphabet_font=_FONTS / "sans" / "SarasaGothicSC-Regular.ttf",
        output_file="Mengshen-Sans.ttf",
        metadata=FontMetadata(
            pinyin_canvas=PinyinCanvas(
                width=850.0,  # ピンイン表示部の幅
                height=283.3,  # ピンイン表示部の高さ
                base_line=935.0,  # ベースラインからの高さ
                tracking=22.145,  # 拼音の標準空白幅： Tracking is about uniform spacing across a text selection.
            ),
            hanzi_canvas=HanziCanvas(
                width=1000.0,  # 基準にする漢字の表示部の幅
                height=1000.0,  # 基準にする漢字の表示部の高さ
            ),
            # ピンインが 5~6 文字以上(最大は6のはず)のとき、文字が重なることがある。この時にx軸を縮小して重なりを避けるモード
            is_avoid_overlapping_mode=False,  # sans では重なり回避モードを無効（serif と同じ）
            x_scale_reduction_for_avoid_overlapping=0.1,  # 上記のモードの際に x軸をどれだけ縮小するか
        ),
        name_table=SANS,
    ),
}

STYLE_NAMES = tuple(style.name for style in STYLES.values())


def style_named(name: str) -> Style:
    """The built-in style called `name` (`serif`, `handwritten` or `sans`)."""
    for style in STYLES.values():
        if style.name == name:
            return style
    raise ValueError(
        f"Unknown style {name!r}: expected one of {', '.join(STYLE_NAMES)}"
    )


def style_of(font_type: FontType) -> Style:
    """The built-in style of `font_type`. A custom font has none."""
    if font_type not in STYLES:
        raise ValueError(f"Unsupported font type: {font_type}")
    return STYLES[font_type]
