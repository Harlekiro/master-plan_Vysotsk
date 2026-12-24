from geo import *
import objectnat as o
b=D['building']
for site,srcpt in [('noise',sh.Point(586100,6723000)),('stadium',D['stadium'].geometry[0].centroid)]:
 p=gp.GeoDataFrame(geometry=[srcpt],crs=32635)
 obs=b[b.distance(srcpt)<1300].explode(index_parts=False).reset_index(drop=True)
 green=D['forest'].geometry.union_all().intersection(srcpt.buffer(1450)).simplify(0.65)
 trees=gp.GeoDataFrame(geometry=[x for x in sh.get_parts(green) if x.geom_type=='Polygon' and x.area>1],crs=32635)
 print('forest',len(trees),trees.area.sum(),green.distance(srcpt))
 for level in (95,105):
  n=o.simulate_noise(p,obs,level,500,target_noise_db=40,reflection_n=1,db_sim_step=5,use_parallel=False,air_temperature=15,trees=trees,tree_resolution=8)
  n.to_crs(32635).to_file(layers/'Шум'/f'{site}{level}.geojson')
