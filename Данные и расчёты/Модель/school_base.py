from geo import *
import iduedu as i,objectnat as o,numpy as np,pandas as pd,networkx as nx
from scipy.spatial import cKDTree
r=D['roads']
lines=sh.node(r[~r.access.isin(['private','no','customers'])].geometry.union_all())
G=nx.Graph(crs='EPSG:32635')
ids={}
for l in lines.geoms:
 a=None
 for x,y in l.segmentize(10).coords:
  b=ids.setdefault((x,y),len(ids))
  G.add_node(b,x=x,y=y)
  if a is not None and a!=b:
   s=sh.LineString([prev,(x,y)])
   G.add_edge(a,b,length_meter=s.length,time_min=s.length/75,geometry=s)
  a=b;prev=x,y
h=D['building'].query('population>0').copy()
H=list(h.geometry.centroid)+list(D['s_building'].geometry.centroid)
P=np.array(list(h.population)+[230,70])
T=['school','kindergarten']
pts=H+[D[k].geometry[0] for k in T]
offs,nodes=cKDTree(list(ids)).query([(p.x,p.y) for p in pts])
print(len(G),len(H),offs[-4:],nodes[-4:])
u=i.nx_graph2urban_graph(G)
a=i.od_matrix(u,origins_nodes=list(dict.fromkeys(nodes[:-2].tolist())),destination_nodes=nodes[-2:].tolist(),weight='length_meter')
print(a.head())
M=a.loc[nodes[:-2]].values+offs[:-2,None]+offs[-2:]
M[M>1e6]=np.inf
print(M[-2:])
for j,k in enumerate(T):
 t=D[k]
 C=t.buffer(500, quad_segs=128)
 rad=sh.intersects(C.union_all(),H)
 good=M[:,j]<=500
 for take in [slice(None,-2),slice(None)]:
  print(k,[(int(q[take].sum()),int(P[take][q[take]].sum())) for q in [rad,good,np.isinf(M[:,j]),offs[:-2]>100]])
print('ranges',M.min(),M.max())
pd.DataFrame(dict(id=list(h.index)+['A','B'],weight=P,offset=offs[:-2],school=M[:,0],kindergarten=M[:,1])).round(4).to_csv('access.csv',index=False)


for dest in [-2,-1]:
 alt=i.od_matrix(u,origins_nodes=list(dict.fromkeys(nodes[:-2].tolist())),destination_nodes=[int(nodes[dest-2])],weight='length_meter').loc[nodes[:-2]].values[:,0]+offs[:-2]+offs[dest-2]
 alt[dest]=0
 print(dest,alt[-2:],P[(alt<=500)&(M[:,1]>500)].sum(),P[(alt<=500)|(M[:,1]<=500)].sum())
for k in ['landuse','s_landuse']:
 t=D[k]
 for ix,row in t.iterrows():
  for jx in t.sindex.query(row.geometry):
   if jx<=ix:continue
   ar=row.geometry.intersection(t.geometry[jx]).area
   if ar>1500:print(k,row.fid,t.fid[jx],row.Тип,t.Тип[jx],ar/1e4)
print('forest',D['landuse'].query("Зона=='Зона лесопользования'").geometry.union_all().area/10000,D['s_landuse'].query("Зона=='Зона лесопользования'").geometry.union_all().area/10000)
print('pop',P.sum())
