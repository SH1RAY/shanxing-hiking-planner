"""山行的本机个人资料。只在明确导入时创建或改写个人文件。"""
import argparse
import csv
from datetime import date, datetime, timedelta, timezone
from io import StringIO
import json
import math
from pathlib import Path
import re
import sys
from tempfile import NamedTemporaryFile
from urllib.parse import urlsplit

DEFAULT = Path.home() / ".codex/data/backpack-planner/profile.json"
CATALOG = Path(__file__).resolve().parents[1] / "references/catalog.json"
TYPES = {key: row for row in json.loads(CATALOG.read_text(encoding="utf-8-sig"))
         for key in (row["id"], row["title"])}
ROLES = dict(base="个人固定", shared="公装实背", camera="摄影器材", worn="身穿另计",
             food="食品净重", water="水量 mL", fuel="燃料净重")
COLUMNS = {
    "gear": dict(zip("type name brand model grams qty role bundle url".split(),
                     "品类,物品名称,品牌,型号或规格,单件克重或水量ml,数量,归属,整帐含配件,链接".split(","))),
    "log": dict(zip("name route date km up down high load minutes terrain effort outcome day notes".split(),
                    "山名,线路或路段,日期,里程km,累计上升m,累计下降m,最高海拔m,背重kg,净行走分钟,地形,体感,完成情况,第几天,备注".split(","))),
}
BOUNDS = dict(km=(0, 1000), up=(0, 100000), down=(0, 100000), high=(-500, 9000),
              load=(0, 500), minutes=(1, 1439), day=(1, 9999))
CHOICES = dict(terrain="普通山径 石阶栈道 碎石陡坡 林地泥路 沙地 冰雪 其他".split(),
               effort="轻松 适中 吃力 力竭".split(), outcome="完成 提前下撤 未完成 仅记山名".split())


def text(v):
    if v is None:
        return ""
    if not isinstance(v, str):
        raise ValueError("文字字段不能含其他数据类型")
    return v.strip()


def number(v, lo, hi, integer=False):
    if v is None or v == "":
        return None
    if isinstance(v, bool) or not isinstance(v, (int, float, str)):
        raise ValueError("数字格式错误")
    try:
        n = float(v)
    except (ValueError, OverflowError):
        raise ValueError("数字格式错误") from None
    if not math.isfinite(n) or not lo <= n <= hi or (integer and not n.is_integer()):
        raise ValueError(f"应在 {lo} 到 {hi} 之间" + ("且为整数" if integer else ""))
    return int(n) if n.is_integer() else n


def gear(row):
    item = TYPES.get(text(row.get("type")))
    if not item:
        raise ValueError("请使用手册提供的品类或 other")
    name = text(row.get("name")) or item["title"]
    model, brand = text(row.get("model")), text(row.get("brand"))
    if not model or len(model) > 140 or len(brand) > 48 or len(name) > 70:
        raise ValueError("请填写型号或规格并核对名称长度")
    role = text(row.get("role")) or item["role"]
    role = next((k for k, v in ROLES.items() if v == role), role)
    if role not in ROLES or (role != item["role"] and {role, item["role"]} & {"food", "water", "fuel"}):
        raise ValueError("装备归属有误，水、食品和燃料不能改为其他归属")
    url = text(row.get("url"))
    if url:
        u = urlsplit(url)
        if u.scheme != "https" or not u.hostname or u.username is not None or re.search(r"[\s\\]", url):
            raise ValueError("链接应为不含凭据的 HTTPS 网址")
    bundle = row.get("bundle", False)
    if bundle not in (False, True, 0, 1, None, "", "否", "是", "0", "1", "false", "true"):
        raise ValueError("整帐含配件请填是或否")
    return dict(type=item["id"], name=name, brand=brand, model=model, role=role, url=url,
                grams=number(row.get("grams"), 0, 1000000), qty=number(row.get("qty"), 1, 999, True) or 1,
                bundle=item["id"] == "tent" and bundle in (True, 1, "1", "是", "true"))


def hike(row):
    r = {}
    for k in COLUMNS["log"]:
        v = row.get(k)
        if k in BOUNDS:
            r[k] = number(v, *BOUNDS[k], integer=k in ("day", "minutes"))
        else:
            r[k] = text(v)
            if k in CHOICES and r[k] and r[k] not in CHOICES[k]:
                raise ValueError(f"{COLUMNS['log'][k]}取值不在手册范围内")
    if not r["name"]:
        raise ValueError("缺山名")
    if r["date"]:
        if not re.fullmatch(r"\d{4}[-/]\d{1,2}[-/]\d{1,2}", r["date"]):
            raise ValueError("日期请用 YYYY-MM-DD")
        day = date(*map(int, re.split(r"[-/]", r["date"])))
        if day > datetime.now(timezone(timedelta(hours=8))).date():
            raise ValueError("实走日期晚于今天")
        r["date"] = day.isoformat()
    if not r["outcome"]:
        if any(r[k] is not None for k in ("km", "up", "down", "load", "minutes")):
            raise ValueError("有行走数据时请标明完成情况")
        r["outcome"] = "仅记山名"
    return r


def normalize(raw):
    if not isinstance(raw, dict) or not set(raw) & {"gear", "log", "preferences"}:
        raise ValueError("合并资料需包含 gear、log 或 preferences")
    if raw.keys() - {"gear", "log", "preferences", "simulated"}:
        raise ValueError("合并文件包含未知字段，其他个人偏好请放入 preferences")
    prefs = raw.get("preferences", {})
    simulated = raw.get("simulated", False)
    if not isinstance(prefs, dict) or type(simulated) is not bool:
        raise ValueError("preferences 需为对象，simulated 需为布尔值")
    for k in ("limit_g", "capacity_ml", "maxKm", "maxUp", "maxMove"):
        if k in prefs:
            prefs[k] = number(prefs[k], 0, 1000000, k in ("limit_g", "capacity_ml", "maxMove"))
    for k in ("mode", "stay"):
        if k in prefs:
            prefs[k] = text(prefs[k])
    out = dict(gear=[], log=[], preferences=prefs, simulated=simulated)
    for section, convert in (("gear", gear), ("log", hike)):
        rows = raw.get(section, [])
        if not isinstance(rows, list):
            raise ValueError(f"{section} 需为记录数组")
        for i, row in enumerate(rows, 1):
            try:
                if not isinstance(row, dict):
                    raise ValueError("需为记录对象")
                parsed = convert(row)
                for k in ("uid", "zone"):
                    if k in row:
                        parsed[k] = text(row[k])
                if row.get("simulated") or re.search(r"模拟|虚构|演示数据|测试数据|仅作重量演算|3C 合规样品",
                                                    " ".join(str(v) for v in parsed.values())):
                    out["simulated"] = True
                out[section].append(parsed)
            except ValueError as exc:
                raise ValueError(f"{section} 第 {i} 行有误，{exc}") from exc
    return out


def read_json(path):
    def unique(pairs):
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ValueError("JSON 有重复字段")
        return result
    def finite(v):
        if not math.isfinite(float(v)):
            raise ValueError("资料中不能含无穷大或无效数字")
        return float(v)
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique,
                      parse_float=finite, parse_constant=finite)


def read_profile(path=None):
    file = Path(path).expanduser() if path is not None else DEFAULT
    try:
        profile = normalize(read_json(file))
        if profile["simulated"] and file.resolve() == DEFAULT.resolve():
            raise ValueError("默认个人库疑含模拟数据，已暂停使用")
        return profile
    except FileNotFoundError as exc:
        if path is None:
            return normalize({"gear": []})
        raise ValueError(f"找不到资料文件 {file}") from exc
    except (OSError, ValueError) as exc:
        raise ValueError(f"无法读取资料 {file}，{exc}") from exc


def read_rows(path, section):
    if path.suffix.lower() == ".json":
        return read_json(path)
    schema = COLUMNS[section]
    lines = csv.reader(StringIO(path.read_text(encoding="utf-8-sig")), strict=True)
    if next(lines, []) != list(schema.values()):
        raise ValueError(f"请使用 {section} 对应的 UTF-8 手册模板")
    rows = []
    for line in lines:
        if len(line) > len(schema):
            raise ValueError(f"CSV 第 {lines.line_num} 行列数超出模板")
        cells = [re.sub(r"^'(?=[=+@'\-\t\r])", "", s.strip()) for s in line]
        if not any(cells) or section == "gear" and not any(cells[1:6] + cells[7:]):
            continue
        rows.append(dict(zip(schema, cells)))
    return rows


def write_profile(path, profile):
    if profile["simulated"] and path.resolve() == DEFAULT.resolve():
        raise ValueError("模拟资料只能放入独立测试库，不能写入默认个人库")
    payload = json.dumps(profile, ensure_ascii=False, indent=2, allow_nan=False).encode("utf-8")
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        pending = Path(tmp.name)
        tmp.write(payload)
    try:
        if path.exists():
            with NamedTemporaryFile(dir=path.parent, prefix=path.stem + ".bak-", suffix=".json", delete=False) as backup:
                backup.write(path.read_bytes())
                print(f"原库备份 {backup.name}", file=sys.stderr)
        pending.replace(path)
    finally:
        pending.unlink(missing_ok=True)


def update(args, profile):
    files = {k: getattr(args, k) for k in ("gear", "log", "preferences") if getattr(args, k)}
    if args.combined and files or not args.combined and not files:
        raise ValueError("请选择 --combined 或指定 --gear、--log、--preferences")
    raw = read_json(args.combined) if args.combined else {
        k: read_rows(p, k) if k in COLUMNS else read_json(p) for k, p in files.items()}
    patch = normalize(raw)
    if not (patch["gear"] or patch["log"] or patch["preferences"]):
        raise ValueError("没有可导入记录，原资料不变")
    if set(raw) == {"preferences"}:
        patch["simulated"] = profile["simulated"]
    if profile["simulated"] != patch["simulated"] and any(profile[k] for k in ("gear", "log", "preferences")):
        raise ValueError("请将模拟数据和实际记录分别保存，测试资料显式标 simulated 为 true")
    return dict(gear=patch["gear"] or profile["gear"], log=patch["log"] or profile["log"],
                preferences={**profile["preferences"], **patch["preferences"]}, simulated=patch["simulated"])


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--profile", type=Path, help="另选独立资料库文件")
    modes = cli.add_subparsers(dest="action", required=True)
    modes.add_parser("status", help="显示记录数和偏好字段")
    modes.add_parser("show", help="输出完整资料，含个人记录")
    modes.add_parser("export", help="导出到新文件").add_argument("dest", type=Path)
    imp = modes.add_parser("import", help="按类别导入，更新前备份")
    for k in ("combined", "gear", "log", "preferences"):
        imp.add_argument("--" + k, type=Path)
    imp.add_argument("--check", action="store_true", help="只核对，不写入")
    args = cli.parse_args()
    path = args.profile.expanduser() if args.profile else DEFAULT
    if args.action == "import" and not path.exists():
        profile = normalize({"gear": []})
    else:
        profile = read_profile(args.profile)
    if args.action == "import":
        merged = update(args, profile)
        if not args.check and merged != profile:
            write_profile(path, merged)
        profile = merged
    if args.action == "export":
        if args.dest.exists() or args.dest.resolve() == DEFAULT.resolve():
            raise ValueError("请选一个新的导出路径，不能覆盖已有文件或默认资料")
        write_profile(args.dest, profile)
    output = profile if args.action == "show" else dict(
        gear=len(profile["gear"]), log=len(profile["log"]), simulated=profile["simulated"],
        preferences=list(profile["preferences"]))
    print(json.dumps(output, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, csv.Error) as exc:
        sys.exit(f"个人资料处理失败，{exc}")

