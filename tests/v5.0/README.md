# 山行 · V5.0 测试记录

[版本对照](../README.md) · [Skill](../../skills/v5.0/backpack-planner/SKILL.md) · [Markdown PE](../../prompts/v5.0.md) · [原版 PE](../../prompts/original/v5.0.txt)

## 松露镇往返青芒岭

[同题输入](single-input.txt) · [独立 PE 原始答卷](pe.md) · [Skill 核算](single.json) · [Skill 计划](single.pdf)

净走需 288 分钟，按末班车倒推只有 280 分钟。两份答卷都保留 60 分钟机动，原计划差 8 分钟。

## 雨崩固定样本

[原题与历史说明](question.txt) · [单独查询的公开点天气样本](weather.json)

原题中提到的旧版压缩包已按证据类型整理到 [V4.0](../v4.0/)。

[七日计划 PDF](yubeng.pdf) · [离线网页](yubeng.html) · [核算明细](check.json) · [固定输入](fixtures/) · [回归结果](results.json) · [浏览器测试](ui.json) · [手册测试](manual.txt)

HTML 文件请下载后用浏览器打开。个人履历和装备均为模拟数据。演示按 2026 年 12 月 31 日的数据进行，不能用作现场通行依据。

## 复现方法

在仓库根目录使用 Python 3.11 或更新版本。脚本在临时目录中读写测试档案，指定本仓库的 Skill 即可。固定样本测试不需要实时天气服务。

~~~sh
python tests/v5.0/repeat.py skills/v5.0/backpack-planner
~~~
