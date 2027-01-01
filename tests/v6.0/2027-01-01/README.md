# 山行 V6.0 · 上海往返雨崩 7 天复测

**[打开完整交互计划](https://sh1ray.github.io/shanxing-hiking-planner/)**　·　[查看 13 页 PDF](https://sh1ray.github.io/shanxing-hiking-planner/plan.pdf)　·　[直接试算折返时间](https://sh1ray.github.io/shanxing-hiking-planner/#s5)

2027 年 1 月 1 日复测。行程设为 1 月 4 日至 10 日，上海往返，公共交通加景区接驳，村内住客栈。两轮都用同一份[模拟资料](../fixtures/sample.json)，共 55 条装备、3 条爬山履历。按一人独住计费，徒步时结伴。

**两轮都暂缓第 5 天神瀑徒步。** 核查版把当天改为休整，保留干燥、开放条件下的时间试算。出村交通没有确认，就留在香格里拉。原样复测版的报平安时间只用于对照。行程、天气和价格都是测试时的记录，未代订、联络或投保。

## 两次运行有什么不同

| 核对项目 | 原样复测版 | 天气核查版 |
|---|---|---|
| 完整行程 | [在线操作](https://sh1ray.github.io/shanxing-hiking-planner/replay.html) · [PDF](https://sh1ray.github.io/shanxing-hiking-planner/replay.pdf) | [在线操作](https://sh1ray.github.io/shanxing-hiking-planner/) · [PDF](https://sh1ray.github.io/shanxing-hiking-planner/plan.pdf) |
| 生成输入 | [保留上次条件](../fixtures/demo.json) | [更新天气、交通和备用安排](../fixtures/2027-01-01.json) |
| 天气资料 | 2026 年 12 月 31 日 16:50 | 2027 年 1 月 1 日 20:12 |
| 1 月 8 日高处模拟气温 | −4.5 至 1.4 ℃ | −7.1 至 0.8 ℃ |
| 1 月 9 日下村模型预报的新雪量 | 2.45 厘米 | 2.87 厘米 |
| 第 5 天如何报平安 | 保留旧稿，按假设的徒步时间写 | 09:00 前告知住宿点，17:00 再联系 |
| 计算明细 | [原样复测](../check.json) | [天气核查](check.json) |

两轮预算和背重相同。预计每人支出 5,719 元，另留 1,000 元应急，共准备 6,719 元。徒步出发背重 8.268 千克。若客栈无法寄存，背重会升至 9.694 千克，超过模拟上限 694 克。

天气数据来自 [Open-Meteo](https://open-meteo.com/en/docs)，按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 摘取并整理。核查版保留了[丽江](weather/2400.json)、[香格里拉](weather/3200.json)、[下雨崩](weather/3050.json)和[高处](weather/3800.json)的原始响应。下村和高处使用同一参考坐标、不同海拔估算，不能据此判断现场积雪深度或步道是否开放。

## 怎样在网页里复核

1. 打开[第 5 天](https://sh1ray.github.io/shanxing-hiking-planner/#s5)，找到「能按时往回走吗？」。保持两个滑块为 0，预计 12:45 开始往回走，最晚 12:50 必须折返。
2. 把第一个滑块调至「回程额外停留拍照25分钟」。保持 09:10 出发，全天还差 5 分钟，折返会晚 20 分钟。
3. 点击「恢复原值」。在[预算](https://sh1ray.github.io/shanxing-hiking-planner/#s2)里填入「全队另付」600 元、「每人另付」100 元、「人均上限」7,000 元。按 1 人计算，含应急金需要 7,419 元，超出 419 元。
4. 到[装备清单](https://sh1ray.github.io/shanxing-hiking-planner/#s7)勾选物品，刷新后查看勾选状态。到[机位](https://sh1ray.github.io/shanxing-hiking-planner/#s10)点开照片，切换九宫格。勾选只保存在当前浏览器，联络卡填写内容刷新后清空。

![手机浏览器试算结果，回程额外停留拍照25分钟时折返晚20分钟](trial.png)

### 提前 5 分钟出发够吗？

网页第二个滑块模拟**晚出发**。下表的**提前出发**由[对比脚本](../pair.py)另算，结果见[三种方案的原始输出](../actual.json)。

| 方案 | 预计回到出口 | 留出 60 分钟应急后 | 预计几点能往回走 | 最晚几点必须往回走 | 结果 |
|---|---|---|---|---|---|
| 09:10 出发，回程按原计划走 | 15:40 | 还剩 20 分钟 | 12:45 | 12:50 | 早 5 分钟 |
| 09:10 出发，回程额外停留拍照25分钟 | 16:05 | 差 5 分钟 | 12:45 | 12:25 | 晚 20 分钟 |
| 09:05 出发，回程额外停留拍照25分钟 | 16:00 | 刚好够用 | 12:40 | 12:25 | 晚 15 分钟 |

提前 5 分钟只能补上全天用时的差额。回程多停留 25 分钟，最晚折返时间也要提前 25 分钟。时间不够就取消额外的拍照安排，不压缩休息或应急时间。

## 验证记录

- [48 项回归检查](../results.json)全部通过。原样复测的网页和计算明细与上次归档逐字节一致。两份 13 页 PDF 都保留了 3 张带署名的机位图。[图片来源及许可](../credits.json)
- [浏览器测试](ui.json)覆盖 320、390、1280 像素三种宽度。[测试脚本](../interface.cjs)检查装备勾选、四种条件切换、拍摄试算、预算、图片和新手清单。两版在未登录的 Edge 浏览器中实测，线上与离线结果一致。
- 两个公开页面分别使用独立的勾选记录。测试用的临时联系人信息没有写入发布文件。

[核查版网页存档](https://github.com/SH1RAY/shanxing-hiking-planner/blob/f80442b9a7059df5c2a8b8958d288c74fb302b93/docs/index.html) · [核查版 PDF 存档](https://github.com/SH1RAY/shanxing-hiking-planner/blob/f80442b9a7059df5c2a8b8958d288c74fb302b93/docs/plan.pdf) · [原样版网页存档](https://github.com/SH1RAY/shanxing-hiking-planner/blob/f80442b9a7059df5c2a8b8958d288c74fb302b93/docs/replay.html) · [原样版 PDF 存档](https://github.com/SH1RAY/shanxing-hiking-planner/blob/f80442b9a7059df5c2a8b8958d288c74fb302b93/docs/replay.pdf)

[查看 Skill](../../../skills/v6.0/backpack-planner/SKILL.md) · [查看独立 PE](../../../prompts/v6.0.md) · [三版对比](../../README.md)
