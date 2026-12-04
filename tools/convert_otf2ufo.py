# [UFO Extractor](https://github.com/robotools/extractor)

import defcon
import extractor

ufo = defcon.Font()
extractor.extractUFO("SawarabiMincho-Regular.ttf", ufo)
ufo.save("unchi.ufo")
