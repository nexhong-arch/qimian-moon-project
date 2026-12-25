"""打印姿态 + 悬空面检查。角度 = 面与竖直方向的夹角；>58 度且离床的朝下面计入"""
import numpy as np, trimesh, sys, json
Rx=lambda d: trimesh.transformations.rotation_matrix(np.radians(d),[1,0,0])
def oriented(n):
    m=trimesh.load_mesh(f'parts/{n}.ply')
    if n in('hub','retainer','bush_in'): m.apply_transform(Rx(180))
    if n=='partition': m.apply_transform(Rx(-8)); m.apply_transform(Rx(90) if True else np.eye(4))      # 正面(灯面)贴床
    # insert_front / insert_rear 按装好时的朝向竖着打：定插头深度的面是竖直墙，不用搭桥
    if n=='clamp_ring': m.apply_transform(Rx(180))
    if n in('charger_tray','inlet_tray'): m.apply_transform(Rx(180))              # 顶板朝下贴床
    m.apply_translation([-m.bounds[:,0].mean(),-m.bounds[:,1].mean(),-m.bounds[0,2]]); return m
if __name__=='__main__':
    for n in sys.argv[1:]:
        m=oriented(n); nz=m.face_normals[:,2]; z=m.triangles[:,:,2]; A=m.area_faces; bed=(z.max(1)<0.05)
        r=[]
        for lim in (50,58,70,89): k=(nz<-np.sin(np.radians(lim)))&~bed; r.append(round(float(A[k].sum()),1))
        k=(nz<-np.sin(np.radians(58)))&~bed; c=m.triangles_center[k]; info=''
        if k.any(): info=f'z {c[:,2].min():.1f}~{c[:,2].max():.1f}'
        print(f'{n:13s} 贴床面积 {A[bed].sum():7.0f} mm2  高 {m.bounds[1,2]:6.1f}  悬空 >50/58/70/89 度: {r} {info}')
