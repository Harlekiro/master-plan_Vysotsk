from hotel import *
import csv
dest={'museum':at('s_historic',0),'camp':at('s_camp'),'scene':stage,'hotel':hotel,'beach':at('beach'),'bus':at('bus_stop'),'rail':rail}
pairs=[('bus','museum'),('bus','camp'),('rail','museum'),('rail','camp'),('hotel','museum'),('hotel','camp'),('camp','museum'),('camp','beach'),('museum','scene'),('camp','scene'),('scene','museum'),('museum','camp')]
# Reach the beach boundary at a clear access point, without crossing buildings.
beach=D['beach'].geometry[0]
wall=b.geometry.union_all().buffer(.4)
water=D['water'].geometry[0]
starts=nx.single_source_dijkstra_path_length(G,snap(dest['camp']),weight='w')
choices=[]
for node,w in starts.items():
 if Point(node).distance(beach)>65:continue
 edge=nearest_points(Point(node),beach)[1]
 link=LineString([node,edge.coords[0]])
 if link.intersects(wall) or link.intersection(water).length>.01:continue
 choices.append((w+link.length,node,edge.coords[0]))
_,node,beach_entry=min(choices)
dest['beach']=beach_entry
dct={}
table=[]
for a,z in pairs:
 key=a+'_'+z
 dct[key]=[]
 for j,g in enumerate((G,F)):
  if z=='beach':
   g=g.copy()
   add(g,[node,beach_entry])
  obj=path13(g,dest[a],dest[z])
  ln=LineString([pt(*q) for q in obj['points']])
  hits=b[b.intersects(ln)].index.tolist()
  assert set(hits)<={275,298} and ln.intersection(water).length<.1
  table.append([key,j,obj['m'],obj['minutes']])
  print('TRIP',key,j,obj['m'],hits,round(ln.intersection(D['water'].geometry[0]).length,2),obj['points'][:2],obj['points'][-2:])
  dct[key].append(obj)
for name in ['museum','camp']:
 src=dest[name]
 print('access',name,xy(src),xy(v(src)),xy(snap(src)))
 for a in ('rail','bus'):
  path=nx.shortest_path(V,v(dest[a]),v(src),weight='minutes')
  c=dict(m=round(LineString(path).length),minutes=round(nx.path_weight(V,path,'minutes'),2),points=list(map(xy,path)))
  end=path13(F,v(src),src)
  print('CAR',a,name,c['m'],c['minutes'],end['m'],end['minutes'])
  dct[a+'_'+name+'_car']=[c,end]
  table.append([a+'_'+name+'_car','0/1',c['m']+end['m'],round(c['minutes']+end['minutes'],2)])
 catch=[]
 for g in [G,F]:
  dist=nx.single_source_dijkstra_path_length(g,root(src,g),weight='w')
  lengths=[dist.get(root(x,g),1e9)+Point(x).distance(Point(root(x,g)))+Point(src).distance(Point(root(src,g))) for i,x in zip(h.index,pts[:-2]) if i!=298]
  catch.append([sum(i<=t for i in lengths) for t in (750,1125,1500)])
 print('CATCH',name,catch)
 dct[name+'Catch']=catch
 noise=[]
 for site in ('noise','stadium'):
  for level in (95,105):
   n=gp.read_file((Path('../Геоданные/Шум')/(site+str(level)+'.geojson'))).to_crs(32635)
   obj=D['s_historic'].geometry[0] if name=='museum' else D['s_camp'].geometry[0]
   vals=n.loc[n.intersects(obj),'noise_level'].tolist()
   print('NOISE',name,site,level,sorted(set(vals)))
   noise.append(int(max(vals)) if vals else None)
 dct[name+'Sound']=noise
Path('tourism.json').write_text(json.dumps(dct,separators=(',',':'),allow_nan=False),encoding='utf8')
with open('tourism.csv','w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f,delimiter=';');w.writerow(['Маршрут','Проектная сеть','Метры','Минуты']);w.writerows(table)
