"""在隔离目录回放同一套虚构档案，绝不写入个人资料。"""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import sys
import subprocess
import os


here=Path(__file__).resolve().parent
def read(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))
def write(p,data):
    p.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')


def test(skill,base,work):
    env=dict(os.environ,HOME=str(work),USERPROFILE=str(work),PYTHONDONTWRITEBYTECODE='1',PYTHONUTF8='1')
    def cli(*args, script="journey.py",error=False):
        proc=subprocess.run([sys.executable,'-B',str(skill/'scripts'/script),*map(str,args)],env=env,encoding='utf-8',capture_output=True)
        if error:
            if proc.returncode==0:
                raise AssertionError('本应拒绝的操作已执行')
            return proc.stderr
        if proc.returncode!=0:
            raise RuntimeError(proc.stderr)
        return json.loads(proc.stdout)
    passed=[]
    def ok(title,actual,expected):
        if actual!=expected:
            raise AssertionError(f"{title} 预计 {expected}，实际 {actual}")
        passed.append(dict(check=title,result=actual))
    def build(case,f,profile,replay=True):
        result=work/case
        settings=['--profile',profile] if profile else []
        resp=cli("build",f,'--out',result,*settings,*(['--replay'] if replay else []))
        return read(result/'check.json'),(result/'plan.html').read_text('utf8'),resp
    yb=base/'rain.json'
    profile=base/'sample.json'
    got=cli('start','上海','雨崩','2027-01-04/7','--profile',profile,'--out',work/'new.json')
    ok('浏览器导出装备和履历条数',[len(got['gear']),len(got['log']),got['simulated']],[55,3,True])
    ok('自然日和结束日',[len(read(work/'new.json')['days']),read(work/'new.json')['end']],[7,'2027-01-10'])
    equivalent=read(profile)
    equivalent['gear'][0]['uid']='another-browser-id'
    write(work/'same-data.json',equivalent)
    cli('start','上海','雨崩','2027-01-04/7','--profile',work/'same-data.json','--out',work/'match.json')
    ok('相同资料二次导出忽略随机编号',read(work/'new.json')['profile']==read(work/'match.json')['profile'],True)
    data,html,status=build('yb',yb,profile)
    d=data['days'][4]
    ok('固定、穿戴、背包峰值与储水量',[d['load'][k] for k in ('固定背重_g','穿戴不计入_g','峰值_g','最高储水量_ml')],[5568,2164,8268,2000])
    ok('三次称重',[i['背包重量_g'] for i in d['load']['明细']],[8268,7178,6318])
    ok('干燥时净走、到达、余量及折返（分钟）',[d['time'][k] for k in ('move','arrive','slack','turn')],[330,940,20,770])
    ok('有效履历与排除记录',[len(d['time']['comp'][k]) for k in ('samples','risks')],[2,1])
    ok('无法寄存时的峰值与超重',[d['carry'][k] for k in ('峰值_g','超出上限_g')],[9694,694])
    ok('冰雪不推算正常配速',[d['alternate'][k] for k in ('move','arrive','turn')],[None,None,None])
    ok('完整网页及天气停行标识',all(x in html for x in ['暂缓','12:50','15:40','8.268','5,719','9.694','17:15','1500','神瀑','急救']),True)
    ok('不包含完整履历备注','所有山名与成绩均为虚构' in html,False)
    test,html,status=build('single',base/'day.json',base/'hiker.json')
    a=test['days'][0]['time']
    ok('首末班约束、最迟折返与机动缺口',[a[k] for k in ('start','end','budget','move','slack','turn','blocked')],[540,930,280,288,-8,690,True])
    ok('未知穿戴和费用不显示零',[test['days'][0]['load']['穿戴不计入_g'],'已知 ¥0' in html],[None,False])
    ok('目的地隔离','雨崩' in html,False)
    changed=read(yb)
    changed['days'][4]['hike']['start']='09:40'
    write(work/'late.json',changed)
    t=build('late',work/'late.json',profile)[0]['days'][4]['time']
    ok('起步晚半小时的机动与折返',[t['slack'],t['turn'],t['blocked']],[-10,770,True])
    changed=read(yb)
    changed['gear']['背负'].append(13)
    write(work/'bad.json',changed)
    ok('同一实物不重复入包','重复' in cli('build',work/'bad.json','--profile',profile,'--out',work/'bad',error=True),True)
    cli('start','甲','乙','2027-05-01/2027-05-03','--out',work/'empty.json')
    empty=build('empty',work/'empty.json',None,False)
    ok('空档案不借用演示数据',[len(empty[0]['items']),'雨崩' in empty[1],len(empty[0]['days'])],[0,False,3])
    ok('拒绝模拟写入隔离的默认库','模拟' in cli('import','--combined',profile,script="personal.py",error=True),True)
    clean={'gear':[dict(type='pack',model='Alpha 25L',name='轻量包',qty=1,grams=880,role='base')],'log':[dict(name='白云山',outcome='仅记山名')],'preferences':{'limit_g':6400}}
    write(work/'clean.json',clean)
    cli('import','--combined',work/'clean.json',script='personal.py')
    inp=cli('start','甲','乙','2027-05-01','--out',work/'personal.json')
    ok('隔离环境内首次导入后，不传文件自动取数',[inp['gear']['1']['grams'],inp['log'][0]['name'],inp['preferences']['limit_g']],[880,'白云山',6400])
    original=cli('show',script='personal.py')
    build('personal',work/'personal.json',None,False)
    ok('规划不回写个人库',cli('show',script='personal.py')==original,True)
    clean['gear'][0]['grams']=910
    write(work/'clean.json',clean)
    cli('import','--combined',work/'clean.json',script='personal.py')
    ok('换库后拒绝错位编号','个人资料发生变化' in cli('build',work/'personal.json','--out',work/'misplaced',error=True),True)
    a=cli('公开点高处','2027-01-08','2027-01-08','--snapshot',base/'peak.json',script='weather.py')
    ok('高点天气快照可辨识',[a['replay'],a['weather'][0][2]],[True,'-4.5～1.4℃'])
    w=cli('高处','2027-07-08','2027-07-08','--snapshot',base/'peak.json',script='weather.py')
    ok('预报期外保留缺项',w['weather'][0][2],'无覆盖')
    state=read(yb)
    state['days'][4]['hike']['returnMove']=0
    write(work/'zero.json',state)
    no_turn=build('zero',work/'zero.json',profile)[0]
    ok('缺少有效回程时间时不给折返时刻',no_turn['days'][4]['time']['turn'],None)
    state=read(yb)
    state['days'][4].update(stock={'water_ml':1000})
    state['gear']['寄存'].append(dict(name='寄存水',model='1.4 L',role='water',source='本次提供',grams=1400))
    state['days'][4]['events']=[]
    write(work/'more.json',state)
    heavier=build('more',work/'more.json',profile)[0]['days'][4]
    ok('补水覆盖后仍计入取回的寄存水',[heavier['load']['最高储水量_ml'],heavier['carry']['最高储水量_ml']],[1000,2400])
    state=read(yb)
    state['gear']['穿戴'].append(dict(name='外套',model='待称',source='本次提供',grams=None))
    state['days'][4].update(stock={'water_ml':3000},events=[dict(name='午餐',water_ml=-3200)])
    write(work/'short.json',state)
    warn=build('short',work/'short.json',profile)[0]['days'][4]['load']
    ok('穿戴未称仍提示超重、过容和断水',[warn['超出上限_g'],warn['容量缺口_ml'],'200' in warn['error']],[268,500,True])
    state=read(yb)
    state['days'][4]['hike'].update(limit=None,depart='21:30',transfer=30)
    write(work/'limit.json',state)
    absent=build('limit',work/'limit.json',profile)[0]
    ok('只给末班车不冒充步道硬时限',absent['days'][4]['time']['turn'],None)
    import shutil
    shutil.copytree(base/'photos',work/'photos')
    original=base/'demo.json'
    a,html,_=build('illustrated',original,profile)
    b=a['budget']
    ok('预计、日均、含机动金与区间',[b['perPerson'],b['daily'],b['withReserve'],b['range']['low'],b['range']['high']],[5719,817,6719,4739,6939])
    day=a['days'][4]
    ok('原有拍摄不重复占用时限',[day['time']['slack'],day['time']['turn'],day['shoot']['minutes'],day['shoot']['extra']],[20,770,5,0])
    ok('三幅离线实拍、三个工具与十六条新手提示',[html.count('data:image/jpeg;base64,'),html.count('class="app-guide"'),html.count('class="learn-item"')],[3,3,16])
    state=read(original)
    state['days'][4]['photos'][1].update(minutes=25,leg='回程',included=False)
    write(work/'shots.json',state)
    a,html,_=build('late-shot',work/'shots.json',profile)
    d=a['days'][4]
    ok('回程额外停留拍照25分钟后，时间不够，改用备用方案',[d['time']['slack'],d['time']['turn'],d['withoutPhotos']['slack'],d['time']['blocked']],[-5,745,20,True])
    ok('同步废止旧检查点、折返预案及留守人约定',[x in html for x in ['计划 12:45 开始往回走','最迟 12:20 就要往回走','计划 12:45 往回走时报告位置','原联络时间表失效']],[False,False,False,True])
    state=read(original)
    state['days'][4]['photos'][0]['minutes']=40
    write(work/'over.json',state)
    ok('不能拿回程停留抵扣去程拍摄','去程拍照' in cli('build',work/'over.json','--profile',profile,'--out',work/'over',error=True),True)
    state=read(original)
    state['days'][3]['photos'][0]['file']='../p23.jpg'
    write(work/'path.json',state)
    ok('拒绝机位目录外文件','photos' in cli('build',work/'path.json','--profile',profile,'--out',work/'path',error=True),True)
    state=read(original)
    state['days'][3]['photos'][0]['access']='关闭'
    state['days'][4]['photos'][1]['file']='missing.jpg'
    state['budget']=dict(people=2,reserve=1000,items=[dict(name='车票',scope='person',unit=100,qty=2),dict(name='合住',unit=300,scope='group')])
    write(work/'pair.json',state)
    a,h,_=build('pair',work/'pair.json',profile)
    ok('缺图仍有示意，关闭不入表',[h.count('data:image/jpeg;base64,'),'下村屋顶与山谷' in h,'示意' in h,a['days'][3]['shoot']['count']],[1,False,True,0])
    ok('两人分摊，团队住宿只算一次',[a['budget'][k] for k in ['group','perPerson','groupWithReserve']],[700,350,2700])
    state['budget']['items'].append(dict(name='向导服务',unit=None,scope='group'))
    write(work/'maybe.json',state)
    b=build('maybe',work/'maybe.json',profile)[0]['budget']
    ok('未报价不充零或给完整总额',[b['complete'],b['groupWithReserve'],b['knownGroupWithReserve'],b['unknown']],[False,None,2700,['向导服务']])
    state['budget']=dict(people=3,reserve=0,cap=33.33,items=[dict(name='整车',unit=100,scope='group')])
    write(work/'split.json',state)
    a,h,_=build('split',work/'split.json',profile)
    ok('三人不能整除时按分向上备款',[a['budget']['withReserve'],a['budget']['balance'],'预计超出 ¥0.01' in h],[33.34,-0.01,True])
    # 对比终点与折返点。清空文案和旧联络表，让用时本身决定能否通过。
    def segment(tag, minutes=0, leg='回程', **changes):
        state=read(original)
        trip=state['days'][4]
        trip['hike'].update(timeline='',exit='')
        trip['hike'].update(changes)
        if minutes:
            trip['photos'][1].update(minutes=minutes,leg=leg,included=False)
        state['emergency']={}
        state['gates']=dict.fromkeys(state['gates'],'已核')
        path=work/(tag+'.json')
        write(path,state)
        check,page,_=build(tag,path,profile)
        return check['days'][4]['time'],page,check

    t,page,a=segment('early',25,start='09:05')
    ok('提前5分钟出发仍不能按时折返，停用原计划',
       [t['slack'],t['blocked'],bool(a['blocked'])],[0,True,True])
    ok('核对预计折返时间、最晚折返时间、还剩多久和最晚出发时间',
       [t[k] for k in ('turnArrival','turn','turnSlack','effectiveSlack','effectiveLatest')],
       [760,745,-15,-15,530])
    ok('报告写明回程额外停留拍照25分钟后，为什么会晚15分钟',
       page.count('回程额外停留拍照25分钟')>=2 and all(x in page for x in ('12:40','12:25','预计要晚 15 分钟折返')),True)
    t,_,_=segment('normal')
    ok('原计划要按更早的折返要求倒推出发时间',
       [t[k] for k in ('slack','turnSlack','effectiveLatest','effectiveSlack','blocked')],
       [20,5,555,5,False])
    t,_,_=segment('edge',5)
    ok('刚好能按时折返，预留的应急时间没有减少',
       [t['turnSlack'],t['effectiveSlack'],t['blocked']],[0,0,False])
    t,photo_page,_=segment('outbound',6,'去程')
    assert '去程额外停留拍照6分钟' in photo_page
    ok('去程额外停留拍照6分钟，全天时间够，但无法按时折返',
       [t['slack'],t['turnArrival'],t['turn'],t['turnSlack'],t['blocked']],[14,771,770,-1,True])
    t,_,_=segment('shuttle',arrive='08:55',approach=25)
    ok('接驳车到站后还要做准备，按实际出发时间重新判断能否按时折返',
       [t['start'],t['slack'],t['turnSlack'],t['blocked']],[560,10,-5,True])
    t,_,a=segment('unknown',outboundMove=None)
    ok('去程用时未知时，只列最晚折返时间，不用回程用时猜到达时间',
       [t['turn'],t['turnArrival'],t['effectiveLatest'],t['effectiveSlack'],bool(a['issues'])],
       [770,None,None,None,True])
    t,_,a=segment('snow',terrain='冰雪')
    ok('冰雪场景撤销原配速及去程判定',
       [t['move'],t['turnArrival'],t['effectiveLatest'],bool(a['blocked'])],[None,None,None,True])
    t,_,_=segment('short-outbound',outboundMove=150,returnMove=165)
    ok('到终点的时间要求更严时，按它倒推最晚出发时间',
       [t['slack'],t['turnSlack'],t['effectiveLatest'],t['effectiveSlack']],[20,35,570,20])
    return passed

if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf8')
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('skill',type=Path,nargs='?',default=Path.home()/'.codex/skills/backpack-planner')
    cli.add_argument('--save',type=Path)
    a=cli.parse_args()
    with TemporaryDirectory() as d:
        tests=test(a.skill.resolve(),here/'fixtures',Path(d))
    result={'passed':len(tests),'checks':tests}
    if a.save:
        write(a.save,result)
    print('核验通过',len(tests))
    for t in tests:
        print('✓',t['check'],t['result'])

