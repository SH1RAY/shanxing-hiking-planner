"""机位时间、图像来源、行前工具和新手提示。"""
from base64 import b64encode
import json
from pathlib import Path
from urllib.parse import urlsplit


def attach_pictures(plan, directory):
    root=Path(directory).resolve()
    folder=(root/'photos').resolve()
    for day in plan['days']:
        for spot in day.get('photos',[]):
            if not isinstance(spot,dict):
                raise ValueError('机位须逐项填写')
            spot.pop('embedded',None)
            if spot.get('access')=='关闭':
                continue
            if not spot.get('file'):
                continue
            name=spot['file']
            if not isinstance(name,str) or not name or any(x in name for x in '/\\:') or name in ('.','..'):
                raise ValueError('只用本次 photos 目录的文件名')
            path=(folder/name).resolve()
            if folder.parent!=root or path.parent!=folder:
                raise ValueError('不可读取机位目录以外的文件')
            if not path.is_file():
                spot['missing']=True
                continue
            if path.stat().st_size>12*1024*1024:
                raise ValueError('机位原图超过 12 MB，请改用来源方允许嵌入的小图')
            origin=spot.get('origin')
            if origin not in ('实拍参考','本人提供','生成示意'):
                raise ValueError('图片须区分实拍参考、本人提供或生成示意')
            if origin=='实拍参考':
                for key in ['author','license','url']:
                    if not spot.get(key):
                        raise ValueError('实拍图缺作者、许可或来源，改用已获权图片或构图示意')
                link=urlsplit(spot['url'])
                if link.scheme not in ['https','http'] or not link.hostname or link.username:
                    raise ValueError('请核对机位图片来源')
            data=path.read_bytes()
            if data.startswith(b'\xff\xd8\xff'):
                mime='image/jpeg'
            elif data.startswith(b'\x89PNG\r\n\x1a\n'):
                mime='image/png'
            elif data[:4]==b'RIFF' and data[8:12]==b'WEBP':
                mime='image/webp'
            else:
                raise ValueError('机位图片仅支持 JPEG、PNG 或 WebP')
            spot['embedded']='data:'+mime+';base64,'+b64encode(data).decode('ascii')


def shoot_plan(day):
    spots=day.get('photos',[])
    if not isinstance(spots,list):
        raise ValueError('photos 应为机位数组')
    usable=[]
    added=back=inside=back_inside=0
    for spot in spots:
        if spot.get('access')=='关闭':
            continue
        if not all(isinstance(spot.get(k),str) and spot[k].strip() for k in ('title','stand','face','light','frame','skip')):
            raise ValueError('机位需要标题、站位、朝向、光线、构图与取消条件')
        minutes=spot.get('minutes')
        if type(minutes) is not int or not 0<=minutes<=240:
            raise ValueError('每处拍摄时间须为 0–240 分钟')
        if spot.get('access','待核') not in ('已核','待核') or type(spot.get('included',False)) is not bool:
            raise ValueError('机位通行填已核、待核或关闭，included 用布尔值')
        leg=spot.get('leg','去程')
        if leg not in ('去程','回程','途中'):
            raise ValueError('机位 leg 用去程、回程或途中')
        if spot.get('included'):
            inside+=minutes
            if leg=='回程':
                back_inside+=minutes
        else:
            added+=minutes
            if leg=='回程':
                back+=minutes
        usable.append(spot)
    hike=day.get('hike')
    if hike and usable:
        hike=hike.copy()
        if type(hike.get('stop')) is int:
            if inside>hike['stop']:
                raise ValueError('已计拍照时间超过原有停留时间')
            hike['stop']+=added
        if type(hike.get('returnStop')) is int:
            if back_inside>hike['returnStop']:
                raise ValueError('已计回程拍照时间超过原有回程停留')
            if type(hike.get('stop')) is int and inside-back_inside>hike['stop']-added-hike['returnStop']:
                raise ValueError('已计去程拍照时间超过原有去程停留')
            hike['returnStop']+=back
    return hike,dict(count=len(usable),minutes=added+inside,extra=added,returnExtra=back)


def photography(plan,result):
    all_spots=[]
    for day,rec in zip(plan['days'],result['days']):
        for spot in day.get('photos',[]):
            if spot.get('access')=='关闭':
                continue
            if rec.get('time',{}).get('blocked') or rec.get('time',{}).get('hold') or rec.get('time',{}).get('limitsHit'):
                status='原段不执行'
            elif rec.get('time') and (result['blocked'] or plan.get('gates',{}).get('通行许可')!='已核'):
                status='暂缓 · 仅供构图'
            elif spot.get('access')!='已核':
                status='站位待核'
            else:
                status='按现场开放'
            all_spots.append(dict(spot,day=rec['day'],date=day['date'],status=status))
    if not all_spots:
        if any(day.get('photos') for day in plan['days']):
            return [dict(kind='warn',text='所列机位均已关闭，不安排拍摄。')]
        if p := next((row for row in result['days'] if row.get('time')),None):
            all_spots.append(dict(title='起点附近的环境照',day=p['day'],status='通用练习 · 站位待核',
                stand='仅在入口已确认可停留的平地练习，无需另走支线。',face='朝向前方可见的开阔景物，避免拍到陌生人正脸。',
                frame='用手机 1× 横拍，选择一处前景，主体放在九宫格交点。',light='在现有日光下观察，无需等光。',
                minutes=0,included=True,skip='没有核实安全站位或没有停留时间就跳过。'))
        else:
            return []
    blocks=[dict(kind='note',text='只在允许停留的安全处拍摄。图示用于构图，不能证明现场开放或精确站位。先给行人让路。赶车、遇到风雪或快到最晚折返时间时，就放弃拍照。'+plan.get('photoNote',''))]
    for i,sp in enumerate(all_spots,1):
        blocks.append(dict(kind='photo',item=sp,index=i))
    return blocks


def field_sections(p,r):
    guide=json.loads((Path(__file__).resolve().parent.parent/'references'/'beginner-cn.json').read_text(encoding='utf-8-sig'))
    cn=p.get('region','CN')=='CN'
    opt=r['options']
    apps=p.get('apps')
    if apps is None:
        apps=guide['apps'] if cn else []
    tips=list(guide['tips'])
    contexts=p.get('conditions',[])
    if '高海拔' in contexts or any((d.get('hike') or {}).get('high',0) and d['hike']['high']>=2500 for d in p['days']):
        tips+=guide.get('highland',[])
    if '冰雪' in contexts or any((d.get('hike') or {}).get('terrain')=='冰雪' for d in p['days']):
        tips+=guide.get('winter',[])
    tips+=p.get('tips',[])
    if not cn:
        tips=p.get('tips',[])
    if opt.get('tipsMode')=='精简':
        tips=[t for t in tips if t not in guide['tips']]
    sections=[]
    shots=photography(p,r)
    if shots:
        sections.append(('拍摄机位与取景参考','机位',shots))
    blocks=[dict(kind='note',title='先装导航和天气工具',text='提前在有网络处登录和下载资料。把路线、应急号码和车次另存为可离线查看的文件。保留纸质备份，出发前给同伴一份。')]
    if apps:
        blocks.extend([dict(kind='application',item=a,index=i) for i,a in enumerate(apps,1)])
        blocks.append(dict(kind='text',text='资料核对日 '+str(p.get('appsChecked') or (p['checked'] if p.get('apps') else guide['checked']))+'。应用版本、地区、权限和付费功能会变化，安装前核实。'))
    else:
        blocks.append(dict(kind='warn',text='所在地可用的离线地图、气象预警及救援渠道待核。'))
    blocks.append(dict(kind='checks',title='出发前做一次断网演练',items=[
        '下载覆盖入口、全程和退出点的地图，确认轨迹与允许步道一致。',
        '开启飞行模式并关 Wi-Fi，重开地图，放大分岔口，确认底图、轨迹和定位可用。',
        '恢复通信，核对定位与通知权限，测试和同伴共享位置。保存纸图和留守人电话。']))
    sections.append(('户外 App 与离线准备','App',blocks))
    if tips:
        tipblocks=[]
        if p.get('firstSteps'):
            tipblocks.append(dict(kind='warn',text=p['firstSteps'],title='这趟最先做什么'))
        tipblocks.append(dict(kind='practice',items=tips))
        tipblocks.append(dict(kind='text',text='新手先记住三件事。全队按最慢的人走，遇到封闭立即放弃，遇险尽早求助。勾选表示已读并准备，不代替现场判断。'))
        sections.append(('第一次走这条线','新手',tipblocks))
    return sections

