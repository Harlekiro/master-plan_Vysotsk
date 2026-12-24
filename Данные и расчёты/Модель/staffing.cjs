// Все расчёты строятся от выбранного числа рабочих мест. Срез населения по boundary.
// Площадь на жителя из momepy.floor_area, без предварительного округления.
const housingRate=48070.571/1135
function staffing(jobs,share,incumbentTarget,hh10){
 const living=Math.round(jobs*share/100)
 const existing=Math.min(living,incumbentTarget)
 const movers=living-existing,travel=jobs-living
 const growth=Math.round(movers*hh10/10)
 const pop=1122+growth,area=Math.round(growth*housingRate)
 const school=Math.ceil(pop*91/1000),garden=Math.ceil(pop*61/1000)
 // При округлении числа жителей 300,4 всё ещё даёт 300.
 const limit=Math.floor(3004/hh10)
 return {jobs,share,existing,movers,travel,living,hh10,others:growth-movers,growth,pop,area,
   housing:300-growth,meters:12706-area,school,schoolLeft:340-school,
   garden,withoutBranch:60-garden,gardenLeft:87-garden,limit,minimum:Math.max(0,living-limit)}
}

const fs=require('node:fs'),assert=require('node:assert/strict')
const ind=JSON.parse(fs.readFileSync('industry.json','utf8'))
const base=ind.scenarios[1].jobs, cases=[
 ['Сейчас без новых предприятий',0,50,74,24],
 ['Меньше местных кандидатов',base,50,50,24],
 ['Базовый',base,50,74,24],['Больше местных кандидатов',base,50,100,24],
 ['Семьи из трёх человек',base,50,74,30],
 ['Без поездок извне',base,100,74,24],
 ['Компактный',ind.scenarios[0].jobs,50,74,24],['Расширенный',ind.scenarios[2].jobs,50,74,24]]
let csv=['Вариант;Ставки;Доля проживающих после переезда %;Нынешние жители;Переедут работники;Приезжают на смены;Работники в городе;Чел. на домохозяйство;С ними;Прирост;Население;Нужно м²;Баланс жителей;Баланс м²;Нужно в школе;Баланс школы;Нужно в саду;Баланс без встроенного сада;Баланс с встроенным садом;Предел переездов работников;Минимум нынешних жителей в штате']
for(let [name,...args] of cases){
 const r=staffing(...args)
 csv.push([name,...Object.entries(r).map(([k,v])=>k==='hh10'?(v/10).toFixed(1).replace('.',','):v)].join(';'))
}
assert.deepEqual(Object.values(staffing(base,50,74,24)),[398,50,74,125,199,199,24,175,300,1422,12706,0,0,130,210,87,-27,0,125,74])
for(let n of [0,48,100,148,248,250,350,398,509])for(let s=0;s<=100;s+=5)
 for(let cur of [0,50,74,100,350])for(let hh=10;hh<=40;hh++){
 const r=staffing(n,s,cur,hh)
 assert.equal(r.existing+r.movers+r.travel,n)
 assert.equal(r.others+r.movers,r.growth)
 assert.ok(r.others>=0&&r.movers>=0&&r.travel>=0)
 assert.equal(r.meters>=0,r.housing>=0)
 assert.equal(r.gardenLeft>=0,r.pop<=1426)
 assert.equal(r.gardenLeft-r.withoutBranch,27)
 }
fs.writeFileSync('staffing.csv','\ufeff'+csv.join('\r\n'))
console.log(csv.slice(1).join('\n'))
