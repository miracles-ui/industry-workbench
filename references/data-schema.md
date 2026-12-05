# 六类资料与统一数据结构

## 一份主库，六类资料

表可以是JSON集合、数据库表或多维表。先记录唯一主库的位置及读写方向，展示数据和导出是派生产物。所有适配器保留完整字段，不能重新生成编号或把未识别字段静默丢弃。

| 集合 | 用途 | 主要扩展字段 |
| --- | --- | --- |
| policies | 法律、法规、政策和其他官方材料 | authority、legalLevel、documentNumber、publishedAt、effectiveAt、validity、fullText、keyPoints |
| news | 公开动态及研究线索 | eventDate、importance、relatedIds |
| terms | 法律术语、技术概念和工作方法 | fullName、aliases、relatedIds |
| sources | 法源入口及信息渠道 | sourceType、frequency、accessNote |
| experiences | 项目经验或工作方法 | eventDate、background、challenge、practice、result、relatedIds |
| cases | 裁判、典型案例或其他案例资料 | caseNumber、court、decisionDate、procedure、facts、issues、holding、analysis、relatedIds |

## 所有记录的共同字段

| 字段 | 约定 |
| --- | --- |
| id | 稳定唯一编号，导入导出与跨表引用不改变 |
| title | 标题，不默认带客户身份或保密事项 |
| dimensions | 法域／地域的非空字符串数组，每个值独立筛选 |
| modules | 法律主题板块ID的非空数组；多选，不造混合值 |
| category | 本表类型分类，由具体法律领域定义 |
| summary | 资料摘要，不能冒充原文 |
| sourceUrl | 实际取得的原始来源链接；未知留空，禁止猜链接 |
| verification | state、checkedAt、method、scope、gaps组成的对象 |
| confidentiality | public、restricted或internal；属于内部不等于允许公开 |
| fictional | 示例为true；实际资料为false，二者不混计 |

核验状态可用`pending`、`verified`、`failed`和`demo`。`verified`须同时有核验时间、方法与范围；有链接或搜索到标题不等于全文核验。`gaps[]`保存没有完成的检查，不能笼统称全库已核验。

法规效力`validity`与核验状态分开：例如草案、现行有效、尚未施行、失效等须据实际来源填写。重要性也另存，不能将“核心”当作法定效力层级。

`fullText`仅放实际原文；条文摘要放`keyPoints[]`，律师分析放`analysis`。不完整文本说明范围，数据库再分发权限未确认时只保存允许保存的引用和链接。

`publishedAt`、`effectiveAt`、`decisionDate`、`eventDate`和`checkedAt`语义不同，不合并成一个“日期”。未知留空，不以抓取日补写事件日。

## 维度、分类与案例关系

规范数据只用数组，例如`dimensions: ["演示法域甲", "演示法域乙"]`。读取旧库时可在适配层按明确规则拆分旧复合值，拆分后验证数量与关联，再按数组保存。

案例分类由任务配置；无法判断放“待分类”，不默认套用出口管制或其他专项分类。支持与不支持的裁判方向可以并存，通过事实和理由作比较，不简单统计胜败得出规则。

## 写回与刷新

1. 更新前取得当前版本和必要快照；未知字段原样保留。
2. 写入前校验编号、必需字段、关联、记录数量与预期变更。
3. 使用原子保存或事务；冲突时保留输入并停止覆盖。
4. 写后读回，确认实际落盘／云端记录一致，才显示保存成功。
5. 保留可恢复旧版、删除留痕和恢复能力。恢复与导入同样验证版本和完整字段。
6. 刷新失败不覆盖现行主库。主库没有成功更新时不推进核验或同步基线。

## 可选的办案要点

启用时增加顶层集合 `practices`。单条保存一个环节中可以跨案件复用的做法。沿用共同字段，以 `stage` 记录适用环节，`scene` 说明什么情形下用，`points[]` 写操作步骤，`pitfall` 写易错处，`relatedIds[]` 关联依据或复盘。用关联记录的类型区分经验与法源，未知依据注明待核。

六类基础集合及其稳定编号继续沿用。旧库缺少 `practices` 时按空列表展示，打开旧库不触发写回。程序阶段或业务条线可作为首页导航，`dimensions[]` 始终保留法域或地域含义。
