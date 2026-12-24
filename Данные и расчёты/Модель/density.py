"""BlocksNet 0.1.0, housing-only indices for the two project sites."""
from pathlib import Path
import sys, types, csv
from importlib.util import find_spec
from importlib.metadata import distribution
vendor = Path(__file__).resolve().parent / "vendor"
sys.path.insert(0,str(vendor))
wheel = next(vendor.glob("blocksnet-0.1.0-*.whl"),None)
# Use the original models directly, avoiding the optional optimizers and their dependencies.
if wheel:
    sys.path.insert(0,str(wheel))
else:
    assert distribution("blocksnet").version=="0.1.0"
root = next(iter(find_spec("blocksnet").submodule_search_locations))
for name, path in [("blocksnet",root),("blocksnet.models",str(Path(root)/"models"))]:
    package = types.ModuleType(name)
    package.__path__ = [path]
    package.__package__ = name
    sys.modules[name] = package
from blocksnet.models.city import Block,Building
from geo import D
import momepy as mm
homes=D['building'].query("population>0")
sqm=mm.floor_area(homes.footprint_area,homes.number_of_floors*3,floor_height=3).sum()/homes.population.sum()
land=D['landuse'].query("Тип=='Индивидуальная жилая застройка'").geometry.union_all()
sites=D['s_building'].copy()
sites['geometry']=sites.geometry.intersection(land)
out=[]
for floors in (1,2,3):
    blocks=[]
    for j,site in sites.iterrows():
        pop=int(site.population)
        area=sqm*pop
        # A summary of the planned housing stock, no invented building geometries.
        block=Block.model_construct(id=j,geometry=site.geometry,buildings=[])
        block.buildings.append(Building.model_construct(id=j,block=block,number_of_floors=floors,
            build_floor_area=area,footprint_area=area/floors,population=pop))
        blocks.append(block)
    both=Block.model_construct(id=-1,geometry=sites.geometry.union_all(),buildings=[b.buildings[0] for b in blocks])
    for b in [*blocks,both]:
        assert abs(b.l-floors)<1e-8
        name={230:"А",70:"Б",300:"Итого"}[b.population]
        row=[name,floors,b.population,*[round(x,5) for x in [b.site_area,b.build_floor_area,b.footprint_area,b.fsi,b.gsi,b.osr]]]
        print(row)
        out.append(row)
assert round(both.build_floor_area)==12706
with open('blocksnet_housing.csv','w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f,delimiter=';')
    w.writerow(['Участок','Этажей','Жители','Земля ИЖС, м²','Площадь этажей, м²','Пятно, м²','FSI','GSI','OSR'])
    w.writerows(out)
