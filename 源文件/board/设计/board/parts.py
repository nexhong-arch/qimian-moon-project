"""主板 + 三块小板用到的所有元件：键 → (立创编号, 搜索词)。只取编号完全对上的那一个。"""
import json,subprocess,os
S=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/'
P=dict(
 # 沿用分电板的
 U_BUCK=('C33894461','TPS56836RPAR'),U_EF=('C2864845','TPS259474LRPWR'),U_SW=('C55136','SY6280AAC'),U_INA=('C181255','INA3221AIRGVR'),
 L_33=('C17700166','MWSA0804S-3R3MT'),D_TVS=('C19077538','SMAJ18A_C19077538'),D_SK=('C8598','B5819W SL'),F_4A=('C99551','0452004.MRL'),F_PTC=('C438898','SMD1206P035TF/30'),
 R_050=('C7467249','FRM121WFR050TM'),Q_N=('C20917','AO3400A_C20917'),J_FFC=('C49166879','HC-FPC-1.0-6P-FHH20'),
 C_100U=('C5138965','RVT100UF35V167RV0082'),C_220U=('C2833309','RVT220UF10V67RV0037'),RT_10K=('C525660','SDNT1608X103F3435FTF'),
 C_10U50=('C13585','C13585'),C_22U25=('C12891','C12891'),C_22U0805=('C45783','C45783'),C_1U50=('C15849','C15849'),C_10U10=('C19702','C19702'),
 C_100N=('C307331','CL05B104KB54PNC'),C_10N=('C15195','CL05B103KB5NNNC'),C_100P=('C1546','0402CG101J500NT'),C_2N2=('C1531','0402B222K500NT'),
 R_75K=('C25798','0402WGF7502TCE'),R_10K=('C25744','0402WGF1002TCE'),R_100K=('C25741','0402WGF1003TCE'),R_1K5=('C25867','0402WGF1501TCE'),
 R_3K3=('C25890','0402WGF3301TCE'),R_100=('C25076','0402WGF1000TCE'),R_4K7=('C25900','0402WGF4701TCE'),R_330=('C25104','0402WGF3300TCE'),R_5K1=('C25905','0402WGF5101TCE'),
 # 新增：芯片
 U_ESP=('C2913204','ESP32-S3-WROOM-1-N8R2'),U_AMP=('C910544','MAX98357AETE+T'),U_DRV=('C231942','MS8313'),U_PD=('C7471904','HUSB238_002DD'),U_LDO=('C435835','LDL1117S33R'),U_ESD=('C7519','C7519'),
 # 插座
 J_USBC=('C165948','TYPE-C-31-M-12'),J_XH2=('C7429680','ZX-XH2.54-2PLT'),J_XH4=('C7429682','ZX-XH2.54-4PLT'),
 J_MX2=('C7430473','ZX-MX1.25-2PLT'),J_MX4=('C7430475','ZX-MX1.25-4PLT'),J_MX5=('C7430476','ZX-MX1.25-5PLT'),
 J_PH2=('C7429698','ZX-PH2.0-LT2P'),J_PH3=('C7429699','ZX-PH2.0-LT3P'),J_PH4=('C7429700','ZX-PH2.0-LT4P'),J_PH5=('C7429701','ZX-PH2.0-LT5P'),J_PH8=('C2845457','HC-PH-8ALT'),
 # 小件
 SW_K=('C720477','TS-1088-AR02016'),D_LED=('C965804','XL-1608UGC-04'),FB=('C14709','BLM18PG121SN1D'),
 C_1U=('C52923','CL05A105KA5NQNC'),C_470N=('C92361','CL05A474KA5NNNC'),C_220P=('C1530','0402B221K500NT'),
 R_39K=('C23153','0603WAF3902T5E'),R_14K=('C54831','0402WGF1402TCE'),R_22K=('C25768','0402WGF2202TCE'),R_1K=('C11702','0402WGF1001TCE'),R_22=('C25092','0402WGF220JTCE'),R_10R=('C25077','0402WGF100JTCE'))
def lc(js,args,t=50):
    sid=open(S+'sid').read().strip(); r=subprocess.run([S+'lc',str(t),'invoke','--session',sid,'--timeout',str((t-5)*1000),'--code-file',js,'--args',json.dumps(args)],capture_output=True,text=True)
    try: d=json.loads(r.stdout)
    except Exception: raise SystemExit('输出不对：'+r.stdout[:500]+r.stderr[:500])
    if not d.get('ok'): raise SystemExit('失败：'+json.dumps(d,ensure_ascii=False)[:800])
    return d['value']
if __name__=='__main__':
    ks=list(P); out={}
    for i in range(0,len(ks),15):
        q=[P[k][1] for k in ks[i:i+15]]; g=lc(S+'q2.js',dict(q=q,n=10))
        for k,x in zip(ks[i:i+15],g):
            c=P[k][0]; hit=[d for d in x['devices'] if d['attributes'].get('Supplier Part')==c]
            if not hit: print('没有对上',k,c,[(d['displayTitle'],d['attributes'].get('Supplier Part')) for d in x['devices']]); continue
            d=hit[0]; a=d['attributes']; out[k]=dict(c=c,name=d['displayTitle'],title=d.get('title'),dev=d['uuid'],sym=d['symbol']['uuid'],symn=d['symbol']['displayTitle'],fp=d['footprint']['uuid'],fpn=d['footprint']['displayTitle'],des=a.get('Designator'),val=a.get('Value') or a.get('Name'),m3=a.get('3D Model Title'),pkg=a.get('Supplier Footprint'))
    fs=sorted({v['fp'] for v in out.values()}); ss=sorted({v['sym'] for v in out.values()})
    G=dict(f={},s={})
    for i in range(0,max(len(fs),len(ss)),20): g=lc(S+'geo.js',dict(f=fs[i:i+20],s=ss[i:i+20])); G['f'].update(g['f']); G['s'].update(g['s'])
    json.dump(dict(parts=out,geo=G),open(S+'board/parts.json','w'),ensure_ascii=False,indent=1)
    print(len(out),'/',len(P)); 
    for k,v in out.items():
        f=G['f'][v['fp']]; s=G['s'][v['sym']]; print(f"{k:10s} {v['c']:10s} {v['name'][:28]:28s} {v['fpn'][:44]:44s} 焊盘 {len(f.get('pads',[])) if 'pads' in f else f} 脚 {len(s.get('pins',[])) if 'pins' in s else s}")
