# 山行 · 徒步规划师

AI 训练师课程作业　/　Skill 设计、提示词优化与对比测试

**[在线体验雨崩七日计划](https://sh1ray.github.io/shanxing-hiking-planner/)**　·　[查看 13 页 PDF](https://sh1ray.github.io/shanxing-hiking-planner/plan.pdf)　·　[查看 1 月 1 日复测记录](tests/v6.0/2027-01-01/)

打开后可以直接[试算第 5 天的折返时间](https://sh1ray.github.io/shanxing-hiking-planner/#s5)、[勾选装备](https://sh1ray.github.io/shanxing-hiking-planner/#s7)或[放大机位照片](https://sh1ray.github.io/shanxing-hiking-planner/#s10)。本例使用模拟资料，神瀑段暂缓。

**只给一个山名，先得到装包清单。给出出发地、目的地和时间，生成一份往返计划。** 这份作业记录了山行如何使用个人装备和实走履历，核对负重、末班车、折返时间和费用。

[最新版 Skill](skills/v6.0/backpack-planner/SKILL.md)　·　[最新版独立 PE](prompts/v6.0.md)　·　[对比测试报告](tests/README.md)

## 只看总时长，为什么会算错？

**回程额外停留拍照25分钟，提前5分钟出发够吗？**

不够。按全天用时算，预计 16:00 回到出口，刚好能留出 60 分钟应急。可按回程需要的时间倒推，最迟 12:25 就得往回走。即使提前到 09:05 出发，也要到 12:40 才能折返，仍然晚了 **15 分钟**。

![原计划全天还剩20分钟，能提前5分钟折返。回程额外停留拍照25分钟，即使提前5分钟出发，仍要晚15分钟才能折返。](tests/v6.0/margin.png)

[查看两轮实测](tests/v6.0/) · [对比优化前后的判断](tests/README.md) · [下载原样复测的离线示例](https://raw.githubusercontent.com/SH1RAY/shanxing-hiking-planner/main/tests/v6.0/demo.zip)

## 迭代记录

V4.0 与 V5.0 保持原样。V6.0 在原有功能上补充折返核算和交互试算。[保留的优化前快照](https://github.com/SH1RAY/shanxing-hiking-planner/blob/fb228a050b2ff5fa229593db8d7fe45815d446e2/README.md)

| 版本 | 解决的问题 | 技能 | 提示词 | 证据 |
|---|---|---|---|---|
| V4.0 | 结合实走履历、交通与负重安排路线 | [Skill](skills/v4.0/backpack-planner/SKILL.md) | [PE](prompts/v4.0.md) | [测试](tests/v4.0/) |
| V5.0 | 输入出发地、目的地和时间，生成完整往返计划 | [Skill](skills/v5.0/backpack-planner/SKILL.md) | [PE](prompts/v5.0.md) | [测试](tests/v5.0/) |
| V6.0 | 同时核对终点与折返，补齐预算、拍摄、户外 App 和新手提示 | [Skill](skills/v6.0/backpack-planner/SKILL.md) | [PE](prompts/v6.0.md) | [测试](tests/v6.0/) |

## 选择查看方式

- [所有 Skill](skills/) 保留各版本的配置、引用资料、核算脚本和静态文件。若要试用，选取一个完整的技能目录。
- [所有独立 PE](prompts/) 使用同一套 Markdown 排版。复制提示词后，只需替换末尾的「本次输入」。对应的原始文本另存，方便核对历史测试。
- [复测材料](tests/) 收录同题答卷、模拟输入、计算结果与复现方法。V6.0 的 48 项检查中，前 27 项与 V5.0 相同。

## 样例与数据来源

雨崩样例按上海往返 7 天、公共交通加景区接驳、村内住客栈设计。装备和履历为虚构数据。行程使用固定天气快照，神瀑段标为暂缓。网页可下载后离线打开。路线、价格、天气和许可需按实际出行日重新核实。

- [V4.0 七日计划](tests/v4.0/yubeng.pdf) · [V5.0 七日计划](tests/v5.0/yubeng.pdf) · [V6.0 七日图文计划](https://sh1ray.github.io/shanxing-hiking-planner/plan.pdf)
- [机位参考图](tests/v6.0/photos.png)采用 christiali 的三张雨崩历史照片，按 [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) 署名使用。[作品原题、日期及来源](tests/v6.0/credits.json)
- 天气样本摘自 [Open-Meteo](https://open-meteo.com/en/docs)，按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 摘取整理。其他公开资料见各版计划中的来源链接。
