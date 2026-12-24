from geo import *
from shapely.ops import nearest_points
from shapely.affinity import rotate
import pandas as pd
import math
from urbanomy.sei_calculate import SEREstimator
from shapely.geometry import box, Point
pop=int(D['boundary'].population[0])+sum(D['s_building'].population.astype(int))
assert pop==1422
sites=[*D['s_food_industry'].geometry,D['s_chemical'].geometry[0]]
homes=D['building'].query('is_living==1').geometry.union_all()
rail=D['railways'].geometry.union_all()
forest=D['forest'].geometry.union_all()
blocked=sh.union_all([D[k].geometry.union_all() for k in ['lake','water','energy','building']])
mem=reserve_shape
access=sh.LineString(nearest_points(mem,sh.union_all([part.exterior for part in sh.get_parts(sites[0])]))).buffer(2)
blocked=sh.union_all([blocked,mem.buffer(1),access])
def largest(g):
 return max([p for p in sh.get_parts(g) if p.geom_type=='Polygon'],key=lambda x:x.area)
clean=[largest(s.difference(blocked)) for s in sites]

# Illustrative siting on the largest connected component. Parameters in EPSG:32635.
# Rectangles follow local axes. Binary search scales each rectangle to the net target.
def site(i,x,y,az,ratio,ha):
 lo,hi=0,1200
 for _ in range(40):
  t=(lo+hi)/2
  rect=rotate(box(x-t*ratio,y-t,x+t*ratio,y+t),az)
  cut=largest(clean[i].intersection(rect))
  if cut.area>ha*10000:hi=t
  else:lo=t
 assert abs(cut.area-ha*10000)<.01 and cut.difference(sites[i]).area<.001 and cut.intersection(blocked).area<.001
 return cut
def xy(v):return [round(v[0]-586000,1),round(v[1]-6722000,1)]
def line(g):return [v for a in g.coords for v in xy(a)]
def shape(g):
 return [[line(g.exterior)]+[line(a) for a in g.interiors]]
def geo(i,g):
 s=sites[i]
 info=dict(ha=round(g.area/10000,4),envelope=round(s.area/10000,4),forest=round(g.intersection(forest).area/10000,4),forest0=round(s.intersection(forest).area/10000,4))
 for key,layer in [('home',homes),('rail',rail),('port',D['port'].geometry.union_all())]:
  info[key]=round(layer.distance(g),2)
  info[key+'0']=round(layer.distance(s),2)
 print(info,xy(g.centroid.coords[0]))
 return info
params=[(587300,6719520,-36,1.8,20),(586887,6720748,-11,1,2.5),(586010,6718160,-18,1.2,3)]
cores=[site(i,*args) for i,args in enumerate(params)]
options=[(586560,6720120),(587010,6719760),(587300,6719520)]
pd.DataFrame([geo(0,site(0,x,y,-36,1.8,20)) for x,y in options],index=['west','center','east']).to_csv('wheat_siting.csv',sep=';',decimal=',',encoding='utf-8-sig')
sites_info=[geo(i,g) for i,g in enumerate(cores)]
# SEREstimator uses area as a multiplier. Use m2 of site throughout, so both custom
# intensities have the same denominator. No floor-area or default business factors.
va_worker=658.3e9/161000
pit_rate=.13
settlement_share=.10
paid_2024=53438400
def calc(rows):
 jobs={}; wages={}; va={}; blocks=[]
 for code,ha,count,wage in rows:
  a=ha*10000
  jobs[code]=count/a
  wages[code]=wage
  va[code]=va_worker*count/a
  blocks.append(dict(land_use=code,built_area=a,investment_need=0))
 ser=SEREstimator(dict(population=pop,employment_base=0,va_per_m2_ops=va,jobs_per_m2=jobs,wage_by_use=wages,
      tax_rates=dict(pit=pit_rate,cit=0,prop=0,land=0)))
 t=ser.compute(pd.DataFrame(blocks),pretty=False).delta_ops_year
 n=sum(r[2] for r in rows)
 payroll=sum(r[2]*r[3]*12 for r in rows)
 assert math.isclose(t.iloc[2],payroll*pit_rate) and math.isclose(t.iloc[1]*pop,n*va_worker)
 return dict(ha=sum(r[1] for r in rows),jobs=n,wages=payroll,va=round(t.iloc[1]*pop,2),pit=round(t.iloc[2],2),local=round(t.iloc[2]*settlement_share,2))
r=[('WHEAT_SYRUP',20,250,86435),('COFFEE',2.5,100,86435),('DME',3,48,137812),('GRAIN_SMALL',5,100,86435),('GRAIN_MORE',20,361,86435)]
results=[calc([row]) for row in r]
scenarios=[calc([r[j],*r[1:3]]) for j in (3,0,4)]
print(scenarios)
pd.DataFrame(results+scenarios,index=[v[0] for v in r]+['TOTAL_small','TOTAL_base','TOTAL_more']).to_csv('plants.csv',sep=';',decimal=',',encoding='utf-8-sig')
pd.DataFrame(sites_info,index=[v[0] for v in r[:3]]).to_csv('footprints.csv',sep=';',decimal=',',encoding='utf-8-sig')
def links(layer):
 return [[[[j for p in nearest_points(g,layer) for j in xy(p.coords[0])]]] for g in cores]
out=dict(homes=links(homes),tracks=links(rail),results=results,scenarios=scenarios,geo=sites_info,shapes=[shape(g) for g in cores],centers=[xy(g.representative_point().coords[0]) for g in cores],paid=paid_2024)
Path('industry.json').write_text(json.dumps(out,separators=(',',':')),encoding='utf8')
