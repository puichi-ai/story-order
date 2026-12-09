# -*- coding: utf-8 -*-
"""
trace-to-path.py — 把 AI 生成嘅剪影圖轉成 SVG path（寫入 js/art-paths.js）

點解唔直接用 PNG？
  呢個遊戲最主要係教「顏色」，每張卡嘅顏色必須係準確色號。
  AI 生成嘅圖唔可能保證係紅色／藍色。所以：
    AI 圖 → 追蹤輪廓 → 純向量 path → 執行時用 fill 填色、stroke 加深色邊
  好處：顏色 100% 準、離線、放大都唔會模糊、檔案細。

用法：
    python tools/trace-to-path.py <圖片目錄> [輸出js]
    例：python tools/trace-to-path.py tools/silhouettes
    （會「合併」寫入：圖片目錄入面有嘅會更新，舊嘅會保留。）

需要：pip install pillow
"""
import os
import sys

try:
    from PIL import Image, ImageFilter
except ImportError:
    print("需要 Pillow：python -m pip install pillow")
    sys.exit(1)

VB = 120.0        # SVG viewBox 大細
PAD = 7.0         # 留白
RES = 512         # 追蹤用嘅解析度
MIN_AREA = 60     # 太細嘅碎塊（雜點）丟棄

# 以 (x 右, y 下) 計，順時針 8 方向
DIRS = [(0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1)]
DIR_INDEX = {d: i for i, d in enumerate(DIRS)}

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(os.path.dirname(HERE), 'js', 'art-paths.js')


def load_mask(path):
    """讀圖 → 灰度 → 縮到 RES → 輕微模糊 → 二值化"""
    im = Image.open(path).convert("L")
    im = im.resize((RES, RES), Image.LANCZOS)
    im = im.filter(ImageFilter.GaussianBlur(0.8))
    px = im.load()
    return [[1 if px[x, y] < 140 else 0 for x in range(RES)] for y in range(RES)]


def components(mask, value):
    """搵出所有 value==1 嘅 4-連通塊，回傳 [(cells, touches_border)]"""
    seen = [[False] * RES for _ in range(RES)]
    out = []
    for y0 in range(RES):
        for x0 in range(RES):
            if mask[y0][x0] != value or seen[y0][x0]:
                continue
            stack = [(x0, y0)]
            seen[y0][x0] = True
            cells = []
            touches = False
            while stack:
                x, y = stack.pop()
                cells.append((x, y))
                if x == 0 or y == 0 or x == RES - 1 or y == RES - 1:
                    touches = True
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < RES and 0 <= ny < RES and not seen[ny][nx] and mask[ny][nx] == value:
                        seen[ny][nx] = True
                        stack.append((nx, ny))
            out.append((cells, touches))
    return out


def moore_trace(mask, start, bstart):
    """Moore-neighbour tracing（8 連通）：由 start 出發，bstart 係上一個位置。
    回傳封閉輪廓（像素中心），失敗回傳 None。"""
    w = h = RES
    cur = start
    b = bstart
    try:
        bidx = DIR_INDEX[(b[0] - cur[0], b[1] - cur[1])]
    except KeyError:
        return None
    contour = [cur]
    guard = 0
    while guard < 200000:
        guard += 1
        found = None
        for j in range(1, 9):
            idx = (bidx + j) % 8
            dx, dy = DIRS[idx]
            n = (cur[0] + dx, cur[1] + dy)
            if 0 <= n[0] < w and 0 <= n[1] < h and mask[n[1]][n[0]]:
                found = (n, idx, j)
                break
        if not found:
            return None
        n, nidx, k = found
        bdx, bdy = DIRS[(bidx + k - 1) % 8]
        nb = (cur[0] + bdx, cur[1] + bdy)
        cur = n
        contour.append(cur)
        d = (nb[0] - cur[0], nb[1] - cur[1])
        if d not in DIR_INDEX:
            return None
        bidx = DIR_INDEX[d]
        # Jacob 終止條件：第二次進入起點像素就算收工
        if len(contour) > 3 and cur == start:
            break
    else:
        return None
    if len(contour) < 4:
        return None
    return contour


def trace_component(cells):
    """對一個 4-連通塊做 Moore tracing（外圈 + 內洞）"""
    sub = [[0] * RES for _ in range(RES)]
    for (x, y) in cells:
        sub[y][x] = 1
    start = None
    for y in range(RES):
        row = sub[y]
        for x in range(RES):
            if row[x]:
                start = (x, y)
                break
        if start:
            break
    if not start:
        return []
    outer = moore_trace(sub, start, (start[0] - 1, start[1]))
    if not outer:
        return []
    contours = [outer]

    # 內洞：背景入面唔掂到邊嘅塊
    inv = [[1 - v for v in row] for row in sub]
    for cells_bg, touches in components(inv, 1):
        if touches:
            continue
        hsub = [[0] * RES for _ in range(RES)]
        for (x, y) in cells_bg:
            hsub[y][x] = 1
        cand = None
        bst = None
        for (x, y) in cells_bg:
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < RES and 0 <= ny < RES and sub[ny][nx]:
                    cand = (x, y)
                    bst = (nx, ny)
                    break
            if cand:
                break
        if not cand:
            continue
        hole = moore_trace(hsub, cand, bst)
        if hole:
            contours.append(hole)
    return contours


def rdp(points, eps):
    """Ramer–Douglas–Peucker 簡化"""
    if len(points) < 3:
        return points

    def rdp(pts):
        if len(pts) < 3:
            return pts
        x1, y1 = pts[0]
        x2, y2 = pts[-1]
        dx, dy = x2 - x1, y2 - y1
        norm = (dx * dx + dy * dy) ** 0.5
        best, bi = -1.0, 0
        for i in range(1, len(pts) - 1):
            x, y = pts[i]
            if norm == 0:
                d = ((x - x1) ** 2 + (y - y1) ** 2) ** 0.5
            else:
                d = abs(dy * x - dx * y + x2 * y1 - y2 * x1) / norm
            if d > best:
                best, bi = d, i
        if best > eps:
            left = rdp(pts[:bi + 1])
            right = rdp(pts[bi:])
            return left[:-1] + right
        return [pts[0], pts[-1]]

    return rdp(points)


def poly_area(poly):
    a = 0.0
    for i in range(len(poly) - 1):
        x1, y1 = poly[i]
        x2, y2 = poly[i + 1]
        a += x1 * y2 - x2 * y1
    return abs(a) / 2


def path_for_object(path, eps=1.6):
    mask = load_mask(path)
    comps = components(mask, 1)
    comps = [c for c in comps if len(c[0]) >= MIN_AREA]
    if not comps:
        return None, 0
    comps.sort(key=lambda c: -len(c[0]))
    keep = comps[:6]

    polys = []
    for cells, _t in keep:
        polys.extend(trace_component(cells))
    polys = [p for p in polys if p]
    if not polys:
        return None, 0

    simplified = []
    for poly in polys:
        s = rdp(poly, eps)
        if len(s) >= 4:
            simplified.append(s)
    if not simplified:
        return None, 0

    allpts = [p for poly in polys for p in poly]
    minx = min(p[0] for p in allpts)
    maxx = max(p[0] for p in allpts)
    miny = min(p[1] for p in allpts)
    maxy = max(p[1] for p in allpts)
    w = max(maxx - minx, 1e-6)
    h = max(maxy - miny, 1e-6)
    s = min((VB - 2 * PAD) / w, (VB - 2 * PAD) / h)
    ox = (VB - w * s) / 2.0 - minx * s
    oy = (VB - h * s) / 2.0 - miny * s

    parts = []
    for poly in simplified:
        pts = [(round(x * s + ox, 2), round(y * s + oy, 2)) for (x, y) in poly]
        parts.append("M" + " ".join("%s %s" % (p[0], p[1]) for p in pts) + "Z")
    return " ".join(parts), sum(len(p) for p in simplified)


def load_existing(out_js):
    """讀返已經喺 js/art-paths.js 入面嘅圖形，令新增時唔會洗掉舊嘅"""
    if not os.path.exists(out_js):
        return {}
    try:
        with open(out_js, encoding="utf-8") as f:
            txt = f.read()
    except OSError:
        return {}
    import re
    out = {}
    for m in re.finditer(r'^\s{2}(\w+):\s*"(.*)",\s*$', txt, re.M):
        out[m.group(1)] = m.group(2)
    return out


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    img_dir = sys.argv[1]
    out_js = sys.argv[2] if len(sys.argv) > 2 else DEFAULT_OUT

    names = sorted(f for f in os.listdir(img_dir) if f.lower().endswith((".png", ".jpg", ".jpeg")))
    result = load_existing(out_js)
    before = len(result)
    updated = []
    for fname in names:
        key = os.path.splitext(fname)[0]
        d, npts = path_for_object(os.path.join(img_dir, fname))
        if d:
            result[key] = d
            updated.append(key)
            print("%-12s ok  %5d pts  %6d chars" % (key, npts, len(d)))
        else:
            print("%-12s FAILED" % key)

    with open(out_js, "w", encoding="utf-8") as f:
        f.write("/* 自動產生：AI 生成嘅物件剪影 → SVG path（執行時填色） */\n")
        f.write("const ART_PATH = {\n")
        for k in sorted(result):
            f.write('  %s: "%s",\n' % (k, result[k]))
        f.write("};\n")
    print("wrote", out_js)
    print("  新增／更新 %d 個，原本 %d 個 → 而家 %d 個" % (len(updated), before, len(result)))


if __name__ == "__main__":
    main()
