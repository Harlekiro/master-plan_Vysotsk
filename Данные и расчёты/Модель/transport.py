from pathlib import Path
import math,sys,re,json,networkx as nx,shapely as sh,csv
from pyproj import Transformer
def read(n):return Path(n).read_text(encoding="utf-8-sig")
def dump(n,o):Path(n).write_text(json.dumps(o,ensure_ascii=False,separators=(',',':'),allow_nan=False),encoding='utf8')
U=json.loads(read('inputs/network.json'))
from geo import D
project=Transformer.from_crs(4326,32635,always_xy=True).transform
def local(pair):
 x,y=project(*pair)
 return [round(x-586000,1),round(y-6722000,1)]
def route(item):
 return [[local(p) for p in item[0]],item[1]]
R,G=json.loads(read('inputs/external.json'))
residents=D['building'].query("population>0")
ids=list(residents.index)+[1007,1008]
assert len(ids)==len(U['homes'])==252
homes={str(k):[local(h[0]),h[2],h[3],h[4]] for k,h in zip(ids,U['homes'])}
assert [h[1] for h in homes.values()]==[*residents.population,230,70]
T=dict(points=[local(v) for v in U['p']],homes=homes,trees={},roots=U['gate'],
       cities=[route(r) for r in R],gates={k:route(r) for k,r in G.items()})
P=T['points']
a,b=155,348
gap=math.dist(P[a],P[b])
assert 73<gap<74
roads=json.loads(read('inputs/central_osm.json'))
assert roads[0]['nodes'][-1]==roads[1]['nodes'][0] and all(w['tags']['highway']=='tertiary' and not w['tags'].get('oneway') for w in roads)
pr=Transformer.from_crs(4326,32635,always_xy=True).transform
for node,q in zip([b,a],roads[0]['geometry'][-2:]):
 x,y=pr(q['lon'],q['lat']);assert math.dist(P[node],[x-586000,y-6722000])<0.25
def areas(H,d,limit,mode):
 # Interpolate time at the boundary, buffer road segments and walk-up links.
 pieces=[]
 def part(x,y,dt,t):
  if t>0 and dt>0 and x!=y:pieces.append(sh.LineString([x,[i+(j-i)*min(1,t/dt) for i,j in zip(x,y)]]))
 for u,v,e in H.edges(data=True):part(P[v],P[u],e['time'],limit-d.get(v,1e6))
 for loc,_,v,off in T['homes'].values():part(P[v],loc,off/80,limit-d.get(v,1e6))
 g=sh.union_all(sh.buffer(pieces,38,quad_segs=3)).simplify(2.5)
 return [[round(v,1) for c in r.coords for v in c] for poly in sh.get_parts(g) if poly.geom_type=='Polygon' for r in [poly.exterior,*poly.interiors]]
C={}
rows=[]
for mode in ['walk','car']:
 H=nx.DiGraph()
 for u,v,w in U['data'][mode]:
  if w<H.get_edge_data(u,v,{}).get('time',1e7):H.add_edge(u,v,time=w)
 assert not H.has_edge(a,b) and not H.has_edge(b,a)
 for u,v in [(a,b),(b,a)]:H.add_edge(u,v,time=gap*.06/(45 if mode=='car' else 4.8))
 for site,root in T['roots'].items():
  key=site+mode
  d,p=nx.single_source_dijkstra(H.reverse(copy=False),root,weight='time')
  times={k:round(d[h[2]]+h[3]/80,5) if h[2] in d else -1 for k,h in T['homes'].items()}
  limits=[10,20,30] if mode=='walk' else [5,10,15]
  reach=[sum(T['homes'][k][1] for k,t in times.items() if 0<=t<=lim) for lim in limits]
  nxt=[p[i][-2] if i in p and i!=root else -1 for i in range(len(P))]
  for k,(loc,pop,v,off) in T['homes'].items():
   if v not in d:continue
   path=list(reversed(p[v]))
   assert len(set(path))==len(path) and abs(nx.path_weight(H,path,weight='time')-nx.shortest_path_length(H,v,root,weight='time'))<1e-6
   if k in ['1007','1008'] and '*' not in site:
    coords=[loc]+[P[i] for i in path]
    C[key+k]=dict(points=coords,min=round(times[k],1))
    rows.append(['А' if k=='1007' else 'Б',387 if k=='1007' else 384,site,mode,str(round(times[k],1)).replace('.',','),len(coords),round(sh.LineString(coords).length)])
  if mode=='car':
   assert abs(T['gates'][site][1]-d[719])<0.001
   T['gates'][site]=[[P[i] for i in reversed(p[719])],d[719]]
  print(key,reach,times['1007'],times['1008'],flush=True)
  T['trees'][key]=dict(nxt=nxt,times=times,reach=reach,iso=[[areas(H,d,t,mode),t] for t in reversed(limits)])
assert len(C)==12
dump('travel.json',T);dump('commute.json',C)
with open('commute.csv','w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f,delimiter=';');w.writerow(['Участок','Квартал','Проходная','Способ','Минуты','Вершины линии','Метры']);w.writerows(rows)
