# 山行 · 独立提示词 PE

**AI 训练师课程作业　/　02　提示词设计**

[阅读 V6.0 提示词](v6.0.md)　·　[复制 Markdown 原文](https://raw.githubusercontent.com/SH1RAY/shanxing-hiking-planner/main/prompts/v6.0.md)　·　[三版测试报告](../tests/)　·　[配套 Skill](../skills/)

**[在线体验雨崩七日计划](https://sh1ray.github.io/shanxing-hiking-planner/)**　·　[查看 13 页 PDF](https://sh1ray.github.io/shanxing-hiking-planner/plan.pdf)　·　[查看 1 月 1 日复测记录](../tests/v6.0/2027-01-01/)

## 先看一次错误如何修正

**回程额外停留拍照25分钟，提前5分钟出发够吗？**

| 测试 | 模型回答 | 验收重点 |
|---|---|---|
| [优化前](../tests/v6.0/answer.md) | 建议 09:05 出发 | 全天时间刚好，但缺少去程资料，不能确认能走到原折返点 |
| [优化后 · 首轮](../tests/v6.0/answer-new.md) | 算出最迟 12:25 必须往回走，缺少去程用时，暂不给出最晚出发时间 | 不能用全程步行时间减去保守估计的回程时间来猜去程 |
| [优化后 · 追问](../tests/v6.0/answer-follow-up.md) | 已知去程步行要 180 分钟。09:05 出发，预计 12:40 才能往回走，晚了 15 分钟 | 与[脚本结果](../tests/v6.0/actual.json)一致。优先取消额外的拍照安排 |

![原计划全天还剩20分钟，能提前5分钟折返。回程额外停留拍照25分钟，即使提前5分钟出发，仍要晚15分钟才能折返。](../tests/v6.0/margin.png)

## 复制后怎么测

在线行程由 V6.0 Skill 生成。要单独测试提示词，请打开上方 Markdown 原文，复制全部内容。将「本次输入」里的占位文字替换为[首轮题目](../tests/v6.0/case.md)。等模型答完，再发[第二轮补充条件](../tests/v6.0/follow-up.md)。检验第一轮是否保留未知项，第二轮是否根据新增信息重算。

## 各版独立 PE

| 版本 | Markdown 提示词 | 设计重点 | 早期文本 |
|---|---|---|---|
| **V6.0** | [阅读](v6.0.md) | 分别判断全天时间够不够、能否按时折返，区分硬性要求、偏好与可选拍摄 | [优化前 Markdown](https://github.com/SH1RAY/shanxing-hiking-planner/blob/fb228a050b2ff5fa229593db8d7fe45815d446e2/prompts/v6.0.md) · [初始文本](original/v6.0.txt) |
| V5.0 | [阅读](v5.0.md) | 从出发地、目的地和时间直接生成完整计划 | [初始文本](original/v5.0.txt) |
| V4.0 | [阅读](v4.0.md) | 按实绩和接驳推算行走窗口 | [初始文本](original/v4.0.txt) |

按周日课堂的 Markdown 方法，用二级标题分节、短横线分条、加粗标示关键约束。按角色、背景与输入、任务拆分、具体要求、语言与语气、输出格式六项核对。将可替换输入放在末尾，便于控制变量。

[返回作业首页](../)
