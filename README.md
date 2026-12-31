# 山行 · 徒步规划师

AI 训练师课程作业　/　Skill 设计、提示词优化与对比测试

**只给一个山名，先得到装包清单。给出出发地、目的地和时间，生成一份往返计划。** 这份作业记录了山行如何使用个人装备和实走履历，核对负重、末班车、折返时间和费用。

[最新版 Skill](skills/v5.1/backpack-planner/SKILL.md)　·　[最新版独立 PE](prompts/v5.1.md)　·　[对比测试报告](tests/README.md)　·　[雨崩七日样例 PDF](tests/v5.1/yubeng.pdf)

## 用一个问题看修改效果

> 原来还有 20 分钟余量。若把回程拍照延长 25 分钟，能不能照原计划走？

原案最晚 12:50 折返。保留原有停留与安全机动，回程另加 25 分钟后，**最迟折返提前到 12:25，全天还缺 5 分钟**。两种入口得到了相同数字，但提示词给出的提前起步建议还需要检查去程进度。[查看原题、两份结果和局限](tests/README.md)

## 迭代记录

每行都能单独打开 Skill、Markdown 提示词和已有测试。前五行使用开发阶段名，后三行沿用归档版号。提交历史按资料整理顺序建立。

| 阶段 | 解决的问题 | 技能 | 提示词 | 证据 |
|---|---|---|---|---|
| 一日探索稿 | 一日路线、休息与返程时间 | [Skill](skills/day/hike-planner/SKILL.md) | [PE](prompts/day.md) | 未存答卷 |
| 重装初稿 | 将多日行程、装备重量和水食补给放在同一题里 | [Skill](skills/pack/backpack-planner/SKILL.md) | [PE](prompts/pack.md) | [测试](tests/pack/) |
| 负重核算 | 逐个补水节点算峰值，区分「再加」和「加到」 | [Skill](skills/load/backpack-planner/SKILL.md) | [PE](prompts/load.md) | [测试](tests/load/) |
| 地点配装 | 只给地名，先出可勾选清单 | [Skill](skills/place/backpack-planner/SKILL.md) | [PE](prompts/place.md) | [测试](tests/place/) |
| 装备库与行前准备 | 按自有装备、天气与过夜方式装包，补充联络和保险核对 | [Skill](skills/gear/backpack-planner/SKILL.md) | [PE](prompts/gear.md) | [测试](tests/gear/) |
| V4.0 | 结合实走履历、交通与负重安排路线 | [Skill](skills/v4.0/backpack-planner/SKILL.md) | [PE](prompts/v4.0.md) | [测试](tests/v4.0/) |
| V5.0 | 输入出发地、目的地和时间，生成完整往返计划 | [Skill](skills/v5.0/backpack-planner/SKILL.md) | [PE](prompts/v5.0.md) | [测试](tests/v5.0/) |
| V5.1 | 增加全队预算、机位图片、户外 App 和新手提示 | [Skill](skills/v5.1/backpack-planner/SKILL.md) | [PE](prompts/v5.1.md) | [测试](tests/v5.1/) |

## 选择查看方式

- [所有 Skill](skills/) 保留各版本的配置、引用资料、核算脚本和静态文件。若要试用，选取一个完整的技能目录。
- [所有独立 PE](prompts/) 使用同一套 Markdown 排版。复制提示词后，只需替换末尾的「本次输入」。对应的原始文本另存，方便核对历史测试。
- [复测材料](tests/) 收录早期同题答卷、模拟输入、计算结果与复现方法。原题有重合，两个版本的测试数不累加。

## 样例与数据来源

雨崩样例按上海往返 7 天、公共交通加景区接驳、村内住客栈设计。装备和履历为虚构数据。行程使用固定天气快照，神瀑段标为暂缓。网页可下载后离线打开。路线、价格、天气和许可需按实际出行日重新核实。

- [V4.0 七日计划](tests/v4.0/yubeng.pdf) · [V5.0 七日计划](tests/v5.0/yubeng.pdf) · [V5.1 七日图文计划](tests/v5.1/yubeng.pdf)
- [机位参考图](tests/v5.1/photos.png)采用 christiali 的三张雨崩历史照片，按 [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) 署名使用。[作品原题、日期及来源](tests/v5.1/credits.json)
- 天气样本摘自 [Open-Meteo](https://open-meteo.com/en/docs)，按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 摘取整理。其他公开资料见各版计划中的来源链接。
