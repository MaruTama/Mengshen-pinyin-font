# sans のベースフォント

`SarasaGothicSC-Regular.ttf` は Sarasa Gothic SC Regular を、ほかの2書体の
ベースフォント（Source Han Serif CN と Xiaolai Mono SC）がカバーする
コードポイントの和集合にサブセット化したものです。

本家の Sarasa Gothic SC は 48,741 グリフを持ち、生成される拼音グリフを
加えると TrueType の上限 65,535 グリフを超えてしまうため、そのままでは
ベースフォントにできません（Xiaolai のベースフォントが
`XiaolaiMonoSC-without-Hangul` とハングルを除いた版であるのと同じ事情です）。
サブセット化により 35,210 グリフになり、ビルド後の総グリフ数は上限に
収まります。

あわせて `post` テーブルを format 3.0 から 2.0 に変換し、グリフ名を
持たせています。本家の Sarasa は format 3.0（グリフ名なし）ですが、
otfccbuild は format 2.0 でないと生成グリフの名前（`X.ss00` など）を
出力フォントに書き込まず、名前で照合する検査（aalt・yomilint）が
成立しません。ほかの2書体のベースフォントはいずれも format 2.0 です。

サブセット化は fontTools で行いました（レイアウト機能・グリフ名・
ヒンティングは保持）:

```python
from fontTools import subset

opts = subset.Options(
    layout_features="*",
    name_IDs="*",
    name_languages="*",
    glyph_names=True,
    notdef_glyph=True,
    notdef_outline=True,
    recommended_glyphs=True,
)
```

元のフォントは Sarasa Gothic のリリースから入手できます。
ライセンスは SIL Open Font License 1.1 です（Sarasa Gothic 自体の
著作権表記は `src/mengshen/config/font_name_tables.py` の `SANS` に
転記しています）。
