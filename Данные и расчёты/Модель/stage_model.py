"""Run from the source directory. Use the same networks and access weights as model.py."""
from model import *
import math,re,sys
from pyproj import Transformer
def matrix(net):
 u,ids=mapped(net)
 origins=[ids[root(p,net)] for p in pts]
 dest=[ids[root(p,net)] for p in targets]
 arr=idu.od_matrix(u,origins_nodes=list(dict.fromkeys(origins)),destination_nodes=list(dict.fromkeys(dest)),weight='length_meter').loc[origins,dest].to_numpy(dtype=float)
 offset=lambda a:np.array([Point(p).distance(Point(root(p,net))) for p in a])
 arr+=offset(pts)[:,None]+offset(targets)
 arr[arr>1e6]=np.inf
 return arr
def reach(m,group,max_m):
 d=m[:-2,group].min(axis=1)
 mask=d<=max_m
 return [int(mask.sum()),int(h.population[mask].sum())]
def record(net,m,garden):
 targets_by_type={'school':([0],500),'garden':([1,9] if garden else [1],500),'shops':([3,4],500),'stop':([2],500),'library':([5],500),'scene15':([8],1125),'scene20':([8],1500),'fort15':([11],1125),'fort20':([11],1500)}
 out={k:reach(m,*v) for k,v in targets_by_type.items()}
 for i,q,k in [(10,11,'hotelFort'),(2,11,'busFort'),(7,11,'cafeFort'),(2,8,'busScene'),(10,8,'hotelScene')]:
  out[k]=route(net,targets[i],targets[q])[0]
 out['schoolAB']=m[-2:,0].round().astype(int).tolist()
 out['gardenAB']=m[-2:,[1,9] if garden else [1]].min(axis=1).round().astype(int).tolist()
 return out
# First stage: residential pedestrian connections only.
H=streets.copy()
for i in [0,1,2,5,6]:insert(H,links[i])
waterfront(H,prom0,[640,720,765])
mh=matrix(H);mu=matrix(U)
cases=[record(G,M[0],False),record(H,mh,False),record(H,mh,True),record(U,mu,True),record(F,M[1],True)]
print('isolation')
for d in cases:print(d)
pd.DataFrame([{k:str(v) for k,v in d.items()} for d in cases],index=['base','housing_links','branch','stage_links','promenade']).to_csv('isolation.csv',sep=';',encoding='utf-8-sig')
# Floor area from momepy. 80:20 staffing split follows the relative 224:56 shares.
rows=[]
for i,(growth,jobs) in enumerate(zip([0,80,230,300],[0,100,300,398])):
 pop=1122+growth
 rows.append(dict(year=2025+i*5,growth=growth,pop=pop,area=round(growth*sqm),jobs=jobs,school=math.ceil(pop*.091),garden=math.ceil(pop*.061),seats=87 if i else 60))
print(rows)
pd.DataFrame(rows).to_csv('construction.csv',sep=';',index=False,encoding='utf-8-sig')
items=json.loads(Path('inputs/glamp.geojson').read_text(encoding='utf8'))['features']
x,y=sh.union_all([sh.geometry.shape(q['geometry']) for q in items]).centroid.coords[0]
glamp=xy(Transformer.from_crs(4326,32635,always_xy=True).transform(x,y))
print('glamp',glamp)
# Split A perpendicular to the local northing. Boundaries are illustrative.
lot=sh.Polygon(out['core'][0])
lo,hi=-139,97
for _ in range(40):
 mid=(lo+hi)/2
 north=lot.intersection(sh.box(-500,mid,500,500))
 if north.area/lot.area>80/230:lo=mid
 else:hi=mid
homes=[list(g.exterior.coords) for g in [north,lot.difference(north),sh.Polygon(out['core'][1])]]
S={'lots':homes,'rows':rows,'cases':cases,'glamp':glamp,'first':{int(i):[round(v,4) if np.isfinite(v) else -1 for v in mh[idx]] for idx,i in enumerate(h.index)}}
# Use a single point on the proposed school footpath inside the first delivered lot.
# Splitting the existing edge preserves all service catchments.
def split_entry(net,location):
 p,q=min(net.edges,key=lambda e:LineString(e).distance(location))
 line=LineString([p,q])
 x=tuple(line.interpolate(line.project(location)).coords[0])
 if x not in (p,q):
  net.remove_edge(p,q)
  add(net,[p,x,q])
 return x
early=H.copy()
entry=split_entry(early,Point(pt(165,40)))
assert sh.Polygon(homes[0]).contains(Point(xy(entry)))
def walk(net,start,destination):
 meters,coords=route(net,start,destination)
 coords=[q for i,q in enumerate(coords) if not i or q!=coords[i-1]]
 assert abs(LineString(coords).length-meters)<1
 return [meters,coords]
def stage_walks(n,net):
 origins=[entry] if n==1 else pts[-2:] if n==3 else [pts[-2]]
 sides=[]
 for future,g in [(False,G),(True,net)]:
  sides.append({k:[walk(g,o,targets[i]) for o in origins] for k,i in [('school',0),('garden',9 if future else 1)]})
  sides[-1]['scene15']=[walk(g,targets[2],targets[8])]
  sides[-1]['fort20']=[walk(g,targets[7],targets[11])]
 for key in ['school','garden']:
  for j,origin in enumerate(origins):
   assert sides[0][key][j][1][0]==sides[1][key][j][1][0]==xy(origin)
   assert sh.Polygon(homes[n-1 if n<3 else j+1]).contains(Point(xy(origin)))
   assert sides[1][key][j][0]<500
 return sides
S['paths']=[None,stage_walks(1,early),stage_walks(2,F),stage_walks(3,F)]
for n in (1,2,3):
 print('paths',n, [{k:[r[0] for r in rows] for k,rows in t.items()} for t in S['paths'][n]])
print('first point',xy(entry))
Path('stages.json').write_text(json.dumps(S,separators=(',',':'),allow_nan=False),encoding='utf8')
