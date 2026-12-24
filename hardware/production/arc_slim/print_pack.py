"""Turn every printed piece the way it should lie on the bed and write the print pack. Run from the build folder: print_pack.py OUT"""
import sys,numpy as np,trimesh
from pathlib import Path
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
FLIP=trimesh.transformations.rotation_matrix(np.pi,(1,0,0))
# file, piece, colour, how it lies. 'flip' = top face down; 'flat' = its flat front face down.
JOBS=[('1_test_shell','FitTest_Shell','white','as is'),('1_test_front','FitTest_Front','any','as is'),('1_test_thread','FitTest_Thread','white','as is'),
 ('2_body','Tub','white','as is'),('2_lid','Lid','white','flip'),('2_inner_bracket','Bracket','white','as is'),('2_port_block','PortBlock','white','side'),
 ('3_front','Visor','paint black','as is'),('3_ring_left','RingL','paint orange','flat'),('3_ring_right','RingR','paint orange','flat'),
 ('3_window_frame_left','FrameL','paint black','flat'),('3_window_frame_right','FrameR','paint black','flat'),
 ('3_stripe','BaseStripe','paint orange','as is'),('3_logo','Brand','paint black','as is'),('3_fan_grille','FanGuard','paint black','as is'),
 ('3_lens_ring_left','ShadeL','paint black','flat'),('3_lens_ring_right','ShadeR','paint black','flat')]
for name,part,colour,how in JOBS:
    t=trimesh.load(f'stl/{part}.stl')
    if how=='flip':t.apply_transform(FLIP)
    if how=='side':t.apply_transform(trimesh.transformations.rotation_matrix(np.pi/2,(0,1,0)))
    if how=='flat':
        n,a=t.face_normals,t.area_faces;k=np.round(n,2);u,i=np.unique(k,axis=0,return_inverse=True);q=n[i.ravel()==np.argmax(np.bincount(i.ravel(),a))].mean(0)
        t.apply_transform(trimesh.geometry.align_vectors(q,(0,0,-1)))
    lo,hi=t.bounds;t.apply_translation((-(lo[0]+hi[0])/2,-(lo[1]+hi[1])/2,-lo[2]));assert t.is_watertight,part
    foot=t.area_faces[(t.face_normals[:,2]<-.99)&(t.triangles_center[:,2]<.05)].sum();t.export(out/(name+'.stl'))
    print(f"{name:24s} {colour:13s}",(t.bounds[1]-t.bounds[0]).round(1),f'{abs(t.volume)/1000:.1f} cm3, on the bed {foot/100:.1f} cm2')
