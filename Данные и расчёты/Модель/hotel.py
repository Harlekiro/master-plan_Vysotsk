"""Hotel access. Walking paths use the city network, cars finish at its last service-road junction."""
from model import *
hotel=at('s_hotel')
rail=at('train_station')
drop=v(r.geometry[163].coords[-1])
assert Point(drop).distance(Point(pt(-15.7,990.9)))<1
for i,j,e in V.edges(data=True):
 line=LineString([i,j])
 idx=veh.sindex.nearest(line.centroid,return_all=False)[1][0]
 road=veh.iloc[idx]
 speed=45 if road.name==315 or road.highway=='tertiary' else 15 if road.highway in ('service','living_street') else 25
 e['minutes']=e['w']*.06/speed
def path13(net,x,y):
 m,p=route(net,x,y)
 p=[v for j,v in enumerate(p) if j==0 or v!=p[j-1]]
 assert abs(LineString(p).length-m)<1
 return dict(m=m,minutes=round(m/75,2),points=p)
def car13(src):
 path=nx.shortest_path(V,v(src),drop,weight='minutes')
 assert nx.is_simple_path(V,path)
 return dict(m=round(LineString(path).length),minutes=round(nx.path_weight(V,path,'minutes'),2),points=list(map(xy,path)))
rows=[]
for j,net in enumerate([G,F]):
 end=path13(net,drop,hotel)
 assert end['points'][0]==xy(drop) and not b.intersects(LineString([pt(*q) for q in end['points']])).any()
 rows.append([[path13(net,at('bus_stop'),hotel)],[path13(net,rail,hotel)],[car13(rail),end],[car13(at('bus_stop',5)),end]])
 assert rows[-1][0][0]['m']==out['routes'][j][6][0]
 print('HOTEL',j,[[(s['m'],s['minutes'],s['points'][0],s['points'][-1]) for s in route13] for route13 in rows[-1]])
Path('hotel.json').write_text(json.dumps(rows,separators=(',',':'),allow_nan=False),encoding='utf8')
