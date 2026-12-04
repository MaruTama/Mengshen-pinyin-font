# Microsoft Word Setup for Homograph Features

The font picks a homograph's reading from context with an OpenType substitution (the `rclt` feature). By default Word applies no OpenType substitutions, so every homograph shows its default reading. Turning on any one of Word's OpenType options makes Word apply the font's substitutions, including `rclt`. The font itself has no ligatures or contextual alternates; the option only switches the processing on.

![word-setting](../../imgs/word_setting.png)

## Step-by-step instructions

1. Select the text that uses the Mengshen pinyin font
2. Go to **Font** settings (Ctrl+D or right-click → Font)
3. Click on the **Advanced** tab
4. Under **OpenType Features**, enable one of the following options:
   - **Ligatures**: Choose "Standard Only" (recommended)
   - **Use Contextual Alternates**: Check this option
   - Any other OpenType feature option also works

Microsoft Excel applies the substitutions by default and needs no setting.
