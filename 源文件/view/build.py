"""把三维库、数据、引擎、页面代码拼成一个离线网页。用法 build.py <模板> <输出>"""
import sys; from pathlib import Path
V=Path(__file__).parent; r=lambda p:(V/p).read_text(); t=r('page/'+sys.argv[1])
esc=lambda s:s.replace('</script','<\\/script')
for k,f in dict(THREE='three.min.js',ENGINE='engine.js',GEO='geo.json',GEOP='geo_p.json',ED='engine_data.json',GEOM='page/geom.js',SCENE='page/scene.js',CONTENT='page/content.js',UI='page/ui.js',UIP='page/proto3d.js',R5='r5.json').items():
    if f'/*__{k}__*/' in t: t=t.replace(f'/*__{k}__*/',esc(r(f)))
Path(sys.argv[2]).write_text(t); print(sys.argv[2],round(len(t.encode())/1e6,2),'MB')
