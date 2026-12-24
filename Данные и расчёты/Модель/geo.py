from pathlib import Path
import json,shapely as sh,geopandas as gp
src=Path(__file__).resolve().parent
layers=src.parent/'Геоданные'
D={}
for folder,prefix in [('Текущее состояние',''),('Сценарий','s_')]:
 for path in sorted((layers/folder).rglob('*.geojson')):
  raw=json.loads(path.read_text(encoding='utf-8-sig'))
  t=gp.GeoDataFrame.from_features(raw['features'],crs=raw['crs']['properties']['name']).to_crs(32635)
  t.geometry=t.geometry.force_2d().make_valid()
  key=prefix+path.stem
  assert key not in D
  D[key]=t
# Preserve the source layer order for point identifiers and rendering.
order=['port', 'fire_station', 's_building', 'cafe', 'convenience', 'blocks', 's_food_industry', 'roads', 'bus_stop', 'zoo', 'energy', 'boundary', 'boilerhouse', 'water', 'religion', 'pier', 'train_station', 's_landuse', 'parking', 'landuse', 'train_building', 'bank', 'substation', 'lake', 'railways', 'beach', 'stadium', 'park', 'cemetery', 'kindergarten', 'post_office', 'school', 's_embankment', 's_hotel', 's_camp', 's_pier', 's_chemical', 's_historic', 'historic', 'camp', 'building', 'mfz', 's_eco_routes', 'library', 'supermarket', 'embankment', 'outpost', 'reserve', 'forest']
assert set(D)==set(order)
D={k:D[k] for k in order}
reserve_shape=D['historic'].geometry[0]
assert D['s_food_industry'].geometry[0].intersection(reserve_shape).area<1e-5
assert D['s_landuse'].query('fid == 287').geometry.iloc[0].intersection(reserve_shape).area<1e-5
if __name__=='__main__':
 for key,layer in D.items():print(key,len(layer))
