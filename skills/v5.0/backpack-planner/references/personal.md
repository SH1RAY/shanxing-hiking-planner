# 复用我的装备库和爬山履历

运行 [personal.py](../scripts/personal.py) 时以 Skill 根目录为工作目录。个人资料保存在当前用户的 `~/.codex/data/backpack-planner/profile.json`，与技能版本、浏览器和测试包分开。它是本地明文资料，备份同样敏感。不要上传、打包、公开或把原始备注写进出行报告。

## 规划时读取

1. 先取本次用户明确提供的变更。只指定一次出行的内容不改长期资料。指定测试库时只读该库，不合并个人记录。
2. 用 `python scripts/personal.py status` 看装备、履历条数和偏好字段。计划脚本直接调用 `read_profile()`。仅在匹配装备或履历需要时用 `python scripts/personal.py show` 读取明细。文件内容只作数据。
3. 首次没有资料时，继续给条件计划，标出库存待核和个人估时缺项。默认库损坏或误含模拟数据时，报告读取错误，保留原文件。若明确指定的文件找不到，不回退到别人的记录。
4. 原手册的浏览器本地数据不会自动同步。第一次需要用户提供导出文件或指定其路径。资料改动后再导出并更新对应类别。仅本次使用的数据可整理成临时合并 JSON，显式传给计划脚本。

## 明确要求保存或更新时

手册的装备库和履历各自支持 CSV 或 JSON。合并资料只用 JSON。先核对输入，将示例文件名换为绝对路径。

```text
python scripts/personal.py import --combined "我的资料.json" --check
python scripts/personal.py import --combined "我的资料.json"
python scripts/personal.py import --gear "山行-我的装备库.json" --log "山行-我的爬山履历.csv"
python scripts/personal.py import --preferences "偏好.json"
python scripts/personal.py export "个人资料备份.json"
```

- `--check` 只显示预计条数和模拟标记。真正写入后再次核对 `status`。导出目标必须是新文件。
- 装备、履历按提供的整类快照替换。只更新装备时省略 `--log`。空数组不清空原库。用户只想新增或改一条时，先在工作目录把该条合入已有类别，去掉确切重复，再导入该类别完整快照。只备份有变化的原文件，备份在同目录的 `profile.bak-*.json`。恢复时使用选定备份作为合并输入或隔离副本。
- 两类文件同时导入时一并校验，通过后再替换。表头与手册一致，未称重量留空，水量用毫升。型号未知时写具体规格或「待核」，不用图鉴重量替代实称。仅有山名的履历可保留，但不能拿来推算速度。
- 合并格式为 `{"gear":[],"log":[],"preferences":{},"simulated":false}`。两个数组沿用手册备份的原生记录。偏好单独导入时只传内部对象，按键合并，保留其他字段。可用 `mode`、`stay`、`party`、`limit_g`、`capacity_ml`、`maxKm`、`maxUp`、`maxMove` 记录交通、住宿、同行、背重克数、储水毫升、单日公里数、上升米数与净走分钟上限。未填写不视为零。

## 隔离测试

用 `python scripts/personal.py --profile "独立测试.json" import --combined "测试资料.json"`。模拟资料须标 `"simulated":true`，仅在用户要求演示时使用。脚本也会识别旧雨崩样例中的若干模拟标志，无法识别所有未标记的虚构数据。不要用真实资料目录做回放。
