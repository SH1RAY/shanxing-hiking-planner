# 山行 · 徒步规划 Skill

**AI 训练师课程作业　/　01　技能设计**

只给山名时生成装备清单。提供出发地、目的地和时间后，山行结合可用的个人装备库与爬山履历，给出往返行程、分日装包、预算及撤退预案。

[阅读 V6.0 指令](v6.0/backpack-planner/SKILL.md)　·　[下载完整 Skill](https://raw.githubusercontent.com/SH1RAY/shanxing-hiking-planner/main/skills/v6.0/backpack-planner.zip)　·　[查看三版测试](../tests/)　·　[独立 PE](../prompts/)

## 用一分钟复核这次改动

1. 打开[雨崩七日 PDF 第 5 页](../tests/v6.0/yubeng.pdf)，看原计划。全天还剩 20 分钟，但只能提前 5 分钟折返。
2. [下载离线示例](https://raw.githubusercontent.com/SH1RAY/shanxing-hiking-planner/main/tests/v6.0/demo.zip)，解压后打开 `yubeng.html`，在第 5 天（D5）找到「能按时往回走吗？」。
3. 拖动第一个滑块，设为「**回程额外停留拍照25分钟**」。保持 09:10 出发，全天还差 5 分钟，折返会晚 20 分钟。再把滑块调到 10 分钟，全天还剩 10 分钟，折返仍会晚 5 分钟。点击「恢复原值」即可重试。试算不会更改打印稿或解除暂缓状态。

![原计划全天还剩20分钟，能提前5分钟折返。回程额外停留拍照25分钟，即使提前5分钟出发，仍要晚15分钟才能折返。](../tests/v6.0/margin.png)

## 版本与证据

| 版本 | 核心改动 | 指令和脚本 | 验证材料 |
|---|---|---|---|
| **V6.0** | 比较终点与折返两个时限，支持预算分摊、带图机位、App 和新手清单 | [入口](v6.0/backpack-planner/SKILL.md) · [目录](v6.0/backpack-planner/) | [48 项复测](../tests/v6.0/results.json) |
| V5.0 | 三项输入调用授权档案，串联交通、食宿、装包和天气 | [入口](v5.0/backpack-planner/SKILL.md) · [目录](v5.0/backpack-planner/) | [27 项复测](../tests/v5.0/results.json) |
| V4.0 | 过滤不可比的登山履历，按首末班车推算可走时间 | [入口](v4.0/backpack-planner/SKILL.md) · [目录](v4.0/backpack-planner/) | [松影山算例](../tests/v4.0/v4.md) |

## 复用与限制

- 下载后保留 `backpack-planner` 完整目录。三版同名，选取所需的一版安装即可。只阅读作业或核查数字无需安装。
- [查看核算代码](v6.0/backpack-planner/scripts/pace.cjs) · [样本和复现命令](../tests/v6.0/) · [作业首页](../)
- 雨崩案例使用模拟装备、虚构履历和固定天气资料。现场条件未确认，原徒步段维持暂缓。
