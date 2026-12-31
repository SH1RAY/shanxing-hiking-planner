"""按事件顺序计算背包重量。重量用克，水量用毫升，1 毫升水按约 1 克计。"""

import json
from pathlib import Path
import sys


FIXED = ("base_g", "shared_g", "camera_g")
STOCK = ("food_g", "water_ml", "fuel_g")


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"JSON 字段重复，无法核算：{key}")
        result[key] = value
    return result


def check_fields(obj, path, required, optional=()):
    if not isinstance(obj, dict):
        raise ValueError(f"{path} 必须是 JSON 对象")
    for key in obj:
        if key not in required + optional:
            raise ValueError(f"{path} 含未知字段 {key}")
    for key in required:
        if key not in obj:
            raise ValueError(f"{path} 缺少字段 {key}")


def integer(value, path, signed=False):
    if type(value) is not int or (not signed and value < 0):
        kind = "整数" if signed else "非负整数"
        raise ValueError(f"{path} 必须是{kind}")
    return value


def calculate(data):
    check_fields(data, "输入", FIXED + ("start",), ("worn_g", "limit_g", "capacity_ml", "events"))
    capacity = integer(data["capacity_ml"], "capacity_ml") if "capacity_ml" in data else None
    fixed = sum(integer(data[k], k) for k in FIXED)
    worn = integer(data.get("worn_g", 0), "worn_g")
    limit = integer(data["limit_g"], "limit_g") if "limit_g" in data else None
    check_fields(data["start"], "start", STOCK)
    stock = {k: integer(data["start"][k], f"start.{k}") for k in STOCK}
    events = data.get("events", [])
    if not isinstance(events, list):
        raise ValueError("events 必须是数组")

    rows = []

    def record(name):
        weight = fixed + sum(stock.values())
        rows.append({
            "节点": name, "食物_g": stock["food_g"], "水_ml": stock["water_ml"],
            "燃料_g": stock["fuel_g"], "背包重量_g": weight,
            "是否超限": None if limit is None else weight > limit,
        })

    record("出发")
    for index, event in enumerate(events):
        path = f"events[{index}]"
        check_fields(event, path, ("name",), STOCK)
        name = event["name"]
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"{path}.name 必须是非空字符串")
        delta = {k: integer(event.get(k, 0), f"{path}.{k}", signed=True) for k in STOCK}
        if min(delta.values()) < 0 < max(delta.values()):
            raise ValueError(f"{path} 同时含消耗和补给，请按实际顺序拆开，以便计算峰值")
        for key, change in delta.items():
            stock[key] += change
            if stock[key] < 0:
                raise ValueError(f"{path}（{name}）后 {key} 库存为负，差 {-stock[key]}")
        record(name.strip())

    peak = max(rows, key=lambda row: row["背包重量_g"])
    weight = peak["背包重量_g"]
    water = max(rows, key=lambda row: row["水_ml"])
    return {
        "最高储水量_ml": water["水_ml"], "储水峰值节点": water["节点"], "可用容量_ml": capacity,
        "容量缺口_ml": None if capacity is None else max(0, water["水_ml"] - capacity),
        "固定背重_g": fixed, "穿戴不计入_g": worn, "自设上限_g": limit,
        "峰值_g": weight, "峰值节点": peak["节点"], "是否超限": peak["是否超限"],
        "超出上限_g": None if limit is None else max(0, weight - limit),
        "明细": rows,
    }


def main(args):
    try:
        if len(args) != 1:
            raise ValueError("用法：python loadbook.py <JSON文件>")
        source = Path(args[0]).read_text(encoding="utf-8-sig")
        data = json.loads(source, object_pairs_hook=unique_fields)
        result = calculate(data)
    except (OSError, ValueError, RecursionError) as exc:
        print(json.dumps({"错误": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.exit(main(sys.argv[1:]))
