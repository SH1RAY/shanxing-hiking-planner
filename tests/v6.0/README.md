# 山行 · V6.0 测试记录

[版本对照](../README.md) · [Skill](../../skills/v6.0/backpack-planner/SKILL.md) · [Markdown PE](../../prompts/v6.0.md) · [原版 PE](../../prompts/original/v6.0.txt)

## 缺少去程资料时，应该给出起步建议吗？

[优化前答卷](answer.md) · [首轮原题](case.md) · [优化后答卷](answer-new.md) · [第二轮输入](follow-up.md) · [第二轮答卷](answer-follow-up.md) · [脚本结果](actual.json)

给定总用时与保守回程，仍无法推算实际去程。首轮只报已知时间。第二轮补齐去程后，只有原案在时间上满足要求。回程加拍 25 分钟会错过折返线 20 分钟，提前 5 分钟起步仍晚 15 分钟。

![原案全天余 20 分钟，折返仅余 5 分钟。加拍后即使提前 5 分钟起步，仍晚 15 分钟。](margin.png)

[逐项复算与限制](../README.md) · [复测脚本](pair.py) · [48 项回归](results.json)

## 雨崩固定样本

在[上一版的题目](../v5.0/question.txt)中加入团队费用口径、带图机位、App 和新手提示。[扩展输入](fixtures/demo.json)保留原来的 60 分钟停留，包含 5 分钟拍摄。另加 25 分钟回程拍摄的情形单独复算。

[七日计划 PDF](yubeng.pdf) · [离线网页](yubeng.html) · [核算明细](check.json) · [固定输入](fixtures/) · [回归结果](results.json) · [浏览器测试](ui.json) · [手册测试](manual.txt)

[下载离线交互示例](https://raw.githubusercontent.com/SH1RAY/shanxing-hiking-planner/main/tests/v6.0/demo.zip)，解压后打开 yubeng.html，进入 D5，拖动「折返试算」里的两个滑块。恢复原值后可继续测试临时费用和装备勾选。个人履历和装备均为模拟数据。演示按 2026 年 12 月 31 日的数据进行，不能用作现场通行依据。

## 复现方法

在仓库根目录使用 Python 3.11 或更新版本。脚本在临时目录中读写测试档案，指定本仓库的 Skill 即可。固定样本测试不需要实时天气服务。

~~~sh
python tests/v6.0/repeat.py skills/v6.0/backpack-planner
python tests/v6.0/pair.py
~~~

## 机位与应用核查

[摄影作品出处与授权](credits.json) · [应用公开资料](apps.json) · [离线网页测试脚本](interface.cjs)

以下机位图采用 christiali 于 2013 年 5 月 6 日拍摄的三幅照片，按 [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) 署名使用。原题和单图来源见图源记录。历史照片用于参考构图，无法确认冬季站位。

![雨崩拍摄机位与放弃拍摄条件](photos.png)
