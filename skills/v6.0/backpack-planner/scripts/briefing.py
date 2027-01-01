"""把逐日计算整理为可打印的独立行程。"""
from hashlib import sha256
from budget import budget_blocks
from field_guide import field_sections


def text(value, title='', kind='text'):
    return dict(kind=kind, title=title, text=value or '待核实')


def table(title, headers, rows):
    return dict(kind='table',title=title,head=headers.split(),rows=[[str(v) if v is not None else '待核' for v in row] for row in rows])


def group(kind, title, items):
    return dict(kind=kind, title=title, items=items)


def clock(m):
    if m is None:
        return '待定'
    if m<0 or m>=1440:
        return '时限跨日，请重排'
    return f'{m//60:02}:{m%60:02}'


def kg(g):
    return f'{g/1000:.3f} kg' if g is not None else '待称'


def describe(load):
    if not load:
        return '未单算'
    if 'error' in load:
        return '核算中止 · '+load['error']
    if 'unknown' in load:
        return '待核 · '+ '、'.join(load['unknown'])+'，已知背重 '+kg(load['known_g'])
    msg=kg(load['峰值_g'])+' · '+load['峰值节点']
    if load['是否超限'] is not None:
        gap=load['自设上限_g']-load['峰值_g']
        msg+=('，超限 ' if gap<0 else '，余 ')+str(abs(gap))+' g'
    if load['容量缺口_ml']:
        msg+='，容器缺 '+str(load['容量缺口_ml'])+' mL'
    return msg


def margin(minutes):
    if minutes is None:
        return '待核'
    if minutes == 0:
        return '时间刚好够用'
    return ('还剩 ' if minutes > 0 else '还差 ') + str(abs(minutes)) + ' 分钟'


def turn_margin(minutes):
    if minutes is None:
        return '能否按时折返还需核实'
    if minutes == 0:
        return '刚好能按时折返'
    return ('预计能提前 ' if minutes > 0 else '预计要晚 ') + str(abs(minutes)) + ' 分钟折返'


def invalid_schedule(row):
    t=row['time']
    return (row['shoot']['extra'] or t['blocked'] or t['hold'] or t['limitsHit']
            or t['segmentMismatch'] or t['start'] is None or t['move'] is None)


def timeblocks(h, r, logs):
    t=r['time']
    if invalid_schedule(r):
        h={**h, 'exit':'请先按备用安排重新核对时间。', 'timeline':'重新安排出发、途中检查和报平安的时间，再决定是否出发。'}
    c=t['comp']
    normal=f"{clock(t['start'])} 出发，预计 {clock(t['arrive'])} 到终点，最迟须在 {clock(t['end'])} 到达。"
    if t['slack'] is not None:
        normal+=f"步行 {t['move']} 分钟，停留 {h['stop']} 分钟，另留 {h['reserve']} 分钟应急。全天{margin(t['slack'])}。"
    elif t['budget'] is not None:
        normal+=f"可用于步行的时间为 {t['budget']} 分钟。步行用时还不确定，暂时无法预计到达时间。"
    if t['roundtrip']:
        if t['turnSlack'] is None:
            normal+='往返各段的用时还需核实，无法确定最晚几点出发。'
        else:
            normal+=f"{turn_margin(t['turnSlack'])}。要同时按时折返和到达终点，最晚要在 {clock(t['effectiveLatest'])} 出发。"
    else:
        normal+='最晚出发时间为 '+clock(t['latest'])+'。'
    warn=t['blocked'] or t['hold'] or t['limitsHit'] or t['segmentMismatch']
    blocks=[table('这段路要走多远','里程km 爬升m 下降m 最高海拔m 路面 最大背重',[[h.get(k) for k in ('km','up','down','high','terrain')]+[kg(r['load'].get('峰值_g'))]]),
            text(normal,'时间试算','warn' if warn else 'note')]
    if t['roundtrip']:
        line='还缺回程用时或到达时限，无法确定最迟几点往回走。'
        if t['turn'] is not None:
            line=f"最迟 {clock(t['turn'])} 必须往回走。回程按步行 {h['returnMove']} 分钟、停留 {h['returnStop']} 分钟估算，另留 {h['reserve']} 分钟应急。"
            if t['turnArrival'] is not None:
                line=f"去程步行 {h['outboundMove']} 分钟，停留 {h['stop']-h['returnStop']} 分钟，预计 {clock(t['turnArrival'])} 能往回走。"+line
            else:
                line+='缺少去程用时，无法确定能否按时到达折返点。'
        blocks.append(text(line+' '+h.get('exit',''),'何时折返'))
        if t['turnSlack'] is not None and not t['segmentMismatch']:
            blocks.append(dict(kind='turnTrial',**{key:t[key] for key in ('start','turn','turnArrival','slack','arrive')}))
    elif h.get('exit'):
        blocks.append(text(h['exit'],'撤离条件'))
    if h.get('timeline'):
        blocks.append(text(h['timeline'],'沿路检查点' if t['effectiveSlack'] is not None else '沿路检查点待复核'))
    rows=[]
    for v in c['samples']+c['risks']:
        source=logs[v['idx']]
        verdict=v['reason']+'，排除' if 'reason' in v else '折算 '+str(v['minutes'])+' 分钟'
        rows.append(['下撤或未完成样本' if 'reason' in v else source.get('name','可比样本'),source.get('km'),source.get('up'),source.get('down'),source.get('load'),source.get('minutes'),verdict])
    if rows:
        blocks.append(table('哪些徒步记录可以参考','路线 里程km 爬升m 下降m 背重kg 步行用时（分钟） 判断',rows))
    flags=c['explain']+t['extra']
    if flags:
        blocks.append(text(' '.join(flags)))
    cases=[['原条件',f"预计 {clock(t['arrive'])} 抵达，全天{margin(t['slack'])}。"+(f"{turn_margin(t['turnSlack'])}。" if t['roundtrip'] else '')]]
    if 'alternate' in r:
        alt=r['alternate']
        cases.append([h['alternateTerrain'],'不沿用原路面成绩。'+('停止自动估时，改用备用安排。' if alt['move'] is None else '净走 '+str(alt['move'])+' 分钟，预计 '+clock(alt['arrive'])+' 到达。')])
    if t['slack'] is not None:
        delay=h.get('delay',30)
        diff=t['slack']-delay
        result='全天'+margin(diff)+'。'
        if t['roundtrip']:
            result+=turn_margin(None if t['turnSlack'] is None else t['turnSlack']-delay)+'，最晚折返时间不变。'
        if diff<0 or (t['effectiveSlack'] is not None and t['effectiveSlack']<delay):
            result+='请改走较短的路线或取消行程。'
        cases.append([f'晚出发 {delay} 分钟',result])
    if 'carry' in r:
        cases.append(['无法寄存',describe(r['carry'])+'。预计到达时间改为 '+clock(r['carryTime']['arrive'])+'。背重变化后要重新估算各段用时，超出上限就先调整计划。'])
    blocks.append(group('cases','条件变化时如何调整',cases))
    return blocks


def prepare(p,r,profile):
    sections=[]
    def add(title,nav,blocks,*links):
        for k in links:
            urls=p['sources'].get(k,[])
            if urls:
                blocks.append(group('links',k+'依据',urls))
        sections.append(dict(title=title,nav=nav,blocks=blocks))
    opts=r['options']
    days=p['days']
    budget=r['budget']
    hikes=[(d,row) for d,row in zip(days,r['days']) if 'time' in row]
    loads=[row['load'].get('峰值_g') for _,row in hikes]
    peak=max(loads) if loads and None not in loads else None
    mode='模拟资料' if r['simulated'] else '个人资料' if profile['gear'] or profile['log'] else '无个人资料'
    mode+=f" · 装备 {len(profile['gear'])} 条，履历 {len(profile['log'])} 条"
    flags=r['blocked']+r['issues']
    status='原计划暂缓' if r['blocked'] else '条件草案，仍有待核项' if flags else '已按当前资料排程，出发前复核'
    if r['simulated'] or r['replay']:
        status=('历史复测' if r['replay'] else '模拟演练')+' · '+status
    top=[text(mode+'。'+('本次仅作对比，不能用作当日放行依据。' if r['replay'] or r['simulated'] else '')+'未代订、联络或投保。')]
    if flags:
        top.append(text('　'.join(flags),'优先核对','warn'))
    if p['notes']:
        top.append(text(' '.join(p['notes']),'采用的条件'))
    top.append(table('每天去哪里','日期 路段或活动 过夜或返程',[[f"D{i} · {d['date'][5:]}",d['route'] or '待核',d['stay'] or '待核'] for i,d in enumerate(days,1)]))
    if p['checks']:
        top.append(group('checks','出发前确认',p['checks']))
    add('行程总览','总览',top)
    budget_details=budget_blocks(p,budget)
    if budget['knownGroupWithReserve'] is not None:
        budget_details.append(dict(kind='budgetTry',base=budget['knownGroupWithReserve'],
                                   people=budget['people'],currency=budget['currency'],
                                   cap=budget['cap'],complete=budget['complete']))
    add('全程预算与分摊','预算',budget_details,'预算')
    daily=[]
    for i,(d,o) in enumerate(zip(days,r['days']),1):
        name=f"D{i}　{d['date']}　{d['route']}"
        if o['shoot']['count']:
            name+=f"　·　可选拍照时间 {o['shoot']['minutes']} 分钟"
        daily.extend([text(d.get('details'),name),text('食宿　'+(d['stay'] or '待核')+'。'+(d['meals'] or '待核')+'\n退出　'+(d['fallback'] or '待核'),'','note')])
        if d.get('links'):
            daily.append(group('links','',d['links']))
        if len(days)>5 and i==(len(days)+1)//2:
            add('出发与抵达','去程',daily,'交通','许可')
            daily=[]
    if len(days)>5:
        add('在地活动与返程','返程',daily,'住宿')
    else:
        add('从出发到返程','逐日',daily,'交通','住宿','许可')
    for num,(d,row) in enumerate(hikes):
        name='D'+str(row['day'])+'　'+d['route']
        h={**d['hike'],**row.get('timing',{})}
        blocks=[text(d['fallback'],'若当天条件不满足','warn')]+timeblocks(h,row,profile['log'])
        shot=row['shoot']
        if shot['count']:
            caption=f"原定停留时间里已包含 {shot['minutes']-shot['extra']} 分钟拍照时间。"
            if shot['extra']:
                for leg in ('去程','途中','回程'):
                    minutes=sum(p['minutes'] for p in d['photos'] if p.get('access')!='关闭'
                                and not p.get('included') and p.get('leg','去程')==leg)
                    if minutes:
                        caption+=f"{leg}额外停留拍照{minutes}分钟。"
            if 'withoutPhotos' in row:
                base=row['withoutPhotos']
                caption+='取消额外的拍照安排后，预计 '+clock(base['arrive'])+' 到。'
                if base['roundtrip']:
                    caption+='最迟折返 '+clock(base['turn'])+'，'+turn_margin(base['turnSlack'])+'。'
            blocks.append(text(caption+'请保留休息和应急时间。','拍照要留多久'))
        if row.get('kit'):
            blocks.append(table('当天独立清单，按此替代通用清单','分区 品名 型号 件数 单重g',[[g['zone'],g['name'],g['brand']+' '+g['model'],g['qty'],g['grams']] for g in row['kit']]))
        add(name,'D'+str(row['day']),blocks,'路线')
    weather=[text(a,'','warn') for a in p['alerts']]
    if p['weather']:
        weather.append(table('天气与装备调整','日期 地点及海拔 温度 降水或雪 阵风及预警 应对',p['weather']))
    else:
        weather.append(text('未取得有效预报。核实管理部门预警、路线开放和现场天气后再决定。','','warn'))
    weather.append(text(p.get('weatherNote','提前 72 小时、24 小时及出发前复查。')+' 本页不会后台更新。'))
    add('天气、预警与备选安排','天气',weather,'天气')
    kit=[text(' '.join(p['gearNotes']) or '按实际分装称量。穿戴单列，寄存物品离开住宿点前取回。')]
    for zone in ('穿戴','背负','随行','寄存','不带'):
        if zone=='随行' and len(r['items'])>32 and len(kit)>1:
            add('分区装包与穿戴','穿戴',kit)
            kit=[]
        items=[a for a in r['items'] if a['zone']==zone]
        if items:
            kit.append(group('gear',zone,items))
    if p['missing']:
        kit.append(group('checks','待核对或补齐，未登记不等于没有',p['missing']))
    if not r['items']:
        kit.append(text('暂无可称重的装备清单。先核对关键保障用品，不按零重量规划。','','warn'))
    add('分区装包与缺件','装备',kit,'选购')
    table_rows=[]
    for d,o in zip(days,r['days']):
        load=o.get('load')
        if load:
            table_rows.append(['D'+str(o['day']),describe(load),kg(load.get('固定背重_g')),kg(load.get('穿戴不计入_g'))])
    supply=[]
    if table_rows:
        supply.append(table('背包核算','日期 峰值与节点 固定 穿戴另计',table_rows))
    for d,o in hikes:
        v=o['load']
        if '明细' in v:
            rows=[[q[k] for k in ('节点','食物_g','水_ml','燃料_g','背包重量_g')] for q in v['明细']]
            cap=v['可用容量_ml']
            supply.append(table('D'+str(o['day'])+f"　最高储水量 {v['最高储水量_ml']} mL，容器容量 "+(str(cap)+' mL' if cap is not None else '待核'),'节点 食品g 水mL 燃料g 总重g',rows))
    supply.append(text(p.get('supplyNote','每段实际需要量、能否补给和装包体积另核。'),'补给断点与备用量'))
    add('逐日负重与补给','补给',supply)
    for title,nav,blocks in field_sections(p,r):
        add(title,nav,blocks,*(['机位'] if nav=='机位' else []))
    emergency=p['emergency']
    sos=[text(emergency.get('紧急','请核实所在地报警、救援与医疗急救渠道。'),'遇险优先求助','warn')]
    for key,val in emergency.items():
        if key!='紧急':
            if '留守' in key and any(invalid_schedule(o) for _,o in hikes):
                sos.append(text('时限或行程条件变化，原联络时间表失效。请重新确认出发、折返、到达终点和超时求助的时间，发给留守人后再出发。遇险立即求助。',key,'warn'))
            else:
                sos.append(text(val,key))
    sos.append(group('fields','随身联络卡，填写后打印',['留守人及电话','同伴及电话','过夜点与电话','向导及电话','本地救援值守','报案电话与保单号']))
    add('求助、联络和保险','求助',sos,'应急','保险')
    title=p['origin']+('往返' if not p.get('returnTo') else '出发 · ')+p['destination']
    subtitle=p['start']+' 至 '+p['end']+'\n'+str(opts.get('mode','交通待核'))+'　'+str(opts.get('stay','住宿待核'))
    return dict(title=title,subtitle=subtitle,stamp='V6.0 · '+p['checked'],status=status,summary=(p['summary'] or '核查事项见下方。')+' '+budget['summary'],
                stats=[['行程',str(len(days))+' 天'],['徒步段',str(len(hikes))+' 天'],['徒步峰值',kg(peak)],['人均含机动金',budget['headline']]],
                sections=sections,key=sha256(repr(p).encode()).hexdigest())

