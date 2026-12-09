# -*- coding: utf-8 -*-
"""
inline-art.py — 把圖形 path 塞入 index.html 嘅 ART_PATH

做乜？
  《小故事大次序》係單一 HTML 檔（方便老師雙擊就用、唔使裝嘢），
  所以圖形 path 要直接寫入 HTML 入面。

流程：
  1. 讀舊遊戲（《小眼睛大發現》）嘅 js/art-paths.js —— 攞現成嘅物件圖形
  2. 讀本專案 tools/art-paths-new.js —— 新生成嘅 7 個物件圖形
  3. 掃描 index.html 入面用咗邊幾個 art key
  4. 合併之後寫返入 index.html 嘅 /*__ART_PATHS__*/ 位置

用法：
  python tools/inline-art.py
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
INDEX = os.path.join(ROOT, 'index.html')
OLD = os.path.join(os.path.dirname(ROOT), 'jeng-wei', 'js', 'art-paths.js')
NEW = os.path.join(HERE, 'art-paths-new.js')
PLACEHOLDER = '/*__ART_PATHS__*/'


def read_paths(path):
    """讀 js/art-paths.js 格式：  key: "M...Z M...Z", """
    out = {}
    if not os.path.exists(path):
        return out
    with open(path, encoding='utf-8') as f:
        txt = f.read()
    for m in re.finditer(r'^\s{2}(\w+):\s*"(.*)",\s*$', txt, re.M):
        out[m.group(1)] = m.group(2)
    return out


def used_keys(html):
    keys = set()
    for m in re.finditer(r"art:\s*'([A-Za-z0-9_]+)'", html):
        keys.add(m.group(1))
    return keys


def main():
    if not os.path.exists(INDEX):
        print('搵唔到 index.html')
        sys.exit(1)

    with open(INDEX, encoding='utf-8') as f:
        html = f.read()

    old = read_paths(OLD)
    new = read_paths(NEW)
    merged = dict(old)
    merged.update(new)

    need = used_keys(html)
    missing = sorted(k for k in need if k not in merged)
    lines = []
    for k in sorted(need):
        if k in merged:
            lines.append('  %s: "%s",' % (k, merged[k]))
    block = '\n'.join(lines)

    if PLACEHOLDER not in html:
        print('HTML 入面搵唔到 %s（可能已經塞咗？）' % PLACEHOLDER)
        sys.exit(1)

    html = html.replace(PLACEHOLDER, block)
    with open(INDEX, 'w', encoding='utf-8') as f:
        f.write(html)

    print('已塞入 %d 個圖形（舊 %d 個 + 新 %d 個）' % (len(lines), len(old), len(new)))
    if missing:
        print('⚠️ 搵唔到圖形：', ', '.join(missing))
    else:
        print('全部圖形齊晒 ✅')


if __name__ == '__main__':
    main()
