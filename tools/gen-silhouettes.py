# -*- coding: utf-8 -*-
"""
gen-silhouettes.py — 《小故事大次序》新增圖形嘅「黑色剪影」AI 生成請求

沿用《小眼睛大發現》嘅工具鏈：
    AI 生成黑色剪影 → 離線追蹤輪廓 → 純向量 path → 執行時 fill 填色 + stroke 深色邊

因為遊戲卡片要準確顏色（每張卡一個色號），所以淨係攞 AI 圖嘅「外形」，
顏色由程式填，咁樣保證每張卡嘅顏色 100% 準。

用法：
  1) 改下面 OBJECTS 清單（key 要同 index.html 入面嘅 ART_PATH 一致）
  2) 產生批次請求 JSON（每次最多 10 張）：
       python tools/gen-silhouettes.py
  3) 執行生成：
       mcode-tools connector call connector__matrix__generate_image --args-file tools/batch-01.json
     回傳結果入面有 node_id
  4) 攞下載網址，存成 tools/silhouettes/<key>.jpg：
       mcode-tools get_asset_url <node_id>
  5) 追蹤輪廓 → path：
       python tools/trace-to-path.py tools/silhouettes tools/art-paths-new.js
  6) 把 path 貼返入 index.html 嘅 ART_PATH（或者用 tools/inline-art.py 自動塞）
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

# (key, 圖形描述, 中文名)
# 呢 7 個係《小眼睛大發現》冇、但《小故事大次序》需要嘅物件
OBJECTS = [
    ("bed",        "a single bed with a pillow and a folded blanket, seen from the side", "床"),
    ("door",       "a single closed door with a small round handle", "門"),
    ("comb",       "a single hair comb with evenly spaced teeth, seen from the side", "梳"),
    ("shower",     "a shower head with falling water droplets", "沖涼"),
    ("chalkboard", "a classroom blackboard on a stand with a chalk tray", "黑板"),
    ("school",     "a school building with a bell tower and a flag on top", "學校"),
    ("hand",       "a raised open hand with five fingers, palm facing forward", "舉手"),
]

TEMPLATE = (
    "A single solid black silhouette of {desc}, centered, isolated on a pure white "
    "background. Flat vector icon style, bold clean smooth edges, no interior details, "
    "no outline strokes, no shadow, no gradient, no text, no extra objects."
)

BATCH = 10  # 工具限制：每次最多 10 張


def main():
    only = []
    if len(sys.argv) > 2 and sys.argv[1] == "--only":
        only = [k.strip() for k in sys.argv[2].split(",") if k.strip()]

    chosen = OBJECTS
    if only:
        keys = set(only)
        chosen = [o for o in OBJECTS if o[0] in keys]

    requests = [{
        "prompt": TEMPLATE.format(desc=desc),
        "aspect_ratio": "1:1",
        "area": "1K",
        "output_file": key + ".jpg",
    } for key, desc, _cn in chosen]

    for f in os.listdir(HERE):
        if f.startswith("batch-") and f.endswith(".json"):
            os.remove(os.path.join(HERE, f))

    for i in range(0, len(requests), BATCH):
        chunk = requests[i:i + BATCH]
        out = os.path.join(HERE, "batch-%02d.json" % (i // BATCH + 1))
        with open(out, "w", encoding="utf-8") as f:
            json.dump({"requests": chunk}, f, ensure_ascii=True)
        print("wrote %s  (%d 張)" % (os.path.basename(out), len(chunk)))

    manifest = os.path.join(HERE, "silhouette-requests.json")
    with open(manifest, "w", encoding="utf-8") as f:
        json.dump({"requests": requests}, f, ensure_ascii=True)

    print()
    for f in sorted(x for x in os.listdir(HERE) if x.startswith("batch-")):
        print("  mcode-tools connector call connector__matrix__generate_image --args-file tools/" + f)


if __name__ == "__main__":
    main()
