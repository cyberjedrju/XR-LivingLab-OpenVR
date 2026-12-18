# Stół kreślarski: dodaje współrzędne UV (rzut pudełkowy) i wygenerowaną, powtarzalną teksturę drewna.
# Blat (z listwami pod spodem) zostaje odcięty od podstawy i podniesiony: obrót wokół przedniej krawędzi.
# Drewno: wycinek tekstury stołka (models/stool.glb, MaX3Dd, CC BY 4.0) – proste deski z prawej strony
# atlasu – obrócony tak, by słoje biegły wzdłuż blatu, i kafelkowany z odbiciem lustrzanym.
# Bez pliku stołka: wygenerowana tekstura.
# Użycie: python -I tools/wood_drafting_table.py folding_drafting_table.glb models/drafting_table.glb [nachylenie°]
import json, struct, sys, zlib, random, math
src, dst = sys.argv[1], sys.argv[2]
SLOPE = float(sys.argv[3]) if len(sys.argv) > 3 else 35.0   # docelowe nachylenie blatu (°)
import os
WOOD_SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'models', 'stool.glb')
WOOD_CROP = (655, 10, 985, 690)              # x0, y0, x1, y1 w atlasie stołka (1024 × 1024)
d = open(src, 'rb').read(); n = struct.unpack('<I', d[12:16])[0]
g = json.loads(d[20:20 + n]); binlen = struct.unpack('<I', d[20 + n:24 + n])[0]
bin_ = bytearray(d[28 + n:28 + n + binlen])

# ---- tileable wood texture (value-noise fbm, streaks along u) ----
W = H = 512
random.seed(7)
def lattice(px, py):
    return [[random.random() for _ in range(px)] for _ in range(py)]
def make_noise(px, py):
    L = lattice(px, py)
    def f(u, v):                      # u, v in [0,1), periodic
        x, y = u * px, v * py
        i, j = int(x), int(y); fx, fy = x - i, y - j
        fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy)
        i0, i1, j0, j1 = i % px, (i + 1) % px, j % py, (j + 1) % py
        a = L[j0][i0] + (L[j0][i1] - L[j0][i0]) * fx
        b = L[j1][i0] + (L[j1][i1] - L[j1][i0]) * fx
        return a + (b - a) * fy
    return f
octs = [(make_noise(4 * 2 ** k, 64 * 2 ** k), .5 ** k) for k in range(4)]
warp = make_noise(3, 6)
fine = make_noise(64, 256)
def to_srgb(c):
    c = max(0.0, min(1.0, c))
    return int(255 * (c * 12.92 if c < .0031308 else 1.055 * c ** (1 / 2.4) - .055) + .5)
base = (.27, .095, .042)                    # liniowe albedo: ciepły, rudawy brąz jak stołek, stolik i sztaluga
rows = []
for y in range(H):
    v = y / H
    row = bytearray([0])
    for x in range(W):
        u = x / W
        vv = (v + .06 * warp(u, v)) % 1.0
        s = sum(f(u, vv) * w for f, w in octs) / 1.875
        rings = .5 + .5 * math.sin(2 * math.pi * 9 * vv + 6 * s)
        k = .70 + .30 * s + .16 * rings + .08 * (fine(u, v) - .5)
        row += bytes(to_srgb(c * k) for c in base)
    rows.append(bytes(row))
def chunk(t, b): return struct.pack('>I', len(b)) + t + b + struct.pack('>I', zlib.crc32(t + b) & 0xffffffff)
png = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(b''.join(rows), 9)) + chunk(b'IEND', b'')

def png_decode(blob):
    """Minimalny dekoder PNG (8 bitów, RGB/RGBA, bez przeplotu) – bez PIL."""
    pos, idat, w = 8, b'', None
    while pos < len(blob):
        ln = struct.unpack('>I', blob[pos:pos + 4])[0]; typ = blob[pos + 4:pos + 8]; dat = blob[pos + 8:pos + 8 + ln]
        if typ == b'IHDR': w, h, bd, ct = struct.unpack('>IIBB', dat[:10])
        elif typ == b'IDAT': idat += dat
        pos += 12 + ln
    bpp = {2: 3, 6: 4}[ct]; raw = zlib.decompress(idat); stride = w * bpp
    out, prev, i = [], bytearray(stride), 0
    for _ in range(h):
        f = raw[i]; line = bytearray(raw[i + 1:i + 1 + stride]); i += 1 + stride
        for x in range(stride):
            a = line[x - bpp] if x >= bpp else 0; b = prev[x]; c = prev[x - bpp] if x >= bpp else 0
            if f == 1: line[x] = (line[x] + a) & 255
            elif f == 2: line[x] = (line[x] + b) & 255
            elif f == 3: line[x] = (line[x] + (a + b) // 2) & 255
            elif f == 4:
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                line[x] = (line[x] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        out.append(line); prev = line
    return w, h, bpp, out
ASPECT = 1.0
if os.path.exists(WOOD_SRC):
    sd = open(WOOD_SRC, 'rb').read(); sn = struct.unpack('<I', sd[12:16])[0]; sg = json.loads(sd[20:20 + sn])
    sm = sg['materials'][0]['pbrMetallicRoughness']['baseColorTexture']['index']
    sv = sg['bufferViews'][sg['images'][sg['textures'][sm]['source']]['bufferView']]
    w0, h0, bpp, img = png_decode(sd[28 + sn + sv.get('byteOffset', 0):][:sv['byteLength']])
    x0, y0, x1, y1 = WOOD_CROP
    # transpozycja: pionowe słoje atlasu biegną teraz wzdłuż u (poziomo w obrazie)
    W, H = y1 - y0, x1 - x0
    rows = [bytes([0]) + b''.join(bytes(img[y0 + c][(x0 + r) * bpp:(x0 + r) * bpp + 3]) for c in range(W)) for r in range(H)]
    png = png[:8] + chunk(b'IHDR', struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(b''.join(rows), 9)) + chunk(b'IEND', b'')
    ASPECT = H / float(W)
    print('wood from stool texture: %d x %d' % (W, H))

# ---- UVs ----
acc, bvs = g['accessors'], g['bufferViews']
def read_vec3(ai):
    a = acc[ai]; bv = bvs[a['bufferView']]
    off = bv.get('byteOffset', 0) + a.get('byteOffset', 0); st = bv.get('byteStride', 12)
    return [struct.unpack_from('<3f', bin_, off + i * st) for i in range(a['count'])]
def align():
    while len(bin_) % 4: bin_.append(0)
TILE = 30.0                                  # model units (inches) per texture repeat
def read_idx(ai):
    a = acc[ai]; bv = bvs[a['bufferView']]; off = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    fmt, sz = {5125: ('<I', 4), 5123: ('<H', 2), 5121: ('<B', 1)}[a['componentType']]
    return [struct.unpack_from(fmt, bin_, off + i * sz)[0] for i in range(a['count'])]
def add_view(data, target):
    align(); bvs.append({'buffer': 0, 'byteOffset': len(bin_), 'byteLength': len(data), 'target': target}); bin_.extend(data)
    return len(bvs) - 1
def add_acc(data, count, typ, comp=5126, target=34962, mm=None):
    a = {'bufferView': add_view(data, target), 'componentType': comp, 'count': count, 'type': typ}
    if mm: a['min'], a['max'] = mm
    acc.append(a); return len(acc) - 1
# --- blat: trójkąty leżące w całości do 3 cali pod powierzchnią blatu (sama płyta + listwy pod nią)
body = g['meshes'][1]['primitives'][0]
BP, BN = read_vec3(body['attributes']['POSITION']), read_vec3(body['attributes']['NORMAL'])
BI = read_idx(body['indices'])
hi_pts = [v for v in BP if v[2] > 28]
xl = min(v[0] for v in hi_pts); xh = max(v[0] for v in hi_pts)
zl = max(v[2] for v in hi_pts if abs(v[0] - xl) < .5); zh = max(v[2] for v in hi_pts if abs(v[0] - xh) < .5)
sl = (zh - zl) / (xh - xl)
below = lambda v: (zl + sl * (v[0] - xl)) - v[2]
top_t, base_t = [], []
for t in range(0, len(BI), 3):
    tri = BI[t:t + 3]
    (top_t if all(-.05 < below(BP[i]) < 3.0 for i in tri) else base_t).append(tri)
old = math.degrees(math.atan(-sl)); th = math.radians(SLOPE - old)
c, s_ = math.cos(th), math.sin(th)
def rot(v, pivot):                            # obrót w płaszczyźnie xz: tył blatu (mniejsze x) idzie w górę
    dx, dz = v[0] - pivot[0], v[2] - pivot[1]
    return (pivot[0] + c * dx + s_ * dz, v[1], pivot[1] - s_ * dx + c * dz)
pivot = (xh, zh)                              # przednia (niższa) krawędź zostaje na miejscu
def uv_of(v, nrm):
    x, y, z = v; ax, ay, az = (abs(q) for q in nrm)
    tv = TILE * ASPECT
    if az >= ax and az >= ay: return x / TILE, y / tv
    if ax >= ay: return z / TILE, y / tv
    return z / TILE, x / tv
# nowy prymityw blatu: własne wierzchołki (obrócone), UV liczone przed obrotem
remap, tp, tn, tu, ti = {}, bytearray(), bytearray(), bytearray(), bytearray()
mn, mx = [1e9] * 3, [-1e9] * 3
for tri in top_t:
    for i in tri:
        if i not in remap:
            remap[i] = len(remap)
            q = rot(BP[i], pivot); nq = rot(BN[i], (0.0, 0.0))
            tp += struct.pack('<3f', *q); tn += struct.pack('<3f', *nq); tu += struct.pack('<2f', *uv_of(BP[i], BN[i]))
            mn = [min(a, b) for a, b in zip(mn, q)]; mx = [max(a, b) for a, b in zip(mx, q)]
        ti += struct.pack('<I', remap[i])
top_prim = {'attributes': {'POSITION': add_acc(tp, len(remap), 'VEC3', mm=(mn, mx)), 'NORMAL': add_acc(tn, len(remap), 'VEC3'),
                           'TEXCOORD_0': add_acc(tu, len(remap), 'VEC2')},
            'indices': add_acc(ti, len(top_t) * 3, 'SCALAR', 5125, 34963), 'material': 0, 'mode': 4}
# podpórki: pionowe listwy od szczytu tylnych nóg do spodu podniesionego blatu
def post(cx, cy, z0, z1, h):
    pos, nor, uvs, idx = bytearray(), bytearray(), bytearray(), bytearray()
    faces = (((1, 0, 0), 0, 1), ((-1, 0, 0), 0, 1), ((0, 1, 0), 1, 0), ((0, -1, 0), 1, 0), ((0, 0, 1), 0, 1), ((0, 0, -1), 0, 1))
    k = 0
    for nrm, _, _ in faces:
        if nrm[2]:
            z = z1 if nrm[2] > 0 else z0
            quad = [(cx - h, cy - h, z), (cx + h, cy - h, z), (cx + h, cy + h, z), (cx - h, cy + h, z)]
        elif nrm[0]:
            x = cx + h * nrm[0]
            quad = [(x, cy - h, z0), (x, cy + h, z0), (x, cy + h, z1), (x, cy - h, z1)]
        else:
            y = cy + h * nrm[1]
            quad = [(cx - h, y, z0), (cx + h, y, z0), (cx + h, y, z1), (cx - h, y, z1)]
        for v in quad:
            pos += struct.pack('<3f', *v); nor += struct.pack('<3f', *nrm); uvs += struct.pack('<2f', *uv_of(v, nrm))
        idx += struct.pack('<6I', k, k + 1, k + 2, k, k + 2, k + 3); k += 4
    return pos, nor, uvs, idx
legs = [v for v in BP if v[2] > 28.5 and abs(v[0] - 1.88) < 2.0 and below(v) >= 3.0]
tan_new = math.tan(math.radians(SLOPE))
under = lambda x: zh + tan_new * (xh - x) - .75 / math.cos(math.radians(SLOPE))   # spód blatu nad punktem x
pp, pn, pu, pi_, cnt = bytearray(), bytearray(), bytearray(), bytearray(), 0
for side in (lambda v: v[1] < 16.8, lambda v: v[1] >= 16.8):
    q = [v for v in legs if side(v)]
    cx = sum(v[0] for v in q) / len(q); cy = sum(v[1] for v in q) / len(q)
    a, b_, c_, d_ = post(cx, cy, 27.0, under(cx) + .3, .6)
    pi_ += b''.join(struct.pack('<I', i + cnt) for i in struct.unpack('<%dI' % (len(d_) // 4), d_))
    pp += a; pn += b_; pu += c_; cnt += len(a) // 12
    print('post at', round(cx, 2), round(cy, 2), 'height', round(under(cx) + .3 - 27.0, 1))
post_prim = {'attributes': {'POSITION': add_acc(pp, cnt, 'VEC3', mm=([min(struct.unpack_from('<3f', pp, i)[j] for i in range(0, len(pp), 12)) for j in range(3)],
                                                                     [max(struct.unpack_from('<3f', pp, i)[j] for i in range(0, len(pp), 12)) for j in range(3)])),
                             'NORMAL': add_acc(pn, cnt, 'VEC3'), 'TEXCOORD_0': add_acc(pu, cnt, 'VEC2')},
             'indices': add_acc(pi_, len(pi_) // 4, 'SCALAR', 5125, 34963), 'material': 0, 'mode': 4}
# listwa na ołówek przy przedniej (dolnej) krawędzi blatu: 1 × 1 cal, obrócona razem z blatem
ys = [BP[i][1] for tri in top_t for i in tri]
y0, y1 = min(ys), max(ys)
lp, ln, lu, li = bytearray(), bytearray(), bytearray(), bytearray()
X0, X1, Z0, Z1 = xh - 1.0, xh, zh, zh + 1.0
quads = (((0, 0, 1), [(X0, y0, Z1), (X1, y0, Z1), (X1, y1, Z1), (X0, y1, Z1)]),
         ((1, 0, 0), [(X1, y0, Z0), (X1, y1, Z0), (X1, y1, Z1), (X1, y0, Z1)]),
         ((-1, 0, 0), [(X0, y0, Z0), (X0, y0, Z1), (X0, y1, Z1), (X0, y1, Z0)]),
         ((0, 1, 0), [(X0, y1, Z0), (X0, y1, Z1), (X1, y1, Z1), (X1, y1, Z0)]),
         ((0, -1, 0), [(X0, y0, Z0), (X1, y0, Z0), (X1, y0, Z1), (X0, y0, Z1)]))
k = 0
for nrm, quad in quads:
    for v in quad:
        lp += struct.pack('<3f', *rot(v, pivot)); ln += struct.pack('<3f', *rot(nrm, (0.0, 0.0))); lu += struct.pack('<2f', *uv_of(v, nrm))
    li += struct.pack('<6I', k, k + 1, k + 2, k, k + 2, k + 3); k += 4
lmm = [[f(struct.unpack_from('<3f', lp, i)[j] for i in range(0, len(lp), 12)) for j in range(3)] for f in (min, max)]
ledge_prim = {'attributes': {'POSITION': add_acc(lp, k, 'VEC3', mm=lmm), 'NORMAL': add_acc(ln, k, 'VEC3'), 'TEXCOORD_0': add_acc(lu, k, 'VEC2')},
              'indices': add_acc(li, len(li) // 4, 'SCALAR', 5125, 34963), 'material': 0, 'mode': 4}
bi = bytearray(b''.join(struct.pack('<3I', *tri) for tri in base_t))
body['indices'] = add_acc(bi, len(base_t) * 3, 'SCALAR', 5125, 34963)
print('top triangles', len(top_t), 'base triangles', len(base_t), 'slope %.1f -> %.1f' % (old, SLOPE))
for mi in (0, 1):
    p = g['meshes'][mi]['primitives'][0]
    P, N = read_vec3(p['attributes']['POSITION']), read_vec3(p['attributes']['NORMAL'])
    uv = bytearray()
    for (x, y, z), (nx, ny, nz) in zip(P, N):
        ax, ay, az = abs(nx), abs(ny), abs(nz)
        uv += struct.pack('<2f', *uv_of((x, y, z), (nx, ny, nz)))
    align(); bvs.append({'buffer': 0, 'byteOffset': len(bin_), 'byteLength': len(uv), 'target': 34962}); bin_ += uv
    acc.append({'bufferView': len(bvs) - 1, 'componentType': 5126, 'count': len(P), 'type': 'VEC2'})
    p['attributes']['TEXCOORD_0'] = len(acc) - 1
    p['material'] = 0
align(); bvs.append({'buffer': 0, 'byteOffset': len(bin_), 'byteLength': len(png)}); bin_ += png
g['images'] = [{'bufferView': len(bvs) - 1, 'mimeType': 'image/png'}]
g['samplers'] = [{'magFilter': 9729, 'minFilter': 9987, 'wrapS': 33648, 'wrapT': 33648}]
g['textures'] = [{'sampler': 0, 'source': 0}]
g['materials'] = [{'name': 'wood', 'doubleSided': True,
                   'pbrMetallicRoughness': {'baseColorTexture': {'index': 0}, 'metallicFactor': 0.0, 'roughnessFactor': .55}}]
# keep only the outward surfaces: drop the duplicate back faces (mesh 2) and the edge lines (mesh 3)
g['nodes'][1]['children'] = [2, 3]
g['meshes'] = g['meshes'][:2]
g['meshes'][1]['primitives'] += [top_prim, post_prim, ledge_prim]
for nd in g['nodes']:
    if nd.get('mesh', -1) >= 2: del nd['mesh']
align(); g['buffers'] = [{'byteLength': len(bin_)}]
js = json.dumps(g, separators=(',', ':')).encode(); js += b' ' * ((4 - len(js) % 4) % 4)
open(dst, 'wb').write(b'glTF' + struct.pack('<II', 2, 28 + len(js) + len(bin_) + 0) + struct.pack('<I', len(js)) + b'JSON' + js + struct.pack('<I', len(bin_)) + b'BIN\x00' + bin_)
print('ok', len(js) + len(bin_))
