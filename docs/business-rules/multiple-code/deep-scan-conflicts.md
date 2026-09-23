# multiple-code — 深度扫描冲突报告

生成时间：2026-06-22；2026-07-29 复核驳回 CONF-001
扫描范围：jzt-item-consumer（30 个 Handler 源文件、3 个 MQ Listener、2 个 API 实现类）
扫描文档：15 条规则卡、7 个生命周期文档

## 冲突摘要

原扫描完成 30 个 Handler 的字段级操作矩阵分析、3 个 MQ Listener 幂等性验证和自营/三方 API 差异对比。2026-07-12 增量审校曾认为逻辑删除 Redis Set 成员序列化与创建不一致；2026-07-29 复核发现 `stringRedisTemplate` 被 `RedisConfigure.commonInitSerilize()` 覆盖为 `GenericFastJsonRedisSerializer`，创建路径实际也是双层序列化，CONF-001 已驳回。2026-09-12 后续纠正历史“软删后保留正向关系”表述：当前逻辑删除执行正向 SREM，反向 Key 删除语句被注释；实际移除和投影结果未做运行验收。

历史 CR-001 已按设计驳回，CR-002 已修复，CONF-001 已驳回。2026-09-21 增量复核新增两项待办，见 CONF-002/003；下面旧 Handler 矩阵保留为 2026-06-22 历史记录，当前顺序以 README 与 MC-SYNC-002 为准。

| ID | 严重度 | 状态 | 结论 |
|---|---|---|---|
| CONF-001 | ~~中~~ 低 | ~~confirmed-risk~~ dismissed | 逻辑删除 SREM 序列化与创建一致（GenericFastJsonRedisSerializer 双层包裹）；当前代码移除正向成员、保留反向 Key，实际运行结果仍需核验 |
| CONF-002 | 中 | confirmed-risk | type2 渠道已按用户授权修复为待上架且清渠道原因；主表初始停售原因仍保留、创建ES移除状态字段，DataX/Kafka最终状态待联验；剩余差异保留，见MC-SHELF-001/MC-V-065/067 |
| CONF-003 | ~~中~~ 已修复 | resolved | 用户后续授权修复：聚合null QO补建从目标主表取类型/活动ID/机构，目标缺失明确失败；6项专项隔离单测通过，其他DB异常和运行重试未验，见MC-SYNC-001/MC-V-066/068 |

## Handler 操作矩阵（30 个 Handler × 5 种操作）

### 事务链（7 个 Handler + 1 个 Redis-in-tran）

| Handler | create | update | delete | recover | physicalDel |
|---|---|---|---|---|---|
| ItemStoreInfoHandler | MinApi.createDBStoreInfo | MinApi.updateDBStoreInfoState + updateDBItemStoreInfoNoDelete + 查 ioId/storeId/businessModel 回写 QO | 查 storeId/businessModel 回写 QO + MinApi.deleteDBStoreInfoState | 空 | 查 storeId/businessModel + MinApi.physicalDelDBItemStoreInfo |
| ItemStoreChineseDrugRatioHandler | 委托 update | MinApi.updateDBItemRatio | MinApi.deleteDBItemRatio | 空 | MinApi.physicalDelDBItemRatio |
| ItemStoreInfoActiveHandler | MinApi.createDBItemStoreInfoActive | MinApi.updateDBItemStoreInfoActive | MinApi.deleteDBItemStoreInfoActive | 委托 update | MinApi.createDBItemStoreInfoActiveDel + physicalDelDBItemStoreInfoActive |
| ItemStoreInfoExtHandler | 委托 update | MinApi.createOrUpdateDbItemStoreInfoExt | 空 | 空 | MinApi.physicalDelDbItemStoreInfoExt |
| ItemStoreChannelStatusAndStopSaleLogHandler | MinApi.createDBItemStoreChannelStatusAndStopSaleLog | 空 | 空 | 空 | MinApi.physicalDelDBItemStoreChannelStatusAndStopSaleLog |
| ItemOnOffShelfInfoHandler | MinApi.createDBItemOnOffShelfInfo | 空 | 空 | 空 | MinApi.physicalDelDBItemOnOffShelfInfo |
| **RedisItemStoreInfoActiveRelationHandler** | **Redis SADD + SET** | **Redis SADD + SET** | **Redis SREM** | 空 | **Redis SET del key** |
| ItemStoreInfoActiveExtendHandler | MinApi.createDBItemStoreInfoActiveExtend | MinApi.updateDBItemStoreInfoActiveExtend | 空 | 空 | MinApi.physicalDelDBItemStoreInfoActiveExtend |

**关键发现**：
- `ItemStoreInfoHandler.update/delete/physicalDel` 会修改 QO 对象的 `storeId`/`businessModel`/`groupId`，后续 Handler 依赖这些值。
- `RedisItemStoreInfoActiveRelationHandler` 操作 Redis 但被配置在事务链中（第 7 位），DB 事务回滚时 Redis 操作不回滚。

### 非事务链（15 个 Handler）

| Handler | create | update | delete | recover | physicalDel | 条件跳过 |
|---|---|---|---|---|---|---|
| ItemStoreSaleAreaDetailHandler | MinApi.createDB | MinApi.updateDB | MinApi.deleteDB | 空 | MinApi.physicalDelDB | saleAreaSign==null/0 跳过；update 时 limitSaleSign==3 且 isRestrict==1 跳过 |
| ItemStorageHandler | MinApi.createDB | MinApi.updateDB | 空 | 空 | MinApi.physicalDelDB | **自营和合营跳过**（仅三方执行） |
| ItemStorageGradeHandler | MinApi.createDB | MinApi.updateDB | MinApi.deleteDB | 空 | MinApi.physicalDelDB | 无（原 businessModel 判断已注释） |
| ItemStorePriceHandler | MinApi.createDB | MinApi.updateDB | 空 | 空 | MinApi.physicalDelDB | **自营和合营跳过**（仅三方执行） |
| ItemMedicalInsuranceSettingHandler | MinApi.createDB | MinApi.updateDB | 空 | 空 | MinApi.physicalDelDB | 无 |
| ItemStoreSaleClassifyRefHandler | MinApi.createDB | MinApi.updateDB | MinApi.deleteDB | 空 | MinApi.physicalDelDB | 无 |
| ItemStoreFileHandler | MinApi.createDB | MinApi.updateDB | 空 | 空 | MinApi.physicalDelDB | 无 |
| MultipleItemBrandRefHandler | MinApi.createDB | MinApi.updateDB | 空 | 空 | MinApi.physicalDelDB | 无 |
| ItemRestrictHandler | MinApi.createDB（仅 restrictSign==1/3） | MinApi.updateDB | 空 | 空 | MinApi.physicalDelDB | create 条件跳过 |
| ItemForbidRecordHandler | MinApi.createDB | MinApi.updateDB | 空 | 空 | MinApi.physicalDelDB | 无 |
| ItemOutBoundLimitHandler | MinApi.createDB | MinApi.updateDB | 空 | 空 | MinApi.physicalDelDB | 无 |
| ItemBackLimitHandler | MinApi.createDB | MinApi.updateDB | 空 | 空 | MinApi.physicalDelDB | 无 |
| ItemCannotPutonReasonNoTranHandler | MinApi.createOrUpdateDB | MinApi.createOrUpdateDB | 空 | 空 | MinApi.physicalDelDB | 无 |
| ItemDailyPriceRangeHandler | MinApi.createDB | MinApi.updateDB | 空 | 空 | MinApi.physicalDelDB | 无 |
| ItemActiveLimitHandler | MinApi.addItemActiveLimit（仅 limitSaleSign==3） | MinApi.addItemActiveLimit（limitSaleSign==3 且 isRestrict!=1） | **直接使用 Mapper** itemActiveLimitMapper.del | 空 | **直接使用 Mapper** itemActiveLimitMapper.physicDel | 多条件跳过 |

**关键发现**：
- 非事务链统一采用 catch-then-log 模式，单 Handler 失败不中断后续。
- `ItemStorageHandler` 和 `ItemStorePriceHandler` 跳过自营/合营，仅三方执行。
- `ItemStorageGradeHandler` 原有 businessModel 判断代码已被注释，全模式执行。
- `ItemActiveLimitHandler` 直接使用 Mapper 而非全部通过 MinApi，是唯一混用直接 Mapper 调用的非事务 Handler。

### Redis 链（3 个 Handler）

| Handler | create | update | delete | recover | physicalDel |
|---|---|---|---|---|---|
| RedisItemStoreInfoActiveCreateHandler | 委托 delete | 委托 delete | 5 个 Redis 刷新：forbidRecord + restrict + price + storage + medicalInsurance | 空 | 空 |
| RedisItemCannotReasonHandler | 委托 update | MinApi.updateRedisItemCannotPutonReason | MinApi.deleteRedisItemCannotPutonReason | 空 | 委托 delete |
| RedisItemStoreInfoActiveRelationHandler（事务链内） | SADD + SET | SADD + SET | SREM | 空 | SET del key |

**注意**：RedisItemStoreInfoActiveCreateHandler 将 create/update 统一委托给 delete，5 个 Redis 刷新操作各自独立 try-catch。

### ES 链（5 个 Handler）

| Handler | create | update | delete | recover | physicalDel |
|---|---|---|---|---|---|
| EsItemStoreSearchHandler | MinApi.createESItemStoreSearch | 委托 delete | MinApi.updateESItemStoreSearch | MinApi.recoverESItemStoreSearch | MinApi.bakESItemStoreSearch + physicalDelESItemStoreSearch |
| EsItemStoreCategoryHandler | 委托 delete | 委托 delete | MinApi.updateESItemStoreSaleClassifyRef | 空 | 空 |
| EsItemPlatformCategoryHandler | 委托 delete | 委托 delete | MinApi.updateESItemPlatformCategory | 空 | 空 |
| EsItemSalesHandler | 委托 update | MinApi.updateESItemSalesTime | 空 | 空 | 空 |
| EsItemStorePriceOnlyHandler | 空 | MinApi.updateESItemStorePriceOnly（**无 try-catch**） | 空 | 空 | 空 |

**关键发现**：
- `EsItemStorePriceOnlyHandler` 是唯一不在主链中、由 `esPrice()` 独立调用的 Handler，且无 try-catch，异常直接传播。
- `EsItemStoreSearchHandler.physicalDel` 先备份（bakES）再删除，与 `ItemStoreInfoActiveHandler.physicalDel` 的审计备份模式一致。

## MQ 幂等性分析

### 自营创建 Listener

- **消费模式**：ORDERLY（有序消费，同 partition 顺序保证）
- **线程**：consumeThreadMax=4, consumeThreadNumber=4
- **重试**：MAX_RETRY_TIMES=3，超过后仅 warn 日志，消息被消费（不进入死信队列）
- **时间戳校验**：已注释（L62-66）
- **幂等机制**：DB 层通过 `getListWithDeleteByOriginalItemStoreIds` 查询现有关系区分新增/更新
- **风险**：ORDERLY 消费保证同 partition 顺序，但若 partition 路由变化或消息跨 partition，无应用层乱序保护

### 三方创建 Listener

- **消费模式**：ORDERLY
- **线程**：consumeThreadMax=4, consumeThreadNumber=4
- **重试**：MAX_RETRY_TIMES=3
- **时间戳校验**：已注释（L62-66）
- **幂等机制**：同自营，DB 层查询区分新增/更新
- **额外保护**：`ItemStoreThirdCreateApiImpl.handActive()` 在执行前检查原品是否仍存在

### 聚合投影 Listener

- **消费模式**：默认并发消费（非 ORDERLY）
- **线程**：consumeThreadMax=1, consumeThreadNumber=1（单线程，隐式串行）
- **重试**：MAX_RETRY_TIMES=16（最多重试）
- **幂等机制**：依赖底层各 syncXxx 方法的 UPSERT 语义

## 已确认风险

### ~~CONF-001 [P1] 逻辑删除 Redis 正向关系可能残留~~ `dismissed`

**现象**：创建/更新关系时使用 `JSON.toJSONString(dto)` 写入 `ITEM_ORIGINAL_ACTIVE_RELATION` Set；逻辑删除时使用 `JSON.toJSONString(JSON.toJSONString(dto))` 作为 SREM 成员，表面上序列化层级不同。

**驳回原因**：`stringRedisTemplate` 被 `RedisConfigure.commonInitSerilize()` 覆盖 value serializer 为 `GenericFastJsonRedisSerializer`（L147-153），创建路径 `opsForSet().add(key, JSON.toJSONString(dto))` 经 serializer 后实际也是双层序列化，与删除路径 `raw sRem + JSON.toJSONString(JSON.toJSONString(dto))` 格式一致。2026-09-12 已纠正旧口径：逻辑删除执行正向 SREM，保留的是反向 Key；不能从此前描述推断正向成员保留。

**处置**：已驳回，不作为风险跟踪。

### ~~CR-001 [P0] Redis/DB 事务不一致~~ `dismissed`

**现象**：事务链第 7 位 `RedisItemStoreInfoActiveRelationHandler` 的 Redis 操作不受 `@Transactional` 保护。

**触发场景**：
1. Handler 链执行到第 7 位，Redis SADD/SET 成功
2. 第 8 位 `ItemStoreInfoActiveExtendHandler` 抛异常
3. Spring `@Transactional` 回滚 DB 操作
4. Redis 中的正向关系（`ITEM_ORIGINAL_ACTIVE_RELATION`）和反向关系（`ITEM_ACTIVE_ORIGINAL_RELATION`）残留

**处置**：**设计如此**。Redis/DB 不一致时根据日志人工处理，补偿入口 `refreshRedisActiveRelation` 可从 DB 重建 Redis 关系集合。

### ~~CR-002 [P2] 三方日志前缀错误~~ `resolved`

**现象**：`ItemStoreThirdCreateApiImpl` 中 `sendResultMQ` 和 `sendResultMQToOrder` 的 warn 日志前缀误写为“一品多码-自营-”。

**精确位置**：
- L715：`log.warn("一品多码-自营-创建活动品后通知营销MQ，数据错误{},", qo1)` — 应为“一品多码-三方-”
- L734：`log.warn("一品多码-自营-创建活动品后通知订单MQ，数据错误{},", qo1)` — 应为“一品多码-三方-”
- L727：`log.error("一品多码-三方-创建活动品后通知营销MQ，发送错误{},", qo1, e)` — 正确
- L746：`log.error("一品多码-自营-创建活动品后通知订单MQ，发送错误{},", qo1, e)` — 应为“一品多码-三方-”

**处置**：**已修复**。4 处日志前缀已全部统一为“一品多码-三方-”。

## 代码证据路径验证

### 规则卡路径（29 个唯一路径，全部存在）

继承自正式目录 deep-scan-conflicts.md 的 29 个路径验证结果，本次扫描未新增规则卡路径，所有既有路径保持有效。

### 本次扫描新增源码路径

| 路径 | 扫描内容 | 状态 |
|---|---|---|
| `jzt-item-consumer/.../handle/tran/ItemStoreInfoHandler.java` | 字段级 R/W 分析 | 存在 |
| `jzt-item-consumer/.../handle/tran/ItemStoreChineseDrugRatioHandler.java` | 字段级 R/W 分析 | 存在 |
| `jzt-item-consumer/.../handle/tran/ItemStoreInfoActiveHandler.java` | 字段级 R/W 分析 | 存在 |
| `jzt-item-consumer/.../handle/tran/ItemStoreInfoExtHandler.java` | 字段级 R/W 分析 | 存在 |
| `jzt-item-consumer/.../handle/tran/ItemStoreChannelStatusAndStopSaleLogHandler.java` | 字段级 R/W 分析 | 存在 |
| `jzt-item-consumer/.../handle/tran/ItemOnOffShelfInfoHandler.java` | 字段级 R/W 分析 | 存在 |
| `jzt-item-consumer/.../handle/tran/ItemStoreInfoActiveExtendHandler.java` | 字段级 R/W 分析 | 存在 |
| `jzt-item-consumer/.../handle/notran/*.java`（15 个文件） | 字段级 R/W 分析 | 存在 |
| `jzt-item-consumer/.../handle/redis/*.java`（3 个文件） | 字段级 R/W 分析 | 存在 |
| `jzt-item-consumer/.../handle/es/*.java`（5 个文件） | 字段级 R/W 分析 | 存在 |
| `jzt-item-consumer/.../rocketmq/consumer/core/ItemStoreInfoActiveSelfCreateMQListener.java` | 幂等性分析 | 存在 |
| `jzt-item-consumer/.../rocketmq/consumer/core/ItemStoreInfoActiveThirdCreateMQListener.java` | 幂等性分析 | 存在 |
| `jzt-item-consumer/.../rocketmq/consumer/nocore/AggMultiPleCodeListener.java` | 幂等性分析 | 存在 |

## 规则卡结构完整性

全部 15 条规则卡均包含 v1 标准的全部 9 个必要节（继承自正式目录扫描结果）。本次扫描未修改规则卡内容。

## 扫描方法

1. 逐文件读取全部 30 个 Handler 源文件（tran 7 + notran 15 + redis 3 + es 5）
2. 提取每个 Handler 在 create/update/delete/recover/physicalDel 中的方法调用和条件分支
3. 读取 3 个 MQ Listener 源文件，分析消费模式、重试策略和幂等保护
4. 对比自营/三方 API 实现的 `handActive()`、`sendResultMQ()`、`sendResultMQToOrder()` 方法
5. 验证所有源码路径存在性

## 结论

本报告记录既有深度扫描结果，本次未重做全部业务流程核验。CONF-001 序列化风险已驳回（GenericFastJsonRedisSerializer 使创建/删除序列化一致）；2026-09-12 清理旧“软删保留正向关系”口径，当前逻辑删除执行正向 SREM、保留反向 Key。历史 Redis/DB 事务不一致的处置和三方日志前缀修复记录保持；不据此宣称运行环境最终一致性已验证。
