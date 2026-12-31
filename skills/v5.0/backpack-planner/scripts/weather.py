"""在公开位置取逐日模式预报或整理已保存的响应，不查询私人位置。"""
import argparse
from datetime import datetime, date, timedelta
import json
from pathlib import Path
import sys
from urllib.parse import urlencode
from urllib.request import urlopen

FIELDS=('temperature_2m_max','temperature_2m_min','weather_code','precipitation_sum',
        'snowfall_sum','wind_gusts_10m_max','sunrise','sunset')


def fetch(args):
    if args.snapshot:
        data=json.loads(args.snapshot.read_text(encoding='utf-8-sig'))
        data['replay']=True
        return data
    lat,lon=args.point
    if not (-90<=lat<=90 and -180<=lon<=180):
        raise ValueError('检查纬度、经度顺序')
    params=dict(latitude=lat,longitude=lon,daily=','.join(FIELDS),
                timezone=args.timezone,forecast_days=16,wind_speed_unit='kmh')
    if args.elevation is not None:
        if not -500<=args.elevation<=9000:
            raise ValueError('检查高度单位，应为米')
        params['elevation']=args.elevation
    uri='https://api.open-meteo.com/v1/forecast?'+urlencode(params)
    with urlopen(uri,timeout=18) as response:
        data=json.load(response)
    return dict(query=uri,time=datetime.now().astimezone().isoformat(timespec='minutes'),raw=data,replay=False)


def rows(data,name,first,end):
    daily=data['raw']['daily']
    height=data['raw'].get('elevation')
    if end<first:
        raise ValueError('请检查日期顺序')
    result=[]
    for delta in range((end-first).days+1):
        day=(first+timedelta(days=delta)).isoformat()
        label=name+(f' · {height:g} m' if height is not None else '')
        if day not in daily['time']:
            result.append([day,label,'无覆盖','无覆盖','预警另核','临行前重查'])
            continue
        i=daily['time'].index(day)
        hi,lo,code,precip,snow,gust=[daily[k][i] for k in FIELDS[:6]]
        def fmt(v,unit):
            return '待核' if v is None else f'{v:g}{unit}'
        advice=[]
        if None in (hi,lo,code,precip,snow,gust):
            advice.append('数据不完整，另核')
        if (snow or 0)>0 or (lo is not None and lo<=0 and (precip or 0)>0):
            advice.append('复核积雪及结冰，不套用干燥配速')
        if (precip or 0)>0:
            advice.append('核对防雨层')
        if code in (95,96,99):
            advice.append('雷暴信号，暂停暴露路段')
        result.append([day,label,fmt(lo,'')+'～'+fmt(hi,'℃'),fmt(precip,' mm')+'，雪 '+fmt(snow,' cm'),
                       fmt(gust,' km/h')+'，预警另核','。'.join(advice) or '复查现场和预警'])
    return result


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('label')
    cli.add_argument('start',type=date.fromisoformat)
    cli.add_argument('end',type=date.fromisoformat)
    options=cli.add_mutually_exclusive_group(required=True)
    options.add_argument('--point',nargs=2,type=float)
    options.add_argument('--snapshot',type=Path)
    cli.add_argument('--elevation',type=int)
    cli.add_argument('--timezone',default='Asia/Shanghai')
    cli.add_argument('--out',type=Path)
    a=cli.parse_args()
    data=fetch(a)
    selected=rows(data,a.label,a.start,a.end)
    if a.out:
        with a.out.open('x',encoding='utf8') as f:
            json.dump(data,f,ensure_ascii=False,indent=2)
    print(json.dumps(dict(weather=selected,time=data['time'],replay=data['replay'],
                          source=['Open-Meteo · CC BY 4.0',data['query']],
                          note='模型预报，不能据此推断步道开放、积雪深度或有无预警。'),
                     ensure_ascii=False,indent=2))


if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf8')
    try:
        main()
    except (OSError,ValueError,TypeError,KeyError,IndexError) as exc:
        sys.exit('天气未核实，请换气象来源并保留缺项。'+str(exc))

