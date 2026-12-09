"""Make the reading tables the build reads from the readings data in res/phonics.

Run in this order (each reads what the one before writes):

1. make_unicode_pinyin_map_table: outputs/merged-mapping-table.txt
2. make_pattern_table: outputs/duoyinzi_*

format_phrases and validate_phrase check and tidy phrases.txt.
"""
