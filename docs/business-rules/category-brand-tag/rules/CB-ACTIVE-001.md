# CB-ACTIVE-001 动态标签SQL、集合运算与发布边界

## 状态

有效；2026-09-19依据当前源码修正。运行效果未验证。

## 规则

动态标签规则类型1圈选、2排序、3数量、4属性；组类型枚举1交集、2并集、3总排序。商品路径用Consumer本地fullTagRuleSqlV2按rule_group_no分组生成片段，总排序在集合读取后处理；标品路径用fullTagRuleSql和标签selectNum分页。不能将两代SQL生成统一解释成一条完整SQL实现所有组运算。

数值规则校验字段/连接符/比较符枚举及数值格式，排序检查字段和排序枚举，属性规则另走checkAttrRuleData；SQL仍为拼接，不据此宣称所有输入已验证安全。商品圈选按组读取监控数据，得到新集合与旧关系差集，再调用独立关系服务事务内删除/新增。

**当前交集实现风险**：processRuleMatchData第一次MIXED保存整组，后续仅把已存在元素重新add，未删除后续组未命中的元素，所以多个交集组并不真正缩小到数学交集。并集用addAll；交/并集合均非空时再取两者交集，否则保留非空集合。应按当前行为描述，业务期望严格交集另列风险待修。

商品关系变更集有数据时本地scheduleStatus设1；若sendToEs=true且变更数量<5000或时间严格在00:00:00与07:59:59之间，按5000分批直接调用本地ToEsV2Service，否则记录operatorTime等待后续处理。标品变更直接调用该Service；无变更也更新coverCount/status。scheduleStatus为0处理中、1完成、2失败，这不是ES读回确认。

CC pushActiveTag是另一发布入口：拒绝已发布或无商品关系，条件满足则事务内设发布中、afterCommit发投影消息，否则设等待发布。不能把关系圈选消费都写成“先发送统一ES MQ”。

## 适用范围

- 包含：本卡明确列出的方法、配置声明和分支。
- 排除：其他同名服务的未读实现、外部运行状态、未指定的全局业务保证。

## 必要结果

本卡的分支、执行顺序及失败边界与源码一致；需要分别验证DB、缓存、消息和下游投影的实际结果。当前源码核验不代表运行验收完成。

## 代码证据

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/ItemActiveTagRelationInfoListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/activeTag/service/ItemActiveTagApiImpl.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/activeTag/service/ItemStoreActiveTagApiImpl.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/activeTag/service/ItemBaseActiveTagApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/activeTag/service/ItemActiveTagApiImpl.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/enums/ScheduleStatusEnum.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/enums/ActiveTagGroupTypeEnum.java`
- `item2/jzt-item-cc/jzt-item-infra/src/main/java/com/jzt/zhcai/item/activeTag/entity/ItemActiveTagRuleDO.java`
- `item2/jzt-item-cc/jzt-item-infra/src/main/java/com/jzt/zhcai/item/activeTag/entity/ItemActiveTagDO.java`

## 验证案例

见 [生命周期验证矩阵](../verification/lifecycle-cases.md) 的 `CB-ACTIVE-001` 场景。未运行的业务案例不得记为已通过。

## 异常与补偿

handle异常先写ERROR/failReason再重新抛出，外层除重消费恰为16仅日志外会重试；旧文“SQL失败不自动重试”错误。关系事务与状态/投影不是一体；时间窗口延迟、HashSet无稳定顺序及交集错误需专项验证。

## 当前代码风险

handle异常先写ERROR/failReason再重新抛出，外层除重消费恰为16仅日志外会重试；旧文“SQL失败不自动重试”错误。关系事务与状态/投影不是一体；时间窗口延迟、HashSet无稳定顺序及交集错误需专项验证。 责任待确认；需要指定输入与对应状态/消息证据复核，不计作已解决。

## 来源与冲突

- 当前源码为实现依据，GitNexus仅定位；旧版超出实现的描述已修订。
- 原正文/审校记录保存在v3.7.0基线和review历史；未提供业务人员确认，代码风险是否需改变行为待确认。
- 中间件未连接，物理DDL未查验，部署配置和调度执行未验证。

## 维护信息

- 最后核验：2026-09-19
- 关联规则：`CB-BRAND-001`、`CB-SC-001`、`CB-DICT-001`、`CB-JSP-001`、`CB-TAG-001`
- 关联需求：无
