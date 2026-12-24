// Allocation is integer and conservative across factories, then across cities.
const communityNames=['Выборг','Советский','Глебычево','Приморск']
const refs=[72530,7197,2599,6537].map(x=>Math.round(x*.579))
const busDefaults=()=>({shifts:2,seats:45,take:100,lag:20,scope:2,power:1,weights:refs.slice(),gates:['F1','F2','C1'],choice:'0:0'})
function apport(total,weights){
 const denom=weights.reduce((a,b)=>a+b,0)
 if(!denom)return weights.map(()=>0)
 const real=weights.map(w=>total*w/denom),counts=real.map(Math.floor)
 const order=real.map((v,i)=>[i,v-counts[i]]).sort((a,b)=>b[1]-a[1]||a[0]-b[0])
 for(let [i] of order.slice(0,total-counts.reduce((x,y)=>x+y,0)))counts[i]++
 return counts
}
// Choose the smallest fleet of the permitted sizes, then minimise empty seats.
function fitBuses(peak){
 if(!peak)return []
 const sizes=[18,25,35,40,45,50,55],n=Math.ceil(peak/55)
 let choices=new Map([[0,[]]])
 for(let j=0;j<n;j++){
  const more=new Map()
  for(let [total,set] of choices)for(let s of sizes)if(!more.has(total+s))more.set(total+s,set.concat(s))
  choices=more
 }
 return choices.get(Math.min(...[...choices.keys()].filter(k=>k>=peak)))
}
function shuttle(data,staff,outsiders,cfg){
 const ext=apport(outsiders,staff),routes=[],byTown=[0,0,0,0]
 const {seats,shifts,take,lag,scope,power,gates,weights}=cfg
 for(let j=0;j<3;j++){
  const gate=gates[j],minutes=data.cities.map(q=>q[1]+data.gates[gate][1])
  const counts=apport(ext[j],minutes.map((t,i)=>power===-1?1:weights[i]/Math.pow(t,power)))
  counts.forEach((people,i)=>{
   byTown[i]+=people
   const active=i<scope&&staff[j]>0
   const daily=active?Math.round(people*take/100):0
   const peak=Math.ceil(daily/shifts),fleet=Math.ceil(peak/seats)
   let runs=0
   for(let h=0;h<shifts;h++)runs+=2*Math.ceil((Math.floor(daily/shifts)+Number(h<daily%shifts))/seats)
   const time=Math.ceil(minutes[i]*(1+lag/100)+5)
   routes.push({i,j,gate,key:i+':'+j,people,active,daily,peak,fleet,runs,auto:minutes[i],time,mix:fitBuses(peak)})
  })
 }
 const sum=(field,arr=routes)=>arr.reduce((s,r)=>s+r[field],0)
 const count=sum('people'),covered=sum('people',routes.filter(r=>r.active)),daily=sum('daily')
 return {routes,ext,byTown,count,unassigned:outsiders-count,covered,daily,other:count-daily,peak:sum('peak'),fleet:sum('fleet'),runs:sum('runs'),under:sum('people',routes.filter(r=>r.auto<=30)),mean:count?routes.reduce((s,r)=>s+r.auto*r.people,0)/count:0}
}

const fs=require('node:fs'),assert=require('node:assert/strict')
const T=JSON.parse(fs.readFileSync('travel.json','utf8')),p=busDefaults()
const base=shuttle(T,[250,100,48],199,p)
assert.deepEqual(base.routes.flatMap(r=>r.mix),[50,18,25,18,18,18]);console.log(JSON.stringify({...base,routes:undefined}))
let lines=['Откуда;Вход;Работники;На автобусе в сутки;К смене;Автобусы;Рейсов за сутки;Авто мин;Автобус мин;Подбор мест по маршруту']
for(let r of base.routes)lines.push([communityNames[r.i],r.gate,r.people,r.daily,r.peak,r.fleet,r.runs,r.auto.toFixed(2).replace('.',','),r.active?r.time:'',r.mix.join(' + ')].join(';'))
fs.writeFileSync('shuttle.csv','\ufeff'+lines.join('\r\n'))
for(let seats of [18,35,45,55])for(let shifts of [1,2,3])for(let power of [-1,0,1,2])for(let scope of [2,4])for(let take of [0,55,100])for(let staff of [[250,100,48],[0,100,48],[0,0,0],[361,0,0]])for(let share of [0,.5,1]){
 const out=Math.round(staff.reduce((s,v)=>s+v,0)*share)
 const a=shuttle(T,staff,out,{...p,shifts,seats,power,scope,take})
 assert.equal(a.count,out)
 assert.equal(a.other+a.daily,out)
 if(!take||!out)assert.equal(a.fleet,0)
 if(scope===4&&take===100)assert.equal(a.daily,out)
 for(let r of a.routes){assert.equal(r.mix.length,Math.ceil(r.peak/55));assert.ok(r.mix.reduce((s,v)=>s+v,0)>=r.peak);assert.ok(r.fleet*seats>=r.peak&&r.runs*seats>=2*r.daily&&r.daily<=r.people);if(!staff[r.j])assert.equal(r.people,0)}
}
assert.equal(shuttle(T,[250,100,48],199,{...p,weights:[0,0,0,0]}).unassigned,199)
console.log(lines.join('\n'))
