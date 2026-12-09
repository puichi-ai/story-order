# -*- coding: utf-8 -*-
"""
fetch-scenes.py — 由生成結果攞圖 → 落載 → 壓縮去 images/

做乜？
  AI 生成出嚟係 1K 大 JPEG（每張 200-300KB），太重。
  呢個 script 會：
    1. 讀 tools/_res-*.json（每批嘅 node_id / file_name）
    2. 用 mcode-tools get_asset_url 攞下載網址
    3. 落載原始圖去 tools/scenes_raw/
    4. 縮到 512×512、存成 images/<scene>.jpg（q82）
       （512px 印 28mm 約 460 DPI，印刷綽綽有餘）

用法：
  python tools/fetch-scenes.py
"""
import glob
import io
import json
import os
import re
import subprocess
import sys
import urllib.request

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RAW = os.path.join(HERE, 'scenes_raw')
OUT = os.path.join(ROOT, 'images')
SIZE = 512


def node_map():
    out = {}
    for p in sorted(glob.glob(os.path.join(HERE, '_res-*.json'))):
        txt = io.open(p, encoding='utf-8-sig').read().strip()
        if not txt:
            continue
        try:
            j = json.loads(txt)
        except ValueError:
            print('  ! 讀唔到', os.path.basename(p))
            continue
        for item in j.get('success_items') or []:
            key = os.path.splitext(item['file_name'])[0]
            # 生成服務有時會改檔名（"shower (1)"），去掉括號
            key = re.sub(r'\s*\(\d+\)$', '', key)
            out[key] = item['node_id']
    return out


def download(key, node):
    raw_path = os.path.join(RAW, key + '.jpg')
    if os.path.exists(raw_path) and os.path.getsize(raw_path) > 1000:
        return raw_path, True
    try:
        # mcode-tools 係 .cmd 包裝器，Python 直接執行唔到，要經 shell
        r = subprocess.run('mcode-tools get_asset_url ' + node,
                           shell=True, capture_output=True, text=True, timeout=180)
        url = json.loads(r.stdout.strip())['download_url']
    except Exception as e:
        print('  ! %s 攞網址失敗：%s' % (key, e))
        return None, False
    try:
        urllib.request.urlretrieve(url, raw_path)
    except Exception as e:
        print('  ! %s 下載失敗：%s' % (key, e))
        return None, False
    return raw_path, True


def main():
    os.makedirs(RAW, exist_ok=True)
    os.makedirs(OUT, exist_ok=True)
    nodes = node_map()
    print('生成結果：%d 張' % len(nodes))
    ok = fail = 0
    for key, node in sorted(nodes.items()):
        raw_path, got = download(key, node)
        if not got:
            fail += 1
            continue
        try:
            im = Image.open(raw_path).convert('RGB').resize((SIZE, SIZE), Image.LANCZOS)
            p = os.path.join(OUT, key + '.jpg')
            im.save(p, 'JPEG', quality=82, optimize=True)
            ok += 1
        except Exception as e:
            print('  ! %s 轉換失敗：%s' % (key, e))
            fail += 1
    print('完成：成功 %d 張，失敗 %d 張 → %s' % (ok, fail, OUT))
    if fail:
        sys.exit(1)


if __name__ == '__main__':
    main()
