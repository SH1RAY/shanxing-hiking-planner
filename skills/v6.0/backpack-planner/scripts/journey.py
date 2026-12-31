"""山行 6.0。实际路况、班次和许可由规划者查证，计算只读本次资料。"""
import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from personal import read_profile
from budget import calculate_budget
from field_guide import attach_pictures, shoot_plan
from loadbook import calculate, unique_fields

ROOT = Path(__file__).resolve().parent
ZONES = ('穿戴', '背负', '随行', '寄存', '不带')
STOCK = {'food': 'food_g', 'water': 'water_ml', 'fuel': 'fuel_g'}
MASS = {'base': 'base_g', 'shared': 'shared_g', 'camera': 'camera_g'}
GATES = ('通行许可', '往返衔接', '天气路况', '住宿补给', '队伍状态')
TODAY = dt.datetime.now().astimezone().date()


def dumps(value):
    return json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)


def stamp(value):
    content={**value}
    for key in ('gear','log'):
        content[key]=[{k:v for k,v in row.items() if k!='uid'} for row in value[key]]
    payload=json.dumps(content,ensure_ascii=False,sort_keys=True,allow_nan=False)
    return hashlib.sha256(payload.encode()).hexdigest()[:20]


def open_data(file):
    return json.loads(Path(file).read_text(encoding='utf-8-sig'), object_pairs_hook=unique_fields)


def dates(start, end):
    a, b = map(dt.date.fromisoformat, (start, end))
    if b < a:
        raise ValueError('返程日期早于出发日期')
    return [(a + dt.timedelta(days=i)).isoformat() for i in range((b-a).days+1)]


def suggest(profile):
    kinds = open_data(ROOT.parent/'references/catalog.json')
    index = {k['id']: k for k in kinds}
    groups = {k: [] for k in ZONES}
    need = []
    for key,kind in index.items():
        if kind['when'] not in ('all','trail'):
            continue
        ids=[i for i,row in enumerate(profile['gear'],1) if row['type']==key]
        if len(ids)==1:
            i=ids[0]
            record=profile['gear'][i-1]
            zone='穿戴' if record['role']=='worn' else ('随行' if record['role'] in STOCK else '背负')
            groups[zone].append(i)
        elif len(ids)>1:
            need.append(kind['title']+' · 同类选一或核定数量')
        else:
            need.append(kind['title']+' · 核实是否已有')
    return groups,need


def start(args, profile):
    a, sep, b = args.when.partition('/')
    if not sep:
        b = a
    elif b.isdigit():
        b = (dt.date.fromisoformat(a) + dt.timedelta(days=int(b)-1)).isoformat()
    days = dates(a, b)
    if not (args.origin.strip() and args.destination.strip()):
        raise ValueError('请提供出发地与目的地')
    result = dict(origin=args.origin, destination=args.destination, start=days[0], end=days[-1],
                  profile=stamp(profile), checked=TODAY.isoformat(), options={}, summary='',
                  gates=dict.fromkeys(GATES, '待核'), checks=[], sources={}, notes=[],
                  weather=[], alerts=[], gear={k: [] for k in ZONES}, missing=[], gearNotes=[],
                  cost=[], reserve=None, budget={}, region='CN', conditions=[], firstSteps='', emergency={}, days=[])
    result["gear"],result["missing"]=suggest(profile)
    for day in days:
        result['days'].append(dict(date=day, route='', stay='', details='', meals='', fallback='', photos=[], hike=None))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open('x', encoding='utf8') as f:
        f.write(dumps(result))
    print(dumps(dict(file=str(args.out), simulated=profile['simulated'], log=profile['log'],
                     gear={i: g for i,g in enumerate(profile['gear'],1)}, preferences=profile['preferences'])))


def pack(plan, profile):
    chosen, used = [], {}
    owned = profile['gear']
    for z, rows in plan['gear'].items():
        if z not in ZONES or not isinstance(rows, list):
            raise ValueError('分区请用穿戴、背负、随行、寄存或不带，每组为数组')
        for row in rows:
            choice = {'id':row} if type(row) is int else row
            if not isinstance(choice, dict):
                raise ValueError('装备需写资料序号或物品对象')
            if 'id' in choice:
                i = choice['id']
                if type(i) is not int or not 1 <= i <= len(owned):
                    raise ValueError('装备序号无效')
                item = owned[i-1].copy()
                count = choice.get('qty',item['qty'])
                if type(count) is not int or count < 1 or count > item['qty']-used.get(i,0):
                    raise ValueError('超出库存或重复计重，序号 '+str(i))
                used[i] = used.get(i,0)+count
                item.update(qty=count,source='模拟' if profile['simulated'] else '自有')
            else:
                item = dict(brand='', model='', url='', qty=1, role='base', grams=None)
                item.update(choice)
                if item.get('source') not in ['待补','估算','借用','租赁','本次提供','待核']:
                    raise ValueError('新增物品请注明来源，不得标为自有')
            if not item.get('name') or type(item['qty']) is not int or item['qty']<1:
                raise ValueError('请检查物品名称与数量')
            if item['role'] not in (*STOCK,*MASS,'worn'):
                raise ValueError('物品归属无效')
            if item['role'] in STOCK and z=='穿戴':
                raise ValueError('食水和燃料应计入背包')
            if item['grams'] is not None and (type(item['grams']) not in (int,float) or not 0<=item['grams']<=1e6):
                raise ValueError('物品重量无效')
            item['zone']=z
            chosen.append(item)
    if any(item.get('type')=='tent' and item.get('bundle') and item['zone'] not in ('寄存','不带') for item in chosen):
        if any(item.get('type') in ('poles','peg','guy') and item['zone'] not in ('寄存','不带') for item in chosen):
            raise ValueError('整帐已含配件，先排除重复计重的帐杆、地钉和风绳')
    return chosen


def weigh(items, opts, day, carry=False):
    info = dict.fromkeys([*MASS.values(),'worn_g'],0)
    supply = dict.fromkeys(STOCK.values(),0)
    stored = dict.fromkeys(STOCK.values(),0)
    unknown = []
    missing_stock=set()
    override=day.get('stock',{})
    if not isinstance(override,dict) or any(k not in supply or type(x) is not int or x<0 for k,x in override.items()):
        raise ValueError('出发库存有误，请用非负整数克或毫升')
    worn=[i for i in items if i['zone']=='穿戴']
    for v in items:
        zone = v['zone']
        if zone=='不带' or (zone=='寄存' and not carry):
            continue
        role = v['role']
        if role in STOCK and STOCK[role] in override and zone!='寄存':
            continue
        if v['grams'] is None:
            if role in STOCK:
                missing_stock.add(STOCK[role])
            elif zone!='穿戴':
                unknown.append(v['name'])
            continue
        g=round(v['qty']*v['grams'])
        if role in STOCK:
            target=stored if zone=='寄存' else supply
            target[STOCK[role]]+=g
        else:
            k='worn_g' if zone=='穿戴' else MASS.get(role,'base_g')
            info[k]+=g
    supply.update(override)
    for key in stored:
        supply[key]+=stored[key]
    for k in ('limit_g','capacity_ml'):
        if opts.get(k) is not None:
            info[k]=opts[k]
    if not any(i['zone'] in ('背负','随行') and i['role'] not in STOCK for i in items):
        unknown.append('背负清单')
    if day.get('hike'):
        for k in ('food_g','water_ml'):
            if not supply[k]:
                missing_stock.add(k)
    unknown.extend(sorted(missing_stock))
    book = dict(info, start=supply, events=day.get('events',[]))
    stats=calculate(dict(book,events=[]))
    try:
        stats=calculate(book)
    except ValueError as exc:
        stats['error']=str(exc)
        for n in range(1,len(book['events'])):
            try:
                partial=calculate(dict(book,events=book['events'][:n]))
            except ValueError:
                break
            stats.update(partial)
    if not worn or any(i['grams'] is None for i in worn):
        stats['穿戴不计入_g']=None
    if unknown or 'error' in stats:
        stats['known_g']=stats.pop('峰值_g')
        if unknown:
            stats['unknown']=unknown
            stats['固定背重_g']=None
        if stats['是否超限'] is False:
            stats['是否超限']=None
        stats.pop('明细',None)
    stats['book']=book
    return stats


def pace(hike, log, opts, weight, day, checked):
    obj = dict(hike, load=weight/1000 if weight is not None else None, stage=day)
    if obj.get('terrain') in ('冰雪','其他') or obj.get('technical'):
        obj.update(terrain='冰雪' if obj.get('terrain')=='冰雪' else '其他', manual=None)
    travel = {k:opts[k] for k in ('maxKm','maxUp','maxMove','condition') if k in opts}
    travel.update({k:obj[k] for k in ('arrive','approach','depart','transfer') if k in obj})
    data = dict(today=checked,log=log,trip=travel,days=[obj])
    proc = subprocess.run(['node',str(ROOT/'pace.cjs')],input=dumps(data),encoding='utf-8',
                          capture_output=True,timeout=20,check=False)
    if proc.returncode:
        raise ValueError(proc.stderr)
    row = json.loads(proc.stdout)['results'][0]
    row['extra'] = [s for s in row['extra'] if not (
        (s.startswith('首日抵达') and hike.get('localStart') is True)
        or (s.startswith('返程时限') and hike.get('localEnd') is True))]
    row['turn']=None
    if row['hold']:
        row['extra'].append('当前状态不采用折返试算。')
    if (row['end'] is not None and row['move'] is not None and not any('缺当日' in x for x in row['extra'])
        and all(type(obj.get(k)) is int and obj[k]>=0 for k in ('returnMove','returnStop','reserve')) and obj['returnMove']>0):
        turn = row['end']-obj['returnMove']-obj['returnStop']-obj['reserve']
        row['turn']=turn
        if row['start'] is not None and turn<=row['start']:
            row['blocked']=True
            row['extra'].append('最迟折返点已不晚于起步时间。')
    return row


def compute(plan, profile, replay=False):
    if plan['profile']!=stamp(profile):
        raise ValueError('个人资料发生变化。请重新 start 并核对装备序号。')
    if dates(plan['start'],plan['end']) != [d['date'] for d in plan['days']]:
        raise ValueError('日程必须按日期覆盖出发至返程，不可缺日或重复')
    checked=dt.date.fromisoformat(plan['checked']).isoformat()
    if checked>TODAY.isoformat():
        raise ValueError('查询日期不可在未来')
    opts={**profile['preferences'], **plan['options']}
    for field in ['capacity_ml','limit_g','maxKm','maxUp','maxMove']:
        if opts.get(field) is not None and (type(opts[field]) not in (int,float) or opts[field]<0):
            raise ValueError('请核对个人偏好中的 '+field)
    for day in plan['days']:
        h=day.get('hike')
        if h is not None and (not isinstance(h,dict) or not h):
            raise ValueError('非徒步日请用 null，徒步日请填入实际路段')
        if h and (type(h.get('delay',30)) is not int or h.get('delay',30)<0):
            raise ValueError('延迟起步分钟需为非负整数')
    budget=calculate_budget({**plan,'simulated':profile['simulated'],'replay':replay})
    gear=pack(plan,profile)
    issues=[]
    blocked=[]
    if not replay and (checked!=TODAY.isoformat() or plan['start']<TODAY.isoformat()):
        issues.append('历史日期或资料已过期，重新查证后才能使用')
    for key in GATES:
        state=plan['gates'].get(key)
        if state=='停行':
            blocked.append(key+'要求停行')
        elif state!='已核':
            issues.append(key+'待核')
    if not plan['weather'] or not plan['sources'].get('天气'):
        issues.append('无可核实天气资料')
    if not plan['sources'].get('路线') or not plan['sources'].get('交通'):
        issues.append('需补路线与交通依据')
    if not gear or plan.get('missing') or any(i['source'] in ('待补','待核') for i in gear):
        issues.append('装备尚待核齐')
    if not profile['log']:
        issues.append('暂无个人实绩，不推断体能')
    if not profile['gear']:
        issues.append('无个人装备档案')
    if any(not d.get(k) for d in plan['days'] for k in ('route','stay','details','meals','fallback')):
        issues.append('部分日期的行程、食宿或退出方案未填')
    outcomes=[]
    stage=0
    history=profile['log']
    for i,d in enumerate(plan['days'],1):
        name='D'+str(i)
        hike,shoot=shoot_plan(d)
        stage=stage+1 if hike else 0
        result={'day':i,'date':d['date'],'shoot':shoot}
        outcomes.append(result)
        if not hike and not d.get('weigh'):
            continue
        use=gear
        if 'gear' in d:
            use=pack(d,profile)
            result['kit']=use
        load=weigh(use,opts,d,d.get('carryStored',False))
        result['load']=load
        if load.get('穿戴不计入_g') is None:
            issues.append(name+' 穿戴重量待核')
        if 'unknown' in load:
            issues.append(name+' 背重缺项')
        if 'error' in load:
            blocked.append(name+' '+load['error'])
        if load.get('是否超限'):
            blocked.append(name+' 至少超重 '+str(load['超出上限_g'])+' g')
        if load.get('容量缺口_ml'):
            blocked.append(name+' 容器至少缺 '+str(load['容量缺口_ml'])+' mL')
        if not hike:
            continue
        normal=pace(hike,history,opts,load.get('峰值_g'),stage,checked)
        result['time']=normal
        if shoot['count']:
            result['timing']={k:hike.get(k) for k in ('stop','returnStop')}
            if shoot['extra']:
                if hike.get('timeline') or hike.get('exit') or any('留守' in k for k in plan['emergency']):
                    blocked.append(name+' 新增拍摄，重排检查点与联络时间后再执行')
                result['withoutPhotos']=pace(d['hike'],history,opts,load.get('峰值_g'),stage,checked)
            if normal['slack'] is not None and normal['slack']<0:
                issues.append(name+' 时间不足，先取消拍摄再复算')
        if normal['blocked'] or normal['hold'] or normal['limitsHit'] or hike.get('terrain')=='冰雪' or hike.get('technical'):
            blocked.append(name+' 本段暂缓，采用备用安排')
        if normal['move'] is not None and not normal['comp']['samples']:
            issues.append(name+' 采用独立核实时长，非个人配速')
        if normal['slack'] is None or any('缺当日' in s for s in normal['extra']) or (hike.get('roundtrip') and normal['turn'] is None) or any('接驳待核' in s for s in normal['extra']):
            issues.append(name+' 时间或接驳待核')
        if hike.get('alternateTerrain') and hike.get('terrain') not in ('冰雪','其他') and not hike.get('technical'):
            result['alternate']=pace(dict(hike,terrain=hike['alternateTerrain']),history,opts,load.get('峰值_g'),stage,checked)
        if any(j['zone']=='寄存' for j in use) and not d.get('carryStored'):
            alt=weigh(use,opts,d,True)
            result['carry']=alt
            result['carryTime']=pace(hike,history,opts,alt.get('峰值_g'),stage,checked)
    if not any('time' in row for row in outcomes):
        issues.append('没有已排定的徒步段')
    return dict(version='6.0',budget=budget,simulated=profile['simulated'],replay=replay,options=opts,
                issues=issues,blocked=blocked,days=outcomes,items=gear)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    modes=cli.add_subparsers(dest='cmd',required=True)
    new=modes.add_parser('start')
    for k in ['origin','destination','when']:
        new.add_argument(k)
    build=modes.add_parser('build')
    build.add_argument('manifest',type=Path)
    build.add_argument('--replay',action='store_true')
    for sub in (new,build):
        sub.add_argument('--profile',type=Path)
        sub.add_argument('--out',type=Path,required=True)
    args=cli.parse_args()
    profile=read_profile(args.profile)
    if args.cmd=='start':
        return start(args,profile)
    from briefing import prepare
    from field_report import render
    plan=open_data(args.manifest)
    result=compute(plan,profile,args.replay)
    attach_pictures(plan,args.manifest.parent)
    report=prepare(plan,result,profile)
    html=render(report)
    args.out.mkdir(parents=True,exist_ok=True)
    for file,body in [('check.json',dumps(result)),('report.json',dumps(report)),('plan.html',html)]:
        (args.out/file).write_text(body,encoding='utf8')
    print(dumps(dict(status=report['status'],warnings=result['blocked']+result['issues'],html=str(args.out/'plan.html'))))


if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf8')
    try:
        main()
    except (OSError,ValueError,TypeError,KeyError,OverflowError,subprocess.SubprocessError) as err:
        print('生成中止，请检查输入与运行环境。'+str(err),file=sys.stderr)
        sys.exit(2)

