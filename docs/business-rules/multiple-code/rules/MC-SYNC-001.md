# MC-SYNC-001 原品变更按声明的投影类型同步活动品

## 状态

有效。

## 规则

原品变化时，上游只声明变化维度，不直接散写活动品数据。系统通过 `AggMultiPleCodeEvent.types` 指定投影方法，并由统一消费者依次执行。

发送前通过 `getActiveItemStoreIds` 读取 Redis 正向关系 Set。返回集合为空时，`AggMultiPleCodeRocketService.send` 直接返回成功且不发送聚合消息；这是缓存查询结果，不能据此证明 DB 没有活动关系。该查询没有逐条回查 DB 删除态或有效期；集合非空即允许发送，消费时各投影再按其查询逻辑处理。

## 适用范围

原品主数据、扩展、库存、价格、限购、限销、商圈、文件、禁退、不可售等 `MultipleCodeSyncApiImpl.syncXxx` 入口。

## 必要投影

以 `types` 为唯一当前代码依据。每个入口必须核验它声明的 DB、Redis、ES 或 Kafka 组合，不能默认所有投影都会执行。

### 注册证审核解除不可售（2026-09-14）

`ItemRegistrationUnqualifiedAuditApiImpl#forbidRedis` 被人工审核成功 `auditSuccess` 和 OCR 自动审核成功 `autoAuditLicense` 共用。原品删除注册证不可售记录后，在事务 `afterCommit` 中调用 `ItemStoreForbidApi#syncForbidToRedisByItemStoreIds`，为实际受影响的每个原品发送可售缓存刷新消息，并调用 `syncActiveItemStoreForbidRecord`，追踪标识为 `registrationAuditSuccess`。批量解除时覆盖命中的全部原品，不仅当前审核单的商品；回滚不执行该回调。

活动品聚合消息按顺序声明 `UPDATE_DB_ITEM_ITEM_STORE_FORBID_RECORD`、`UPDATE_REDIS_ITEM_ITEM_STORE_FORBID_RECORD`。Consumer 先删除目标活动品的商品级不可售记录，再复制原品当前仍有效的商品级不可售记录（不限定 `non_sale_type`）；原品无记录时只清除旧记录。随后给活动品发送 `opType=3` 的 `ItemStorageToRedisEvent`，重新计算可售状态。原品保留的平台不可售仍会复制，不能把审核通过解释为活动品强制可售，也不能把原品 Redis 刷新解释为活动品 DB 已同步。

单元验证只覆盖审核成功后置处理、提交/回滚回调及真实公共服务的消息组装；活动关系缓存、Consumer 落库和 Redis 结果需运行环境验收。案例见 `MC-V-048` 至 `MC-V-050`。

## 代码证据

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/service/impl/ItemStoreInfoActiveMinApiImpl.java#ItemStoreInfoActiveMinApiImpl#updateDBItemStoreInfo`：主表扩散及原品缺失分支
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/service/impl/ItemStoreInfoActiveMinApiImpl.java#ItemStoreInfoActiveMinApiImpl#updateDBItemStoreInfoNoDelete`：保留目标身份及独立状态
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/service/impl/ItemStoreInfoActiveMinApiImpl.java#ItemStoreInfoActiveMinApiImpl#createOrUpdateDbItemStoreInfoExt`：已有扩展更新及空 QO 从目标主表补建

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/registration/service/ItemRegistrationUnqualifiedAuditApiImpl.java#ItemRegistrationUnqualifiedAuditApiImpl#forbidRedis`：审核解除不可售后提交事务再通知原品及活动品
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/base/service/ItemStoreForbidApiImpl.java#ItemStoreForbidApiImpl#syncForbidToRedisByItemStoreIds`：原品 Redis 与活动品聚合消息共同入口
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/service/impl/ItemStoreInfoActiveMinApiImpl.java#ItemStoreInfoActiveMinApiImpl#updateDBItemStoreForbidRecord`：活动品不可售全量重建
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/service/impl/ItemStoreInfoActiveMinApiImpl.java#ItemStoreInfoActiveMinApiImpl#updateREDISItemStoreForbidRecord`：逐活动品发送可售刷新消息

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/service/impl/ItemStoreInfoActiveMinApiImpl.java#ItemStoreInfoActiveMinApiImpl#getActiveItemStoreIds`：直接读取 Redis 正向集合
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/common/rocketmq/producer/AggMultiPleCodeRocketService.java#AggMultiPleCodeRocketService#send`：CC 发送前的缓存判空
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/multiplecode/ItemStoreInfoActiveMinApiImpl.java#ItemStoreInfoActiveMinApiImpl#getActiveItemStoreIds`：CC 同样从 Redis 读取

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/service/impl/MultipleCodeSyncApiImpl.java`：各 `syncXxx`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/multiplecode/MultipleCodeSyncApiImpl.java`：对外 Dubbo `syncXxx`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/producer/AggMultiPleCodeRocketService.java`：`send`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/AggMultiPleCodeListener.java`：`onMessage`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/service/impl/ItemStoreCreateApiImpl.java`：`aggMultiPleCodeHandle`
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/multiplecode/dto/ActiveHandleTypeEnum.java`：`getMethodName`

## 验证案例

- **Given** 一个原品关联两个有效活动品，并触发价格同步入口。
- **When** 聚合消息被消费。
- **Then** 对两个活动品执行该入口声明的价格 DB/Redis 等投影，不执行未声明的无关维度。

- **Given** 原品的 Redis 正向关系集合为空（包括缓存缺失）。
- **When** 调用任一 `syncXxx`。
- **Then** 生产者不发送 `ITEM_AGG_MULTIPLE_CODE_TOPIC`，调用返回成功；若 DB 有关系，需先核验缓存缺失，不能判为没有目标。

## 异常与补偿

异常逃出反射方法时终止本消息剩余投影；Listener在reconsumeTimes恰好16时仅告警，其他值重抛。具体投影已自行捕获的异常不会到Listener；可使用 `MC-COMP-001` 按原品和投影类型重放。

## 来源与冲突

- 代码行为：事件组装、Topic 和反射调度已核验。
- 业务人员口径：本轮未提供新增口径。
- 需求文档：多个历史 Spec 对具体维度有补充，不能替代当前 `types`。
- 冲突：未发现已知冲突。

## 维护信息

- 最后核验：2026-09-21（Codex增量源码审校；具体范围见本轮报告；未执行业务/运行验收）
- 关联规则：`MC-ENTRY-001`、`MC-COMP-001`、`MC-CONS-001`
- 关键 Topic：`ITEM_AGG_MULTIPLE_CODE_TOPIC`

## 商品裂变扩散补充（2026-09-21，当前源码）

`ItemStoreCreateApiImpl#aggMultiPleCodeHandle` 按事件 types 将原始目标列表交给下游，不在公共入口查询商品或规则、不统一过滤 type2。扩展投影通过反射显式传入 `null` 创建 QO。

`ItemStoreInfoActiveMinApiImpl#updateDBItemStoreInfo` 与 `updateDBItemStoreInfoNoDelete` 复制原品主表后恢复目标 isDuplicate、activeId 和独立上下架字段，不新增裂变下架联动；这两个方法当前也没有有效价格规则过滤，不能将此前测试描述中的“下游过滤无效规则”视为实现事实。原品不存在时，前者按活动品 ID 批量软删，后者不执行该删除分支。

已有扩展行更新时保留目标类型、activeId及ioId/ioName。缺失扩展补建时：创建QO非空则先归一类型并使用创建QO身份；聚合传null时按每个目标商品主表补全类型、activeId及ioId/ioName，其他扩展属性复制原品。目标主表缺失抛ItemException，不回退成原品身份。

2026-09-21 用户后续授权修复CONF-003，空QO解引用已消除，6项专项隔离单测及两项修复联合12项回归通过。本方法本身仍未包整体事务，已有行可能先更新；数据库异常或目标缺失仍会中断余下types，沿既有Listener重试。价格取价、加价及价格投影仍由价格能力维护。验证见[修复记录](../verification/fission-extension-null-qo-2026-09-21.md)。

### 扩展补建决策表

| 场景 | 身份与机构来源 | 结果及边界 |
|---|---|---|
| 已有目标扩展 | 已有扩展的isDuplicate/activeId/ioId/ioName | 更新原品属性，保留目标身份 |
| 缺失扩展、创建QO非空 | 创建QO；null创建类型归一1 | 创建路径兼容type1/type2 |
| 缺失扩展、创建QO为空 | 每个目标商品主表 | 补建正确身份，不解引用空QO；成功后可继续余下types |
| 缺失扩展且目标主表缺失 | 不伪造身份 | 抛ItemException，进入既有异常/重试路径；可能此前已部分写入 |
| 原品无扩展 | 无 | 不补建，沿用返回true |
