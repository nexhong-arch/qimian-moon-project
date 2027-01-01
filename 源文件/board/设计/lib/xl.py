"""不靠别的库，直接读 xlsx（zip+xml），只读数据"""
import zipfile,re,sys
from xml.etree import ElementTree as E
NS={'a':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
def read(p):
    z=zipfile.ZipFile(p); ss=[]
    if 'xl/sharedStrings.xml' in z.namelist():
        for si in E.fromstring(z.read('xl/sharedStrings.xml')).findall('a:si',NS): ss.append(''.join(t.text or '' for t in si.iter('{%s}t'%NS['a'])))
    out={}
    for n in sorted(k for k in z.namelist() if k.startswith('xl/worksheets/sheet')):
        R=[]
        for r in E.fromstring(z.read(n)).iter('{%s}row'%NS['a']):
            row={}
            for c in r.findall('a:c',NS):
                col=re.match(r'[A-Z]+',c.get('r')).group(); v=c.find('a:v',NS); t=c.get('t'); i=c.find('a:is',NS)
                row[col]=(ss[int(v.text)] if t=='s' else v.text) if v is not None else (''.join(x.text or '' for x in i.iter('{%s}t'%NS['a'])) if i is not None else '')
            R.append(row)
        out[n]=R
    return out
if __name__=='__main__':
    for p in sys.argv[1:]:
        for k,R in read(p).items():
            print('==',p,k,len(R),'行')
            for r in R[:int(1e9)]: print(' | '.join(str(r[c]) for c in sorted(r,key=lambda c:(len(c),c))))
