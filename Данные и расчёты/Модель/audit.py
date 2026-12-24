from geo import *
from math import ceil
import csv
b=D['building'].query('is_living==1')
h=D['s_building'].geometry.union_all()
f=D['forest'].geometry.union_all()
l=D['landuse']
def area(x):
 return round(x.area/10000,4)
def write(name,rows):
 with open(name+'.csv','w',encoding='utf-8-sig',newline='') as fd:
  w=csv.writer(fd,delimiter=';')
  for row in rows:w.writerow([str(v).replace('.',',') if isinstance(v,float) else v for v in row])
rows=[['Участок','га','м до жилого дома','м до ж/д','м до порта','га леса','м до тропы']]
for k in ['s_food_industry','s_chemical']:
 for idx,g in enumerate(D[k].geometry):
  rows.append([k+' '+str(idx),area(g),round(b.distance(g).min(),1),round(D['railways'].distance(g).min(),1),round(D['port'].distance(g).min(),1),area(g.intersection(f)),round(D['s_eco_routes'].distance(g).min(),1)])
write('industry',rows)
base=int(D['boundary'].population[0])
future=base+sum(D['s_building'].population.astype(int))
rows=[['Жители','Нужно в школе','Баланс школы','Нужно в саду','Баланс сада']]
for n in (base,future,1700):
 m=ceil(n*91/1000);t=ceil(n*61/1000)
 rows.append([n,m,D['school'].capacity[0]-m,t,D['kindergarten'].capacity[0]-t])
write('capacity',rows)
rows=[['Тип зоны','га на жилых участках']]
for typ,group in l.groupby('Тип'):
 s=group.geometry.union_all().intersection(h)
 if s.area>1:rows.append([typ,area(s)])
write('housing',rows)
a=D['embankment'].geometry[0];c=D['s_embankment'].geometry[0]
rows=[['Контур','га','дома до 300 м','дома до 500 м']]
for name,g in [('База',a),('Объединение',a.union(c))]:
 rows.append([name,area(g),*[int((b.geometry.centroid.distance(g)<=r).sum()) for r in (300,500)]])
write('shore',rows)
print('coast additional m2',c.difference(a).area)
trail=D['s_eco_routes'].geometry[0]
print('trail total and in forest',trail.length,trail.intersection(f).length)

b=D['building']
rows=[]
for site in ('noise','stadium'):
 for j,level in enumerate((95,105)):
  n=gp.read_file((Path('../Геоданные/Шум')/(site+str(level)+'.geojson'))).to_crs(32635)
  for th in [50,55,60,65]:
   g=sh.make_valid(n[n.noise_level>=th].geometry.union_all())
   ix=b.index[(b.is_living==1)&b.buffer(2).intersects(g)].tolist()
   rows.append(['Крепость' if site=='noise' else 'Стадион',level,th,len(ix),round(g.area/1e4,4)])
print(rows)
with open('sound.csv','w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f,delimiter=';');w.writerow(['Место','Источник, дБ','Порог, дБ','Домов','Площадь, га']);w.writerows(rows)
