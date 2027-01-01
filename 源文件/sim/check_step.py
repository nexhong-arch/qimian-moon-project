"""读回 STEP：①外壳零件和打印网格比表面 ②24 个模块的实体个数、位置大小和展示页数据比 ③插头线每一芯的名字、位置和走线结果比"""
import sys, json, re, numpy as np, os
sys.path.insert(0, '../build'); os.chdir(os.path.dirname(os.path.abspath(__file__)) or '.')
HERE = os.getcwd(); F = os.path.abspath(sys.argv[1]); os.chdir('../build')
from step_read import read, mesh_dist, M, ProcessPoolExecutor
from pathlib import Path
if __name__ == '__main__':
    name, tree, got, _ = read(F); print(name, tree); G = json.load(open('../view/geo.json')); bad = []
    I = dict(re.findall(r"^(\w+):\{n:'([^']*)'", open('../view/page/content.js').read(), re.M)); I.update({f'led{i}': f'灯带 {i}' for i in range(1, 5)})
    Path('step_mesh').mkdir(exist_ok=True); K = list({**M.FIXED, **M.ROTATE})
    for k in K:
        s = got.get(M.NAMES[k])
        if s is None or not s.isValid(): bad.append(k); print('缺少或无效', k); continue
        s.exportBrep(f'step_mesh/{k}.brep')
    with ProcessPoolExecutor(6) as ex:                                       # 大的先算，几个零件同时比
        for k, va, vb, d in ex.map(mesh_dist, sorted([k for k in K if k not in bad], key=lambda k: -Path(f'step_mesh/{k}.brep').stat().st_size)):
            ok = d < .05 and abs(va-vb)/va < 3e-3; bad += [] if ok else [k]; print(f'{M.NAMES[k]:7s} 打印网格 {va/1000:7.3f}  STEP {vb/1000:7.3f} cm3  最大表面距离 {d:.4f} mm  {"OK" if ok else "不一致"}')
    sys.path.insert(0, '../sim'); os.chdir('../sim'); import layout as L; W = L.place(2); nb = 0; far = 0
    for k, m in G['mods'].items():
        s = got.get(I[k]); n = sum(p[1] not in ('void', 'gold2') for p in L.M[k].p)
        if s is None: bad.append(k); print('缺模块', k); continue
        b = s.BoundingBox(); w = np.array(L.solid(L.M[k], skip=('void', 'gold2')).transform(np.asarray(W[k], float)[:3, :4]).bounding_box()).reshape(2, 3); d = np.abs(np.array([[b.xmin, b.ymin, b.zmin], [b.xmax, b.ymax, b.zmax]])-w).max(); far = max(far, d); q = len(s.Solids()); nb += q
        if q != n or d > .15 or not s.isValid(): bad.append(k); print('模块不一致', k, q, n, round(float(d), 3))
    print(f'{len(G["mods"])} 个模块：实体 {nb} 个，位置和大小最多差 {far:.3f} mm'); wn = 0; wd = 0
    for w in G['wires']:
        if 'p' not in w: continue
        s = got.get(f"{w['cab']} 芯{w['id']:02d} {w['sig']}"); P = np.array(w['p']).reshape(-1, 3)/100
        if s is None: bad.append(w['id']); print('缺电线', w['id']); continue
        b = s.BoundingBox(); r = w['od']/2; d = max(np.abs(np.array([b.xmin, b.ymin, b.zmin])-(P.min(0)-r)).max(), np.abs(np.array([b.xmax, b.ymax, b.zmax])-(P.max(0)+r)).max()); wn += 1; wd = max(wd, d)
        if d > r+.35: bad.append(w['id']); print('电线不一致', w['id'], round(float(d), 2))
    print(f'电线 {wn} 芯，外框最多差 {wd:.2f} mm（两头是平口，正常）'); print('结论:', '有问题 '+str(bad) if bad else '通过'); sys.exit(1 if bad else 0)
