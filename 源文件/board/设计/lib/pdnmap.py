"""pdnmap.py 网络 层 → 电流密度图 pd_层.png，并列出最挤的几处"""
import sys,os,pickle,numpy as np
from chk import *
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from view import geom_patch
from scipy.ndimage import uniform_filter,maximum_filter
net=sys.argv[1]; r,(J_,x0,y0,g,L_)=pickle.load(open(BD+'/pdn.pkl','rb'))[net]
print({k:float(v) for k,v in r['drop'].items()},'发热',r['heat'])
Ls=[int(x) for x in sys.argv[2:]] or L_
f,axs=plt.subplots(1,len(Ls),figsize=(7*len(Ls),8.6)); axs=np.atleast_1d(axs)
for ax,L in zip(axs,Ls):
    a=J_[L_.index(L)]; q=uniform_filter(a,max(1,int(round(.3/g)))); ny,nx=q.shape; pk=(q==maximum_filter(q,int(2/g)))&(q>.5); o=sorted(((float(q[i,j]),x0+j*g,y0+i*g) for i,j in zip(*np.nonzero(pk))),reverse=True)[:8]; print('L',L,[tuple(round(float(v),2) for v in t) for t in o])
    for p in geom_patch(BOARD,fc='none',ec='#888',lw=.8): ax.add_patch(p)
    im=ax.imshow(np.where(q>0.01,q,np.nan),origin='lower',extent=[x0,x0+nx*g,y0,y0+ny*g],cmap='inferno_r',vmin=0,vmax=2.4); ax.set_title(f'L{L} {net} A/mm'); ax.set_aspect('equal'); plt.colorbar(im,ax=ax,shrink=.6)
    b=BOARD.bounds; ax.set_xlim(b[0]-1,b[2]+1); ax.set_ylim(b[1]-1,b[3]+1)
f.savefig(BD+'/pd.png',dpi=70,bbox_inches='tight')
