from geo import *
from urbanomy.sei_calculate import SEREstimator
import access,momepy as mm,numpy as np,networkx as nx,pandas as pd,iduedu as idu
from scipy.spatial import cKDTree
from shapely.ops import nearest_points
from shapely import Point,LineString
base=np.array([586000,6722000])
def xy(p):return (np.array(p)-base).round(2).tolist()
def pt(x,y):return tuple(base+[x,y])
b=D['building'];h=b[b.population>0]
farea=mm.floor_area(h.footprint_area,h.number_of_floors*3,floor_height=3)
sqm=farea.sum()/h.population.sum()
print('m2',farea.sum(),sqm,sqm*300,h.living_area.sum()/1135)
iz=D['landuse'].query("Тип=='Индивидуальная жилая застройка'")
dens=[]
for g in iz.geometry:
 houses=h[h.centroid.within(g)]
 if len(houses)>=5 and g.area>=5000:dens.append(houses.footprint_area.sum()/g.area*100)
print('ref',len(dens),min(dens),max(dens))
new=D['s_building']
buildable=new.geometry.intersection(iz.geometry.union_all())
print('areas',buildable.area.to_list(),new.population.astype(float)*sqm/2/buildable.area*100)
out={'core':[[xy(a) for a in g.simplify(1).exterior.coords] for g in buildable]}
economy=[]
for size in [30,40,50]:
 obj=SEREstimator(dict(population=1422,employment_base=0))
 t=obj.compute(pd.DataFrame([dict(land_use='BUSINESS',built_area=35*size,investment_need=0)]),pretty=False)
 va=t.delta_ops_year.iloc[1]
 economy.append([size,35*size,round(va,2),round(va*1422)])
print('urbanomy',economy)
pd.DataFrame(economy,columns=['м² на номер','м² всего','Добавленная стоимость на жителя','Добавленная стоимость в год']).to_csv('urbanomy.csv',index=False,encoding='utf-8-sig')
services={'school':'Высоцкая ООШ · 340 мест','kindergarten':'Детский сад «Боровичок» · 60 мест','cafe':'Кафе','supermarket':'Супермаркет','convenience':'Минимаркет','library':'Городская библиотека','mfz':'МФЦ «Мои документы»','fire_station':'Пожарная часть № 110','outpost':'Пункт выдачи','post_office':'Почта России','bank':'Сбербанк','religion':'Свято-Троицкий приход','train_building':'Железнодорожный вокзал','boilerhouse':'Котельная','camp':'База отдыха','substation':'Трансформаторная подстанция','s_camp':'Детский лагерь'}
svc={};pins=[]
for k,n in services.items():
 for j,r in D[k].iterrows():
  title=n
  if k in ['cafe','supermarket','outpost','camp']: title+=' «'+str(r.get('name',r.get('NAME')))+'»'
  u=b[b.geometry.covers(r.geometry)]
  if len(u):
   ix=int(u.area.idxmin())
   svc.setdefault(ix,[]).append([title,k])
   if k in ['school','kindergarten','library','cafe','supermarket','camp','post_office','bank','fire_station','train_building']:pins.append([*xy(r.geometry.coords[0]),title.split(' ·')[0],ix])
out['svc']=svc;out['pins']=pins
out['props']={i:[round(b.area[i]),str(r.address).split('г. Высоцк, ')[-1] if pd.notna(r.address) else ''] for i,r in b.iterrows()}
r=D['roads'];r=r[~r.access.isin(['private','customers','no'])]
def graph(lines):
 G=nx.Graph(crs='EPSG:32635')
 for l in sh.node(lines.geometry.union_all()).geoms:
  p=None
  for a in l.segmentize(10).coords:
   if p is not None and p!=a:G.add_edge(p,a,w=float(np.linalg.norm(np.subtract(a,p))))
   p=a
 return G
def tree(G):
 coords=list(G)
 kd=cKDTree(coords)
 return lambda a:coords[kd.query(a)[1]]
G=graph(r);snap=tree(G)
def add(graph,coords):
 for a,z in zip(coords,coords[1:]):
  if a!=z:graph.add_edge(a,z,w=Point(a).distance(Point(z)))
def at(k,j=0):return D[k].geometry[j].centroid.coords[0]
stage=pt(100,1000);gate=pt(120,166)
pts=[g.centroid.coords[0] for g in h.geometry]+[at('s_building',i) for i in [0,1]]
targets=[at(k) for k in ['school','kindergarten','bus_stop','supermarket','convenience','library','cafe']]+[at('cafe',1),stage,gate,at('s_hotel'),r.geometry[141].coords[0]]

def promenade(k):
 g=D[k].geometry[0];a=[]
 for y in range(493,int(g.bounds[3]-base[1])-6,4):
  s=g.intersection(LineString([pt(-500,y),pt(100,y)]))
  if s.is_empty:continue
  if hasattr(s,'geoms'):s=max(s.geoms,key=lambda v:v.length)
  a.append(s.centroid.coords[0])
 return a
prom0=promenade('embankment');prom1=[p for p in promenade('s_embankment') if p[1]<6723250]+[pt(-51,1266),pt(-50,1282),pt(-36,1299),pt(-13,1308),pt(4,1314)]
for a in [prom0,prom1]:
 g=LineString(a);print('boardwalk',g.length,xy(a[0]),xy(a[-1]),b[b.intersects(g)].index.to_list(),g.intersection(D['water'].geometry[0]).length)
school=snap(pt(8,375))
links=[[snap(pt(136,290)),pt(95,303),school],[pts[-2],pt(91,151),snap(at('school'))],[pts[-2],pts[-1],gate,snap(pt(90,205))],[stage,snap(pt(119,834))],[stage,snap(stage)]]
# Add entry to the internal street from both sites
for p in pts[-2:]:links.append([p,snap(p)])
for a in links:print('link',xy(a[0]),xy(a[-1]),round(LineString(a).length),b[b.intersects(LineString(a))].index.to_list())
out['links']=[[xy(p) for p in a] for a in links]
streets=G.copy()
F=G.copy()
def insert(N,L):
 for a,z in zip(L,L[1:]):
  chord=LineString([a,z]);cuts={a,z}
  for p,q in list(N.edges()):
   if max(a[0],z[0])<min(p[0],q[0]) or min(a[0],z[0])>max(p[0],q[0]) or max(a[1],z[1])<min(p[1],q[1]) or min(a[1],z[1])>max(p[1],q[1]):continue
   hit=chord.intersection(LineString([p,q]))
   if hit.is_empty or hit.geom_type!='Point': continue
   x=hit.coords[0];cuts.add(x)
   if x not in [p,q]:N.remove_edge(p,q);add(N,[p,x,q])
  add(N,sorted(cuts,key=lambda x:chord.project(Point(x))))
for a in links:insert(F,a)
# tie each promenade to existing public roads at fixed entrances
def waterfront(net,prom,ys):
 add(net,prom)
 for y in ys:
  p=min(prom,key=lambda x:abs(x[1]-base[1]-y));a=snap(p)
  print('entrance',xy(p),xy(a),b[b.intersects(LineString([p,a]))].index.to_list())
  add(net,[p,a])
U=F.copy()
waterfront(U,prom0,[640,720,765])
waterfront(G,prom0,[640,720,765]);waterfront(F,prom1,[640,720,765,1025,1120,1300])
out['prom']=[[xy(x) for x in p] for p in [prom0,prom1]]
def mapped(net):
 K=nx.Graph(crs='EPSG:32635')
 ids={p:j for j,p in enumerate(net)}
 for p,n in ids.items():K.add_node(n,x=p[0],y=p[1])
 for a,z,d in net.edges(data=True):
  K.add_edge(ids[a],ids[z],length_meter=d['w'],time_min=d['w']/75,geometry=LineString([a,z]))
 return idu.nx_graph2urban_graph(K),ids
def root(p,net):return p if p in net else snap(p)
def route(net,p,q):
 v=[p]+nx.shortest_path(net,root(p,net),root(q,net),weight='w')+[q]
 return [round(LineString(v).length),[xy(t) for t in v]]
for j,net in enumerate([G,U,F]):
 print("boardwalk impact",j,route(net,targets[7],targets[11])[0],route(net,targets[2],targets[11])[0],route(net,targets[10],targets[11])[0])
 lengths=nx.single_source_dijkstra_path_length(net,targets[11],weight='w')
 ht=np.array([lengths.get(snap(p),np.inf)+Point(p).distance(Point(snap(p))) for p in pts[:-2]])
 print('fortress catchment 15,20',sum(ht<=1125),sum(ht<=1500))
print('garden inside',buildable.iloc[1].contains(Point(gate)))
print('access to pier for hotel',Point(targets[10]).distance(D['embankment'].geometry[0]),Point(targets[10]).distance(D['s_embankment'].geometry[0]))
M=[];out['routes']=[]
for j,net in enumerate([G,F]):
 u,ids=mapped(net)
 origins=[ids[root(p,net)] for p in pts]
 dest=[ids[root(p,net)] for p in targets]
 mat=idu.od_matrix(u,origins_nodes=list(dict.fromkeys(origins)),destination_nodes=list(dict.fromkeys(dest)),weight='length_meter').loc[origins,dest].to_numpy(dtype=float)
 offset=lambda pts:np.array([Point(p).distance(Point(root(p,net))) for p in pts])
 mat+=offset(pts)[:,None]+offset(targets)
 mat[mat>1e6]=np.inf
 M.append(mat)
 print('AB',mat[-2:].round())
 print('festival',[(n,int(sum(mat[:-2,8]<=n*75)),int(h.population[mat[:-2,8]<=n*75].sum())) for n in [10,12,15,20]])
 # PySAL accessibility for open facilities by type
 for key,idx in [('school',[0]),('garden',[1]),('north',[1,9]),('south',[1,9]),('shops',[3,4])]:
  costs=mat[:,idx].copy()
  if key=='south':costs[:,1]=[route(net,p,pts[-2])[0] if nx.has_path(net,root(p,net),root(pts[-2],net)) else np.inf for p in pts]
  dem=pd.DataFrame({'people':list(h.population)+[230,70]});sup=pd.DataFrame({'units':[1]*len(idx)})
  od=pd.DataFrame([(a,z,d) for a,row in enumerate(costs) for z,d in enumerate(row)],columns=['origin','destination','m'])
  A=access.Access(demand_df=dem,demand_value='people',supply_df=sup,supply_value='units',cost_df=od,cost_origin='origin',cost_dest='destination',cost_name='m')
  good=A.weighted_catchment(max_cost=500).fillna(0).iloc[:,0]>0
  assert np.array_equal(good.values,costs.min(axis=1)<=500)
  print(key,good[:-2].sum(),dem.people[:-2][good[:-2]].sum(),dem.people[good].sum(),costs[-2:].min(axis=1))
 rr=[route(net,p,targets[k]) for k in [0,1 if not j else 9] for p in pts[-2:]]
 rr.extend([route(net,targets[i],targets[k]) for i,k in [(2,8),(10,8),(2,10),(10,11),(2,11),(7,11),(5,11)]])
 print('routes',[a[0] for a in rr])
 out['routes'].append(rr)
out['dist']={int(i):[[round(v,4) if np.isfinite(v) else -1 for v in m[idx]] for m in M] for idx,i in enumerate(h.index)}
# Travel by road from the port stop to the city stop, then on foot
veh=r[r.highway.isin(['tertiary','unclassified','residential','living_street','service'])]
# Untagged connector on the supplied road layer, part of OSM way 34866646.
assert 73<r.geometry[315].length<74
veh=r.loc[veh.index.union([315])]
V=graph(veh).to_directed();v=tree(V)
for g in veh[veh.oneway=='yes'].geometry:
 for a,z in list(V.edges()):
  if g.distance(Point(a))<.01 and g.distance(Point(z))<.01 and g.project(Point(a))>g.project(Point(z)):V.remove_edge(a,z)
stops=[v(at('bus_stop',j)) for j in [5,6,0]]
print('vehicle stops',[(xy(p),len(nx.node_connected_component(V.to_undirected(),p)),nx.has_path(V,p,stops[2])) for p in stops])
vehicle=nx.shortest_path(V,stops[0],stops[2],weight='w')
print('car',LineString(vehicle).length,[xy(p) for p in stops])
out['vehicle']=[xy(x) for x in vehicle]
for n,mat in enumerate(M):
 print('weighted school',np.minimum(mat[-2:,0],9999)@np.array([230,70])/300)
 print('counts 20',sum(mat[:-2,-1]<=1500))
 print('road classes',set(veh[veh.intersection(LineString(vehicle)).length>1].highway))
print('link overlap with water',sum(LineString(z).intersection(D['water'].geometry[0]).length for z in links))
for j,m in enumerate(M):
 pd.DataFrame(m,index=list(h.index)+['A','B'],columns='school kindergarten bus supermarket minimarket library cafe1 cafe2 scene garden_site hotel_site fortress'.split()).round(2).to_csv(['before.csv','after.csv'][j])
Path('model.json').write_text(json.dumps(out,ensure_ascii=False,separators=(',',':'),allow_nan=False),encoding='utf8')
