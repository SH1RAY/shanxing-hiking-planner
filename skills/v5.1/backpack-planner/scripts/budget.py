"""按个人和全队两种计价方式核算旅程费用。"""
from decimal import Decimal, ROUND_HALF_UP, ROUND_CEILING
from math import isfinite
import re


def _number(value, field):
    if value is None:
        return None
    if type(value) not in (int, float) or not isfinite(value) or value < 0:
        raise ValueError(f'{field}应为非负金额，未知请填 null')
    return Decimal(str(value))


def _round(value):
    if value is None:
        return None
    return float(value.quantize(Decimal('.01'), rounding=ROUND_HALF_UP))


def _ready(total, people):
    # 与离线试算统一到分，准备金额向上取整以保证足额。
    cents = total.quantize(Decimal('.01'), rounding=ROUND_HALF_UP)
    return (cents / people).quantize(Decimal('.01'), rounding=ROUND_CEILING)


def _money(value, currency):
    if value is None:
        return '待询价'
    prefix = '¥' if currency == 'CNY' else currency + ' '
    return prefix + f'{value:,.2f}'.rstrip('0').rstrip('.')


def _legacy(costs):
    for row in costs:
        if not isinstance(row, list) or len(row) not in (2, 3):
            raise ValueError('cost 每行应为费用名、金额及可选口径')
        yield dict(name=row[0], unit=row[1], note=row[2] if len(row) == 3 else '人均估算')


def _line(row, people, currency):
    if not isinstance(row, dict) or not isinstance(row.get('name'), str) or not row['name'].strip():
        raise ValueError('每个费用项目都要有名称')
    name = row['name'].strip()
    if row.get('currency', currency) != currency:
        raise ValueError(f'{name}币种不同，请先按核实的汇率换算为{currency}并注明依据')
    scope = row.get('scope', 'person')
    qty = _number(row.get('qty', 1), name + '数量')
    if scope not in ('person', 'group') or not qty:
        raise ValueError(f'{name}须按 person 或 group 计费，数量应大于零')
    unit = _number(row.get('unit'), name + '单价')
    low = _number(row.get('low'), name + '最低单价')
    high = _number(row.get('high'), name + '最高单价')
    low = unit if low is None else low
    high = unit if high is None else high
    if unit is None and (low is not None or high is not None):
        raise ValueError(f'{name}有区间时需另列本次预算单价')
    if unit is not None and not low <= unit <= high:
        raise ValueError(f'{name}的估价应在最低价与最高价之间')
    multiplier = qty * (people if scope == 'person' else 1)
    group = [v * multiplier for v in (unit, low, high)] if unit is not None else None
    return dict(name=name, scope=scope, qty=float(qty), unit=_round(unit), low=_round(low), high=_round(high),
                note=str(row.get('note') or ''), group=_round(group[0]) if group else None,
                perPerson=_round(group[0]/people) if group else None), group


def calculate_budget(p):
    """所有计算先合并全队金额，最后分摊与舍入。"""
    config = p.get('budget', {})
    if not isinstance(config, dict):
        raise ValueError('budget 应是包含计价条件的对象')
    people = config.get('people', 1)
    if type(people) is not int or people < 1:
        raise ValueError('预算人数应为正整数')
    currency = config.get('currency', 'CNY')
    if not isinstance(currency, str) or not re.fullmatch('[A-Z]{3}', currency):
        raise ValueError('预算币种请填三位大写代码，例如 CNY')
    reserve = _number(config.get('reserve', p.get('reserve')), '人均机动金')
    cap = _number(config.get('cap'), '人均预算上限')
    raw = config.get('items', p.get('cost', []))
    if not isinstance(raw, list):
        raise ValueError('费用明细应为数组')
    records = raw if 'items' in config else _legacy(raw)
    days = len(p.get('days', []))
    known = []
    items = []
    unknown = []
    for row in records:
        line, amounts = _line(row, people, currency)
        items.append(line)
        if amounts is None:
            unknown.append(line['name'])
        else:
            known.append(amounts)
    total = low = high = per = daily = ready = all_ready = None
    if known:
        total, low, high = (sum(column) for column in zip(*known))
        per = total / people
        daily = per / days if days else None
        if reserve is not None:
            all_ready = total + reserve * people
            ready = _ready(all_ready, people)
    complete = bool(known) and not unknown
    margin = cap.quantize(Decimal(".01"), rounding=ROUND_HALF_UP) - ready if complete and cap is not None and ready is not None else None
    spread = None
    if known and high != low:
        spread = dict(low=_round(low/people), high=_round(high/people),
                      withReserveLow=_round(_ready(low + reserve*people, people)) if reserve is not None else None,
                      withReserveHigh=_round(_ready(high + reserve*people, people)) if reserve is not None else None)

    def money(value):
        return _money(_round(value), currency)

    headline = '待询价'
    if not known:
        summary = '行程费用待询价，暂无法合计。'
    else:
        prefix = '' if complete else '已知部分'
        headline = ('待定' if ready is None else ('' if complete else '至少 ') + money(ready))
        summary = f'{prefix}人均预计支出 {money(per)}'
        if ready is None:
            summary += '，机动金待定。'
        else:
            summary += f'，含机动金准备 {money(ready)}。'
        if people > 1:
            summary += f'{people} 人{prefix}合计{("准备 " + money(all_ready)) if ready is not None else ("支出 " + money(total))}。'
            if ready is not None and ready * people != all_ready:
                summary += '人均准备金额向上取整到分。'
    if unknown:
        summary += f'另有 {len(unknown)} 项待询价。'
    simulated = bool(config.get('simulated') or p.get('simulated') or p.get('replay'))
    if simulated:
        summary = '模拟预算。' + summary
    return dict(people=people, currency=currency, days=days, simulated=simulated,
                complete=complete, cap=_round(cap), reserve=_round(reserve), balance=_round(margin),
                perPerson=_round(per) if complete else None, group=_round(total) if complete else None,
                daily=_round(daily) if complete else None, withReserve=_round(ready) if complete else None,
                groupWithReserve=_round(all_ready) if complete else None,
                knownPerPerson=_round(per), knownGroup=_round(total), knownDaily=_round(daily),
                knownWithReserve=_round(ready), knownGroupWithReserve=_round(all_ready),
                range=spread, items=items, unknown=unknown, headline=headline, summary=summary)


def budget_blocks(p, result):
    """生成报告块，沿用手册表格和提示样式。"""
    b = result
    people, days = b['people'], b['days']
    currency = b['currency']

    def money(value):
        return _money(value, currency)

    prefix = '' if b['complete'] else '已知部分'
    heading = f'{people} 人 · {days} 天 · {currency}' if days else f'{people} 人 · {currency}'
    blocks = [dict(kind='note', title=heading, text=b['summary'])]
    if b['knownGroup'] is not None:
        reserve = b['reserve']
        rows = [['预计支出', money(b['knownPerPerson']), money(b['knownGroup'])],
                ['另留机动金', money(reserve) if reserve is not None else '待定',
                 money(reserve * people) if reserve is not None else '待定'],
                ['合计准备', money(b['knownWithReserve']) if reserve is not None else '待定',
                 money(b['knownGroupWithReserve']) if reserve is not None else '待定']]
        daily = f'，不含机动金，每人每天约 {money(b["knownDaily"])}' if days else ''
        blocks.append(dict(kind='table', title=prefix+'全程预算'+daily,
                           head=['口径', '每人', f'全队 {people} 人'], rows=rows))
    detail = []
    for row in b['items']:
        scope = '每人' if row['scope'] == 'person' else '全队'
        price = '待询价' if row['unit'] is None else f"{row['unit']:.2f}".rstrip('0').rstrip('.')
        calc = f"{scope} {price} × {row['qty']:g}"
        if row['low'] != row['high']:
            calc += f"\n单价 {row['low']:g}～{row['high']:g}"
        detail.append([row['name'], calc, money(row['group']), money(row['perPerson']), row['note'] or '待核'])
    if detail:
        blocks.append(dict(kind='table', title='费用明细 · '+currency, rows=detail,
                           head=['项目', '单价 × 数量', '全队小计', '分摊到每人', '依据或假设']))
    spread = b['range']
    if spread:
        note = f"{prefix}人均支出 {money(spread['low'])}～{money(spread['high'])}。"
        if spread['withReserveLow'] is not None:
            note += f"含机动金需备 {money(spread['withReserveLow'])}～{money(spread['withReserveHigh'])}。"
        blocks.append(dict(kind='text', title='各项分别取低价或高价', text=note))
    if b['unknown']:
        blocks.append(dict(kind='warn', title='先询价再锁定总额',
                           text='、'.join(b['unknown'])+' 未计入。补齐报价后重新分摊。'))
    cap, left = b['cap'], b['balance']
    if cap is not None:
        compare = f'人均可用 {money(cap)}，含机动金。'
        alarm = False
        if left is None:
            lower = b['knownWithReserve'] if b['knownWithReserve'] is not None else b['knownPerPerson']
            if lower is not None and lower > cap:
                compare += f'已知费用至少超出 {money(lower-cap)}。'
                alarm = True
            else:
                compare += '总额未定，不能判断预算是否足够。'
        elif left < 0:
            compare += f'预计超出 {money(-left)}。'
            alarm = True
        else:
            compare += f'预计还余 {money(left)}。'
            if spread and spread['withReserveHigh'] > cap:
                compare += f"按高价会超出 {money(spread['withReserveHigh']-cap)}。"
                alarm = True
        if alarm:
            compare += '先调整可选消费、出发日期或住宿方案，保留安全装备和应急资金。'
        blocks.append(dict(kind='warn' if alarm else 'text', title='与预算上限对照', text=compare))
    if p.get('costNote'):
        blocks.append(dict(kind='text', title='核价说明', text=p['costNote']))
    return blocks

