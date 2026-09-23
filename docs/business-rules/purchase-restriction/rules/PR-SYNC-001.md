# PR-SYNC-001 限购写入、投影与修复边界

## 状态

有效。最后核验：2026-09-19（Codex 当前源码审校；未执行业务运行验收）。

## 规则

新明细 batchAddRestrictRecord 在本地事务内删旧插新并构造日志对象，**没有把这些日志对象写入数据库日志表**；afterCommit 顺序发送ES日志→裂变品→HasRestricted事件→runtime增量。普通ERP入口同样事务删旧插新，先按ERP主键删旧再验证商品，只接纳自营；isInit!=0只省略新增ID的runtime通知，被删ID仍通知，活动品和Has事件仍发送。ERP总量入口按主键/维度2比较事件时间，严格小于旧值才跳过，空或相等可接受；删旧在商品资格验证前，没有额外锁保证并发版本次序。

batchDeleteRestrictRecord没有方法事务，逻辑删除后发ES日志→runtime→活动品→Has事件；DTO空判定先解引用存在空参异常。各后置发送失败不会撤回已提交DB。新明细查询和旧表投影并行存在，HasRestrictedListener按PR-QUOTA-001的八字段重新聚合，先写旧表，再订单消息、Kafka标记、SyncRestrictToEs。订单消息为日周月六字段+timeRangeCountList，不含单笔数量；订单Redis内部消费未在本工作区验证。

SyncRestrictToEsListener读旧主表并调用Consumer本地步长API，写额度、范围、步长和客户关系Kafka投影。旧表无记录时直接返回，不主动清理ES旧字段；客户集合按记录数小于500拼接，达到500写空集合文本但hasCustRelation保持真。空普通数字归0、字符串归空串再发送，不能把发送成功等同ES落地。

runtime全量与增量监听均广播，nameServer为rocketmq.core.name-server。全量捕获totalEnabled和北京时间当天，按相同开关查询maxID/count，2000每页、ceil(count/2000)+2硬上限，原始页推进；排除已删除、非法维度、已过结束日，保留未来开始与空结束日。公平buildLock串行化构建/增量，完整store/snapshot/appliedTotalEnabled在共享写锁下一次发布，查询持读锁；失败保留上次成功状态。

增量去重后每500ID回查，未初始化会抛错；无效/缺失记录移除recordMap，旧bitmap ID可残留并在查询跳过；有效已存在ID跳过，不更新其字段，适配删旧插新主键协议。发布/应用前再验开关，变化则CONFIG_CHANGED丢弃并抛错。增量消息空或超过2000ID在监听器直接返回；重试与广播到齐不能凭注解保证。配置变更不自动等于runtime已更新。

补偿入口：Consumer runtime全量Job发广播；按商品Job查询包括已删行的关联ID，每1000重发增量。CC按商品ES接口发消息，全量ItemStoreInfoApi委派异步SyncTaskApiImpl，后者500游标扫描但历史while循环无固定页数上限，捕获异常只记日志。initHasRestricted只查询旧表七项周期/单笔额度非null的行置1，遗漏只有timeRangeCount的记录且不能清零；Consumer两个hasRestricted修复最多1000页×1000条，只重发Kafka，不修DB也不发订单消息。

旧表初始化明细的 initItemRestrictRecordJobHandler 服务体和XXL入口当前均被注释，不是可用补偿。已删明细物理清理按is_delete=1及更新时间，500游标/预先计数页数，异常被吞。总量到期任务按维度2、timeRangeCount非null、endDate<数据库当天选取，**SQL没有source=1条件**；逻辑删除后依次活动品→Has→runtime，没有全流程事务。

本地 ratio.ItemRatioApiImpl.batchEditItemRatio 先在另一个Bean事务内写导单系数/最小单位/起购，随后ES日志和多系统消息；系数变化才发ERP重算。Consumer ItemRatioSyncErpRestrictRecordListener重算source=1的orderCount及timeRangeCount（旧值×旧系数÷新系数向下取整），不重算day/week/month；无效系数分步保留原值。分批删旧插新无整体事务，随后runtime→活动品→Has，不能声称全部周期额度随系数一致。

## 适用范围

当前列明入口与当前源码；数据库、缓存、消息和下游投影的运行结果未验证。

## 必要结果

| 触发 | 当前结果 / 验收证据 |
|---|---|
| 新明细提交后日志发送失败 | DB已提交，后续通知可能未发送；逐项补偿 |
| runtime同ID字段被原地修改 | 增量对已存在有效ID跳过；须全量或删旧插新协议 |
| 总量结束日为昨天 | 构建排除、查询排除；物理释放须刷新或任务 |
| 只配置timeRangeCount | Has事件八项可置1；CC初始化七项SQL不覆盖 |
| 系数变更 | 单笔/时间段换算，周期额度未重算风险保持开放 |
| 修复/广播返回 | 只证明调用路径；需要逐实例与DB/ES/订单回查才可确认运行收敛 |

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictRecordApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemStoreInfoApiImpl.java#ItemStoreInfoApiImpl#syncRestrictIdToEs`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemStoreInfoApiImpl.java#ItemStoreInfoApiImpl#syncRestrictIdToEsByItemStoreId`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/SyncTaskApiImpl.java#SyncTaskApiImpl#syncRestrictToEs`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictApiImpl.java#ItemRestrictApiImpl#initHasRestricted`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/store/ItemRestrictMapper.xml`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/store/ItemRestrictRecordMapper.xml`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/ratio/service/ItemRatioApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/ratio/service/ItemRatioService.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/core/HasRestrictedListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/SyncRestrictToEsListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/ItemRatioSyncErpRestrictRecordListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/store/service/ItemRestrictApiImpl.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/store/service/ItemRestrictRecordRuntimeRefreshService.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/producer/ItemRestrictRecordRuntimeRefreshRocketService.java`
- `jzt-item-consumer/src/main/resources/mapper/store/ItemRestrictRecordMapper.xml`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/restrict/runtime/RestrictRecordRuntime.java`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/restrict/runtime/RestrictRecordRuntimeBuilder.java`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/common/rocketmq/consumer/ItemRestrictRecordRuntimeRefreshListener.java`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/common/rocketmq/consumer/ItemRestrictRecordRuntimeIncrementRefreshListener.java`

## 验证案例

上述必要结果是源码推导的验证预期；验证矩阵见 `../verification/lifecycle-cases.md`，未执行。

## 异常与补偿

异常后按对应ID/全量重放并逐实例验证；清理/全量ES吞异常，广播配置和外部Redis/ES未运行验收；风险保留。

## 当前代码风险

afterCommit通知链可中断；无事务删除与ERP系数重算可部分完成；事件等版本覆盖与并发无锁；到期任务未限制ERP source；初始化缺失；同ID增量跳过；has修复不写DB；旧表为空ES不清空；导单系数周期总量未重算。均为源码风险或运行待核验，未关闭。

## 来源与冲突

- 当前代码为本轮事实来源；业务人员口径未提供，不将未经确认的业务意图写成已满足要求。
- 文档旧描述不符处按当前实现修正；运行行为未验证。

## 维护信息

- 审校者：Codex；核验日期：2026-09-19；依据：当前源码。
- 责任 Owner / Reviewer：待指定；本轮审校者不替代维护责任人。

## 配置依赖

| 配置 Key | 源码默认值 | 生效条件 | 影响 | 证据引用 |
|---|---|---|---|---|
| itemRestrict.totalEnabled | false（见PR-QUOTA-001） | runtime构建/增量捕获 | 候选维度及发布前复核 | `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/restrict/runtime/RestrictRecordRuntimeBuilder.java` |
| rocketmq.core.name-server | 空串 | runtime两个监听器连接 | 实际broker未验证 | `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/common/rocketmq/consumer/ItemRestrictRecordRuntimeRefreshListener.java` |

以上仅为源码默认值，实际环境配置未验证。
