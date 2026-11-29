"""Export every skin (refresh.ALL) and its icon into the plugin.

    python3 build_all.py <plugin skins dir>
"""
import sys
import build_skins as B
import refresh as R

if __name__ == "__main__":
    res = sys.argv[1]
    for skin in R.ALL:
        print(skin.id, "verts/faces/moving/palette", B.export(skin, f"{res}/{skin.id}.json"))
        R.make_icon(skin).save(f"{res}/{skin.id}_icon.png")
