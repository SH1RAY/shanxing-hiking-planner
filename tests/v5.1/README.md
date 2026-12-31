# 山行 · V5.1 测试记录

[版本对照](../README.md) · [Skill](../../skills/v5.1/backpack-planner/SKILL.md) · [Markdown PE](../../prompts/v5.1.md) · [原版 PE](../../prompts/original/v5.1.txt)

## Markdown PE 和 Skill 同题复测

[本次输入](case.md) · [独立 PE 答卷](answer.md) · [Skill 实测数值](actual.json) · [复测脚本](pair.py)

两边都得到 16:05 抵达、缺 5 分钟机动、最迟 12:25 折返。两人已知费用合计 700 元，另备机动金后共 2700 元。向导未报价时保持总额待定。

**答卷复核**　PE 建议提前至 09:05 出发，只解决了全天时间差。没有去程分段用时，不能据此承诺能走到原定折返点。按固定样例去程 180 分钟加停留 35 分钟推算，届时会晚 15 分钟。完整讨论见[对比报告](../README.md)。

## 雨崩固定样本

在[上一版的题目](../v5.0/question.txt)中加入团队费用口径、带图机位、App 和新手提示。[扩展输入](fixtures/demo.json)保留原来的 60 分钟停留，包含 5 分钟拍摄。另加 25 分钟回程拍摄的情形单独复算。

[七日计划 PDF](yubeng.pdf) · [离线网页](yubeng.html) · [核算明细](check.json) · [固定输入](fixtures/) · [回归结果](results.json) · [浏览器测试](ui.json) · [手册测试](manual.txt)

HTML 文件请下载后用浏览器打开。个人履历和装备均为模拟数据。演示按 2026 年 12 月 31 日的数据进行，不能用作现场通行依据。

## 复现方法

在仓库根目录使用 Python 3.11 或更新版本。脚本在临时目录中读写测试档案，指定本仓库的 Skill 即可。固定样本测试不需要实时天气服务。

~~~sh
python tests/v5.1/repeat.py skills/v5.1/backpack-planner
python tests/v5.1/pair.py
~~~

## 机位与应用核查

[摄影作品出处与授权](credits.json) · [应用公开资料](apps.json) · [离线网页测试脚本](interface.cjs)

以下机位图采用 christiali 于 2013 年 5 月 6 日拍摄的三幅照片，按 [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) 署名使用。原题和单图来源见图源记录。历史照片用于参考构图，无法确认冬季站位。

![雨崩拍摄机位与放弃拍摄条件](photos.png)
