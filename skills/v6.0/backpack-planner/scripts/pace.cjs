/* Offline hiking time comparison. Minutes of walking exclude stops. */
;(()=>{
'use strict';
const terrains=['普通山径','石阶栈道','碎石陡坡','林地泥路','沙地','冰雪','其他'];
const valid=(v,max=1e6,min=0)=>Number.isFinite(v)&&v>=min&&v<=max;
const isMin=(v,min=0)=>Number.isInteger(v)&&valid(v,1439,min);
function clock(t){if(typeof t!=='string'||!/^([01]\d|2[0-3]):[0-5]\d$/.test(t))return null;return Number(t.slice(0,2))*60+Number(t.slice(3))}
function show(t){
 if(!Number.isFinite(t))return '待定';
 let d=Math.floor(t/1440),m=t-d*1440;
 return (d<0?(d===-1?'前日':'提前'+(-d)+'日'):d>0?(d===1?'次日':'第'+(d+1)+'日'):'')+String(Math.floor(m/60)).padStart(2,'0')+':'+String(m%60).padStart(2,'0')
}
const dayStamp=t=>typeof t==='string'&&/^\d{4}-\d\d-\d\d$/.test(t)&&Number.isFinite(Date.parse(t))&&new Date(t).toISOString().startsWith(t)?Date.parse(t):null;
const has=(d,k)=>d&&d[k]!==null&&d[k]!==undefined&&d[k]!=='';
function missing(v){
 return [['km','公里数',1000,0.01],['up','上升',20000,0],['down','下降',20000,0],['load','背重',200,0]].filter(([k,,hi,lo])=>!valid(v[k],hi,lo)).map(a=>a[1]).concat(terrains.includes(v.terrain)?[]:['路面'])
}
function compare(log,d,i,today){
 const reject={},risks=[],eligible=[],skipped=missing(d);
 const explain=[],track=(s)=>{reject[s]=(reject[s]||0)+1};
 const note=s=>{if(!explain.includes(s))explain.push(s)};
 const barriers=['冰雪','其他'];
 for(const [idx,v] of log.entries()){
  if(!v||typeof v.name!=='string'||!v.name.trim()){track('无山名');continue}
  const at=dayStamp(v.date),label=v.name+(v.route?' · '+v.route:'');
  if(v.date&&(at===null||at>today)){track('日期无效或在未来');continue}
  if(v.outcome!=='完成'||v.effort==='力竭'){
   if(['未完成','提前下撤'].includes(v.outcome)||v.effort==='力竭')risks.push({idx,label,reason:v.effort==='力竭'?'力竭':v.outcome});
   track('未完成、力竭或仅记山名');continue
  }
  if(missing(v).length||!isMin(v.minutes,1)){track('缺里程、升降、背重、路面或净行走时间');continue}
  if(skipped.length||barriers.includes(d.terrain))continue;
  if(v.terrain!==d.terrain){track('路面不同');continue}
  const ratio=d.km/v.km,grade=Math.max(...['up','down'].map(k=>Math.abs(d[k]/d.km-v[k]/v.km)));
  if(ratio<2/3||ratio>1.5){track('距离差异较大');continue}
  if(grade>30){track('每公里升降相差超过 30 米');continue}
  if(Math.abs(d.load-v.load)>3){track('背重相差超过 3 kg');continue}
  if(valid(v.high,9000,-500)&&valid(d.high,9000,-500)&&Math.abs(v.high-d.high)>500){track('最高海拔相差超过 500 米');continue}
  const num=Number.isInteger(v.day)&&v.day>=1?v.day:null;
  const fresh=at!==null&&today-at<=365*86400000;
  const rank=[num===i?0:1,fresh?0:1,grade/30+Math.abs(Math.log(ratio))+Math.abs(d.load-v.load)/3,-(at||0)];
  eligible.push({idx,label,rank,fresh,num,minutes:Math.ceil(v.minutes*d.km/v.km-1e-8)})
 }
 if(skipped.length)note('目标日待填'+skipped.join('、')+'。');
 if(barriers.includes(d.terrain))note('冰雪或未分类路面不自动推算，需另做路线与能力评估。');
 const samples=eligible.sort((a,b)=>{for(let j=0;j<a.rank.length;j++)if(a.rank[j]!==b.rank[j])return a.rank[j]-b.rank[j];return 0}).slice(0,3);
 if(!samples.length&&!skipped.length&&!barriers.includes(d.terrain))note(log.length?'没有相近的已完成日段。':'尚未录入爬山履历。');
 if(samples.length===1)note('仅一条可比实绩，无法判断波动。');
 for(const s of samples){
  const v=log[s.idx];
  if(!s.fresh)note('有记录日期缺失或距今超过一年，请复核近期状态。');
  if(!v.effort)note('部分实绩未注明体感。');
  if(v.effort==='吃力')note('有相似线路走得吃力，优先缩短或减去可选负担。');
  if(i>1&&(s.num==null||s.num<i))note('含较早日段或未知天次，不能推定连续多日耐力。');
  if(!valid(v.high,9000,-500)||!valid(d.high,9000,-500))note('海拔资料不全，不能推断高海拔适应能力。');
 }
 if(samples.length){
  const beyond=[['km','里程'],['up','上升'],['down','下降'],['load','背重'],['high','最高海拔']].filter(([key])=>samples.every(s=>Number.isFinite(log[s.idx][key])&&Number.isFinite(d[key])&&d[key]>log[s.idx][key])).map(z=>z[1]);
  if(beyond.length)note(beyond.join('、')+'超出所选样本，估时只供比较，先核对更短的备选段。')
 }
 if(risks.length)note('有下撤、未完成或力竭记录，先复盘当时的限制。');
 const times=samples.map(s=>s.minutes);
 return {samples:samples.map(({idx,label,minutes})=>({idx,label,minutes})),risks,reject,explain,low:times.length?Math.min(...times):null,high:times.length?Math.max(...times):null};
}
function schedule({log=[],days=[],trip={},today}={}){
 if(!Array.isArray(log)||!Array.isArray(days)||!days.length||days.length>10||!trip||typeof trip!=='object')throw Error('需要 1 至 10 个日段和履历数组');
 const now=dayStamp(today)??Math.floor((Date.now()+28800000)/86400000)*86400000;
 const inbound=clock(trip.arrive),outbound=clock(trip.depart);
 const ready=inbound!==null&&isMin(trip.approach)?inbound+trip.approach:null;
 const exit=outbound!==null&&isMin(trip.transfer)?outbound-trip.transfer:null;
 const results=days.map((d,n)=>{
  if(!d||typeof d!=='object')throw Error('日段格式不正确');
  const comp=compare(log,d.technical?{...d,terrain:'其他'}:d,Number.isInteger(d.stage) && d.stage>0 ? d.stage : n+1,now);
  const first=n===0,last=n===days.length-1;
  const opening=clock(d.start),close=clock(d.limit),extra=[];
  const sources=[[opening,'计划起步'],[first?ready:null,'去程接驳']].filter(a=>a[0]!==null).sort((a,b)=>b[0]-a[0]);
  const limits=[[close,'当日时限'],[last?exit:null,'返程接驳']].filter(a=>a[0]!==null).sort((a,b)=>a[0]-b[0]);
  const start=sources[0]?.[0]??null,end=limits[0]?.[0]??null;
  const override=isMin(d.manual,1)?d.manual:null;
  const hold=trip.condition==='尚未恢复或不适';
  const unsuitable=d.technical||d.terrain==='冰雪'||d.terrain==='其他';
  const move=hold||unsuitable?null:override===null?comp.high:Math.max(override,comp.high??0);
  const limitsHit=[];
  if(trip.condition==='近期训练减少')extra.push('近期训练减少，优先找更短、能提前结束的日段，复核实测耗时。');
  if(hold)extra.push('当前状态尚未恢复或不适，先暂停计划，不沿用历史配速。');
  for(const [key,x,title,unit] of [['maxKm',d.km,'当日里程','km'],['maxUp',d.up,'当日上升','m'],['maxMove',move,'净走时间','分钟']]){
   const cap=trip[key];if(!valid(cap,20000,key==='maxUp'?0:0.01))continue;
   if(!valid(x))extra.push(title+'待核，尚不能与自设上限比较。');
   else if(x>cap)limitsHit.push(title+'超出自设上限 '+Number((x-cap).toFixed(3))+' '+unit);
  }
  if(limitsHit.length)extra.push(limitsHit.join('，')+'。改走更短或爬升更少的已开放路段，或在合法过夜点拆分后重算。');
  if(first&&ready===null)extra.push('首日抵达时间和进山接驳待核。');
  if(last&&exit===null)extra.push('返程时限与出山接驳待核。');
  if(start===null)extra.push('缺起步时间。');
  if(close===null)extra.push('缺当日天黑前、门禁或入住等最早时限。');
  if(first&&ready!==null&&opening!==null&&ready>opening)extra.push('接驳比计划起步晚 '+(ready-opening)+' 分钟，已按接驳重排。');
  if(!hold&&move===null)extra.push('缺可比实绩，可填独立核实的净行走分钟。');
  if(!hold&&override!==null&&comp.high>override)extra.push('手填时间短于履历慢值，采用后者。');
  const overhead=isMin(d.stop)&&isMin(d.reserve)?d.stop+d.reserve:null;
  if(overhead===null)extra.push('停留和机动分钟需分别填写。');
  if(d.reserve===0)extra.push('没有预留机动时间。');
  const budget=end!==null&&start!==null&&overhead!==null?end-start-overhead:null;
  const arrive=start!==null&&move!==null&&isMin(d.stop)?start+move+d.stop:null;
  const latest=end!==null&&move!==null&&overhead!==null?end-overhead-move:null;
  const slack=budget!==null&&move!==null?budget-move:null;
  const roundtrip=d.roundtrip??(has(d,'returnMove')||has(d,'outboundMove'));
  let turn=null,turnArrival=null,turnSlack=null,segmentMismatch=false;
  if(roundtrip){
   if(has(d,'outboundMove')&&(!isMin(d.outboundMove,1)||(move!==null&&d.outboundMove>=move)))
    throw Error('去程净走分钟必须为正整数且小于全程净走分钟');
   if(isMin(d.stop)&&d.returnStop>d.stop)
    throw Error('回程停留不能超过全天停留');
   if(move!==null&&isMin(d.outboundMove,1)&&isMin(d.returnMove,1)&&d.outboundMove+d.returnMove<move){
    segmentMismatch=true;
    extra.push('去程与保守回程合计少于全程净走，分段时长需复核。');
   }
   if(move!==null&&isMin(d.returnStop)){
    if(close!==null&&isMin(d.returnMove,1)&&isMin(d.reserve))
     turn=end-d.returnMove-d.returnStop-d.reserve;
    if(start!==null&&isMin(d.outboundMove,1)&&isMin(d.stop))
     turnArrival=start+d.outboundMove+(d.stop-d.returnStop);
   }
   if(turn!==null&&turnArrival!==null){
    turnSlack=turn-turnArrival;
    if(turnSlack<0)extra.push('按原计划要晚 '+(-turnSlack)+' 分钟才能往回走，请不要继续走到原定折返点。');
   }else if(turn!==null&&start!==null&&turn<=start){
    extra.push('出发时就已到达或超过最晚折返时间。');
   }else if(!hold&&!unsuitable){
    extra.push('去程和回程各要多久还得核实。仅凭全天剩余时间，无法判断能否按时到达折返点。');
   }
  }
  const effectiveSlack=!roundtrip?slack:turnSlack===null?null:Math.min(slack,turnSlack);
  const effectiveLatest=!roundtrip?latest:effectiveSlack===null?null:start+effectiveSlack;
  // Unknown parts are omitted only to prove a lower bound on duration.
  const minimum=(move??0)+(isMin(d.stop)?d.stop:0)+(isMin(d.reserve)?d.reserve:0);
  const missedTurn=(turn!==null&&start!==null&&turn<=start)||(turnSlack!==null&&turnSlack<0);
  const blocked=missedTurn||(start??0)+minimum>(end??1439)||(start!==null&&start>=1440)||(end!==null&&end<=0)||(end!==null&&start!==null&&end<=start)||(latest!==null&&latest<0)||(budget!==null&&budget<=0)||(slack!==null&&slack<0);
  if(blocked)extra.push('时间不够。请调整接驳、改走已确认开放的短路线或改期，保留休息和应急时间。');
  return {day:n+1,hold,limitsHit,comp,start,end,binding:limits[0]?.[1]||null,move,budget,arrive,latest,slack,
   roundtrip,turn,turnArrival,turnSlack,segmentMismatch,effectiveLatest,effectiveSlack,blocked,extra}
 });
 return {ready,exit,results}
}
const api={schedule,show,terrains};
if(typeof module==='object'&&module.exports){module.exports=api;
 if(require.main===module){try{
  const r=require('node:fs').readFileSync(process.argv[2]||0,'utf8').replace(/^\uFEFF/,'');
  console.log(JSON.stringify(schedule(JSON.parse(r)),null,2))
 }catch(e){console.error(e.message);process.exitCode=1}}
}else window.paceCalc=api
})();


