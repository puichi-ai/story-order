# -*- coding: utf-8 -*-
"""
scenes.py — 《小故事大次序》場景插畫 prompt 庫

做乜？
  原本啲圖卡係「黑色剪影」，冇背景、冇人物。
  而家改成 AI 場景插畫：每張卡畫成「小朋友做緊一件事 + 環境背景」，
  全套同一個主角、同一個畫風。

兩個關鍵設計：
  1. 同一個角色描述寫死喺 CHAR → 90 張圖睇落係同一個小朋友
  2. 同一個「場景」只用一張圖（scene id）→ 生活自理同角色故事入面
     相同嘅場景（例如「起床」）共用同一張圖，慳圖又保持一致

輸出：
  tools/batch-01.json ... （每次最多 10 張）
  tools/scenes.json        （場景 id → prompt + 對應故事步驟）

用法：
  python tools/scenes.py              # 產生全部批次
  python tools/scenes.py --sample     # 只出樣板（6 張）
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

# ---------- 統一主角（全套只有一個小朋友） ----------
CHAR = ("a cheerful 8-year-old Hong Kong child with short black hair and a round friendly face, "
        "wearing a yellow t-shirt and blue shorts")

# ---------- 統一畫風 ----------
STYLE = ("flat vector illustration for a children's educational game, bold clean dark outlines, "
         "flat solid colours, simple uncluttered background, warm friendly mood, "
         "the child clearly visible in the centre of the picture, "
         "no text, no letters, no words, no watermark, square composition")

# ---------- 場景 id → 描述 ----------
SCENES = {
    # 生活自理
    "wake_bed":     "waking up in bed and stretching, in a small sunny bedroom with a window and curtains",
    "brush_teeth":  "brushing his teeth with a toothbrush, standing at a sink with a mirror, in a bathroom",
    "wash_face":    "drying his face with a towel, in a bathroom with a sink",
    "eat_breakfast":"eating breakfast from a bowl at a dining table, in a home dining room",
    "pack_bag":     "putting on his school backpack, standing in a home hallway near the door",
    "open_door":    "opening the front door and stepping out, in a home entrance",
    "comb_hair":    "combing his hair in front of a bathroom mirror",
    "dress_shirt":  "pulling on a t-shirt, standing in a bedroom",
    "wear_socks":   "pulling a sock onto his foot, sitting on the edge of a bed",
    "wear_shoes":   "putting on his shoes, sitting on the floor near the door",
    "ride_bus":     "sitting inside a bus and looking out of the window, seats and handrail visible",
    "wave_out":     "walking out of the house with his backpack on, waving, on a sunny street",
    "shower":       "taking a shower under a shower head, in a simple tiled bathroom",
    "dry_body":     "drying himself with a towel, in the bathroom",
    "eat_dinner":   "eating dinner from a bowl at a table, in a home dining room in the evening",
    "drink_water":  "drinking a glass of water at the dining table",
    "read_book":    "reading a picture book on a sofa with a lamp, in a living room",
    "sleep_bed":    "lying in bed under a blanket ready to sleep, in a quiet bedroom at night",
    "night_window": "looking out of a window at the night sky with the moon and stars",
    "take_bag":     "picking up a shoulder bag, in a home hallway",
    "ride_bicycle": "riding a bicycle on a path, with trees around",
    "park_arrive":  "standing in a park with grass and trees, holding a ball",
    "play_ball":    "playing with a ball on the grass in a park",
    "icecream":     "eating an ice cream cone, standing in a park",
    # 校園生活
    "school_gate":  "standing in front of a small school building with a flag, wearing his backpack",
    "enter_classroom":"walking into a classroom and taking a seat at a desk",
    "clock_in_class":"sitting at a desk and looking up at a wall clock, in a classroom",
    "write_desk":   "writing with a pencil in an open notebook at a school desk",
    "take_book":    "taking a book out of his school bag at a classroom desk",
    "look_board":   "looking at the blackboard while sitting at his desk, in a classroom",
    "raise_hand":   "raising his hand to answer a question, in a classroom",
    "bell_pack":    "packing his books into his backpack when the bell rings, in a classroom",
    "pack_books":   "closing his school bag on the desk after packing, in a classroom",
    "put_pen_down": "putting down his pencil and closing his notebook on the desk",
    "canteen_lunch":"eating lunch from a tray at a school canteen table",
    "drink_soup":   "drinking soup from a bowl at the canteen table",
    "wipe_mouth":   "wiping his mouth with a napkin at the canteen table",
    "eat_apple":    "eating an apple at the canteen table",
    "stack_books":  "stacking his books neatly on the classroom desk",
    "wear_bag_walk":"wearing his backpack and walking towards the classroom door",
    "bus_steps":    "climbing the steps into a school bus",
    "home_arrive":  "opening his home door and stepping inside, in a home entrance",
    "meet_dog":     "meeting a small friendly dog on the street near his home",
    "corridor_water":"drinking water from a bottle in a school corridor",
    "play_ball_friend":"playing ball with another child in the school playground",
    "school_bell":  "hearing the school bell and looking up, in a school corridor",
    "return_class": "walking back into the classroom holding his notebook",
    "new_book":     "opening a new textbook and looking at the page at his desk",
    # 角色故事／家務／生日會
    "wash_dishes":  "washing dishes at a kitchen sink, with soap bubbles",
    "wash_cup":     "rinsing a cup under the tap at a kitchen sink",
    "wipe_table":   "wiping the table with a cloth, in a home dining room",
    "fold_shirt":   "folding a t-shirt neatly on a table",
    "gift_box":     "carefully placing a wrapped gift box on a shelf",
    "flower_vase":  "putting a flower into a vase on a table",
    "eat_cake":     "eating a slice of birthday cake with a party hat on, at a party table",
    "balloon":      "blowing up a colourful party balloon, at a party",
    "open_gift":    "opening a wrapped present box with a ribbon, at a party",
    "wear_hat":     "putting a party hat on his head, at a party",
    "see_butterfly":"watching a butterfly that is flying near a flower, in a garden",
}

# ---------- 故事 id → 6 個場景 id ----------
STORY_SCENES = {
    "h1": ["wake_bed", "brush_teeth", "wash_face", "eat_breakfast", "pack_bag", "open_door"],
    "h2": ["comb_hair", "dress_shirt", "wear_socks", "wear_shoes", "pack_bag", "ride_bus"],
    "h3": ["open_door", "ride_bus", "school_gate", "enter_classroom", "clock_in_class", "write_desk"],
    "h4": ["shower", "dry_body", "comb_hair", "dress_shirt", "pack_bag", "wave_out"],
    "h5": ["eat_dinner", "drink_water", "brush_teeth", "read_book", "sleep_bed", "night_window"],
    "h6": ["take_bag", "open_door", "ride_bicycle", "park_arrive", "play_ball", "icecream"],
    "s1": ["wake_bed", "brush_teeth", "eat_breakfast", "wear_shoes", "pack_bag", "ride_bus"],
    "s2": ["take_book", "look_board", "write_desk", "raise_hand", "bell_pack", "pack_books"],
    "s3": ["clock_in_class", "put_pen_down", "canteen_lunch", "drink_soup", "wipe_mouth", "eat_apple"],
    "s4": ["bell_pack", "stack_books", "wear_bag_walk", "bus_steps", "home_arrive", "meet_dog"],
    "s5": ["corridor_water", "play_ball_friend", "school_bell", "return_class", "write_desk", "new_book"],
    "t1": ["wake_bed", "brush_teeth", "eat_breakfast", "pack_bag", "ride_bus", "play_ball_friend"],
    "t2": ["take_bag", "open_door", "park_arrive", "icecream", "home_arrive", "see_butterfly"],
    "t3": ["wash_dishes", "wash_cup", "wipe_table", "fold_shirt", "gift_box", "flower_vase"],
    "t4": ["eat_cake", "balloon", "play_ball", "open_gift", "wear_hat", "icecream"],
}

# 主角大頭像（故事關個頭、列印封面用）
PORTRAIT = ("a cheerful 8-year-old Hong Kong child with short black hair and a round friendly face, "
            "wearing a yellow t-shirt and blue shorts, smiling and waving, head and shoulders only, "
            "plain simple light background")

BATCH = 10


def prompt_for(scene_id):
    return "%s, %s. %s" % (CHAR, SCENES[scene_id], STYLE)


def main():
    sample = "--sample" in sys.argv
    skip = set()
    for a in sys.argv:
        if a.startswith("--skip="):
            skip = set(x.strip() for x in a.split("=", 1)[1].split(",") if x.strip())
    if sample:
        ids = ["wake_bed", "brush_teeth", "eat_breakfast", "ride_bus", "eat_cake", "portrait"]
    else:
        ids = sorted(SCENES.keys()) + ["portrait"]
    if skip:
        ids = [i for i in ids if i not in skip]

    requests = []
    for sid in ids:
        if sid == "portrait":
            desc = PORTRAIT + ". " + STYLE
        else:
            desc = prompt_for(sid)
        requests.append({
            "prompt": desc,
            "aspect_ratio": "1:1",
            "area": "1K",
            "output_file": sid + ".jpg",
        })

    for f in os.listdir(HERE):
        if f.startswith("batch-") and f.endswith(".json"):
            os.remove(os.path.join(HERE, f))

    for i in range(0, len(requests), BATCH):
        chunk = requests[i:i + BATCH]
        out = os.path.join(HERE, "batch-%02d.json" % (i // BATCH + 1))
        with open(out, "w", encoding="utf-8") as f:
            json.dump({"requests": chunk}, f, ensure_ascii=True)
        print("wrote %s  (%d 張)" % (os.path.basename(out), len(chunk)))

    with open(os.path.join(HERE, "scenes.json"), "w", encoding="utf-8") as f:
        json.dump({"scenes": SCENES, "storyScenes": STORY_SCENES,
                   "char": CHAR, "style": STYLE, "portrait": PORTRAIT},
                  f, ensure_ascii=True, indent=1)

    print()
    for f in sorted(x for x in os.listdir(HERE) if x.startswith("batch-")):
        print("  mcode-tools connector call connector__matrix__generate_image --args-file tools/" + f)


if __name__ == "__main__":
    main()
