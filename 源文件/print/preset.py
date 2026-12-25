"""把 Bambu Studio 自带的线材预设按继承关系展开，再套到一份已有工程的设置上"""
import json, zipfile, sys
from pathlib import Path
ROOT = Path('/Applications/BambuStudio.app/Contents/Resources/profiles/BBL/filament')
IDX = None

def find(name):
    global IDX
    if IDX is None:
        IDX = {}
        for p in ROOT.rglob('*.json'):
            IDX[p.stem] = p
    return json.loads(IDX[name].read_text())

def flat(name):
    d = find(name)
    base = flat(d['inherits']) if d.get('inherits') else {}
    for inc in d.get('include', []) or []:
        base.update(flat(inc))
    base.update({k: v for k, v in d.items() if k not in ('inherits', 'include')})
    return base

META = {'name', 'type', 'from', 'instantiation', 'setting_id', 'filament_id', 'compatible_printers', 'compatible_prints', 'compatible_printers_condition', 'compatible_prints_condition', 'description', 'version', 'filament_settings_id', 'filament_ids'}

def apply(s, name):
    """返回 (新设置, 改了哪些键)。长度跟着原工程里同一个键走"""
    p = flat(name)
    s = dict(s)
    ch = {}
    for k, v in p.items():
        if k in META or k not in s:
            continue
        old = s[k]
        if isinstance(old, list):
            v = v if isinstance(v, list) else [v]
            n = len(old)
            v = (v + [v[-1]] * n)[:n]
        elif isinstance(v, list):
            v = v[0]
        if v != old:
            ch[k] = (old, v)
        s[k] = v
    return s, ch, p

if __name__ == '__main__':
    import os; B = os.environ['BASE3MF']
    s = json.loads(zipfile.ZipFile(B).read('Metadata/project_settings.config'))
    t, ch, p = apply(s, 'Generic PLA @BBL P2S')
    print('还原通用 PLA：预设键', len(p), '和原工程不同的键', len(ch))
    for k, v in ch.items():
        print('   ', k, v)
    t, ch, p = apply(s, 'Generic PETG @BBL P2S')
    print('换成通用 PETG：改动', len(ch))
    for k, v in ch.items():
        print('   ', k, v[0], '→', v[1])
    print('预设里有、工程里没有的键:', [k for k in p if k not in s and k not in META])
