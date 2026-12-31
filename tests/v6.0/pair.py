"""用仓库内的 V6.0 计算模块复核 case.md，标准输出为 JSON。"""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
SCRIPT = HERE.parents[1] / "skills/v6.0/backpack-planner/scripts/journey.py"
DATA = HERE / "fixtures"


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def clock(minutes):
    return f"{minutes // 60:02}:{minutes % 60:02}"


def run(root, tag, extra, guide):
    plan = read(DATA / "demo.json")
    day = plan["days"][4]
    for d in plan["days"]:
        for spot in d.get("photos", []):
            spot.pop("file", None)
    if extra:
        day["photos"][1].update(minutes=25, included=False, leg="回程")
    items = [
        dict(name="车票", scope="person", qty=2, unit=100),
        dict(name="客房", scope="group", qty=1, unit=300),
    ]
    if guide:
        items.append(dict(name="向导", scope="group", qty=1, unit=None))
    plan["budget"] = dict(people=2, reserve=1000, items=items)
    plan["costNote"] = "独立算例，仅核对题设费用。"
    src = root / f"{tag}.json"
    dest = root / tag
    src.write_text(json.dumps(plan, ensure_ascii=False), encoding="utf8")
    subprocess.run(
        [sys.executable, "-B", str(SCRIPT), "build", str(src), "--profile",
         str(DATA / "sample.json"), "--out", str(dest), "--replay"],
        env=dict(os.environ, HOME=str(root), USERPROFILE=str(root), PYTHONUTF8="1"),
        check=True, stdout=subprocess.DEVNULL,
    )
    result = read(dest / "check.json")
    times = result["days"][4]["time"]
    costs = result["budget"]
    return {
        "净走分钟": times["move"],
        "到达": clock(times["arrive"]),
        "机动后余量分钟": times["slack"],
        "最晚折返": clock(times["turn"]),
        "旧联络表失效提示": "原联络时间表失效" in (dest / "plan.html").read_text("utf8"),
        "全队已知支出": costs["knownGroup"],
        "人均已知支出": costs["knownPerPerson"],
        "全队已知准备额": costs["knownGroupWithReserve"],
        "人均已知准备额": costs["knownWithReserve"],
        "全队完整准备额": costs["groupWithReserve"],
        "待报价": costs["unknown"],
    }


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        before = run(Path(folder), "before", False, False)
        after = run(Path(folder), "after", True, True)
    print(json.dumps({"原案及原预算": before, "加拍及待询价向导": after},
                     indent=2, ensure_ascii=False))

