"""列出图页文件里的图元：元件/网络符号/导线/文字/方框 的 id"""
import json,glob,os,sys
Q=os.path.expanduser('~/Documents/LCEDA-Pro/projects/栖眠掬月-主板')
def page(name):
    f=f'{Q}/sch/主板原理图/{name}.esch2'; doc=None; o={'file':f,'comp':[],'flag':[],'wire':[],'text':[],'rect':[],'frame':[],'other':{}}
    for ln in open(f,encoding='utf8'):
        ln=ln.rstrip('\n')
        if '||' not in ln: continue
        h,b=ln.split('||',1); h=json.loads(h); b=b[:-1] if b.endswith('|') else b; b=json.loads(b) if b.strip() else None
        if h['type']=='DOCHEAD': doc=b['docType']; continue
        if doc!='SCH_PAGE' or b is None: continue
        t=h['type']
        if t=='COMPONENT':
            if b['x']==0 and b['y']==0 and not str(b['partId']).startswith('pid') and 'heet' in str(b['partId']): o['frame'].append((h['id'],b['partId'])); continue
            if str(b['partId']).startswith('pid'): o['flag'].append((h['id'],b['x'],b['y'],b['rotation'])); continue
            o['comp'].append((h['id'],b['partId'],b['x'],b['y'],b['rotation'],b['isMirror']))
        elif t=='WIRE': o['wire'].append(h['id'])
        elif t=='TEXT': o['text'].append(h['id'])
        elif t=='RECT': o['rect'].append(h['id'])
        else: o['other'][t]=o['other'].get(t,0)+1
    return o
if __name__=='__main__':
    for n in('1 供电','2 主控和外设','3 三块小板'):
        o=page(n); print(n,'元件',len(o['comp']),o['comp'][:2],'框',o['frame'],'网络符号',len(o['flag']),'线',len(o['wire']),'字',len(o['text']),'方框',len(o['rect']),o['other'])
