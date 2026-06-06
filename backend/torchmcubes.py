import torch
import numpy as np
from skimage import measure

def marching_cubes(volume, threshold):
    """
    纯净版拦截器：只负责阻挡 C++ 编译报错，不做任何轴向修改！
    """
    vol_np = volume.detach().cpu().float().numpy()
    verts, faces, normals, values = measure.marching_cubes(vol_np, level=float(threshold))
    
    verts_clean = verts.copy()
    faces_clean = faces.copy()
    
    vertices = torch.tensor(verts_clean, dtype=torch.float32, device=volume.device)
    triangles = torch.tensor(faces_clean.astype(np.int64), dtype=torch.int64, device=volume.device)
    
    return vertices, triangles