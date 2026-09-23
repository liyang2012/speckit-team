# 活动删除

## 触发条件与入口

- `DELETE_ACTIVITY(64)`：逻辑删除整个活动。来自营销 MQ 或 `autoDeleteActiveJobHandler` 定时任务。
- `PHYSICAL_DELETE_ACTIVITY(128)`：物理清理已删除活动品数据。来自营销 MQ 或 `autoPhysicalDeleteActiveJobHandler` 定时任务。

## 核心业务对象

| 对象 | 标识 | 当前职责 |
|---|---|---|
| 活动 ID + 活动类型 | `activeId` + `activeType` | 定位活动关系记录 |
| 逻辑删除处理类型 | `ActiveCreateTypeEnum.DELETE` | 标记删除，保留记录 |
| 物理删除处理类型 | `ActiveCreateTypeEnum.PHYSICAL_DEL` | 归档后清理所有数据 |

## 正常处理过程

### 逻辑删除（`DELETE_ACTIVITY` -> `deleteAllActiveByActiveId`）

1. 设置 `activeCreateType = DELETE`，`isDelete = 1`，`activeState = 2`。
2. **分批策略**：每次查询 500 条，基于 `infoActiveId` 游标分页（避免深分页性能问题）。
3. 查询条件：`activeId` + `activeType`，排除已删除记录。
4. 每条记录进入 `handActive` 完整四阶段删除链：
   - **事务链**：`ItemStoreInfoHandler.delete`（查 DB 回写 storeId/businessModel -> 逻辑删除主表 `is_delete=1`）、`ItemStoreInfoActiveHandler.delete`（关系表 `is_delete=1`, `active_state=2`）、`RedisItemStoreInfoActiveRelationHandler.delete`（对正向关系执行 SREM；创建和删除的成员序列化层级一致，反向 Key 删除语句被注释，Redis 异常由 Handler 捕获）
   - **非事务链**：`ItemStoreSaleAreaDetailHandler.delete`（删除商圈）、`ItemActiveLimitHandler.delete`（`itemActiveLimitMapper.del`）
   - **Redis 链**：`RedisItemStoreInfoActiveCreateHandler.delete`（刷新 5 个缓存维度）、`RedisItemCannotReasonHandler.delete`
   - **ES 链**：`EsItemStoreSearchHandler.delete`（更新 ES 文档删除标记）

### 物理删除（`PHYSICAL_DELETE_ACTIVITY` -> `handlePhysicalDeleted`）

1. 设置 `activeCreateType = PHYSICAL_DEL`。
2. 从消息 `storeMap.delItemStoreId` 查询包含已删除数据的活动关系（`getActiveInfosWithDeletedByOriginalItemStoreIds`）。
3. 每条记录进入 `handActive` 完整四阶段物理删除链：
   - **事务链**：`ItemStoreInfoHandler.physicalDel`（物理删除 `item_store_info`）、`ItemStoreInfoActiveHandler.physicalDel`（**先写删除备份表 `item_store_info_active_del`，再物理删除关系表**，审计保护）、`ItemStoreInfoExtHandler.physicalDel`、`ItemStoreChannelStatusAndStopSaleLogHandler.physicalDel`、`ItemOnOffShelfInfoHandler.physicalDel`、`RedisItemStoreInfoActiveRelationHandler.physicalDel`（SET `ITEM_ACTIVE_DEL` key）、`ItemStoreInfoActiveExtendHandler.physicalDel`
   - **非事务链**：逐 Handler 物理删除关联表数据（15 个 Handler 各自的 `physicalDel` 方法）
   - **Redis 链**：`RedisItemStoreInfoActiveCreateHandler.physicalDel` 对 `activeItemStoreId` 独立清理价格、库存、医保三类 Redis 投影；失败仅记录维度并继续，限购及禁售/可售共享 Hash 不处理。
   - **ES 链**：`EsItemStoreSearchHandler.physicalDel`（**先备份 ES 文档到 `ES_ITEM_STORE_BAK_INDEX`，再物理删除**）

## 状态变化与必要结果

| 表面 | 逻辑删除结果 | 物理删除结果 |
|---|---|---|
| `item_store_info_active` | `is_delete=1`, `active_state=2` | 物理删除记录 |
| `item_store_info_active_del` | 不操作 | 从主表归档到此表（审计） |
| `item_store_info` | `is_delete=1` | 物理删除 |
| 15 张关联表 | 部分 Handler 有 delete 逻辑 | 全部 `physicalDel` |
| Redis 正向关系 | 尝试 SREM；必须实查成员是否移除 | SET `ITEM_ACTIVE_DEL` 标记；不代表清理所有关系 Key |
| Redis 业务缓存 | 5 个维度刷新 | 价格 Key、库存 Key、医保 Key 按活动品 ID 清理；限购及禁售/可售共享 Hash 不处理 |
| ES 搜索索引 | 更新删除标记 | 先备份再物理删除 |

## 失败表现

- 删除类型与其他位混合时记录告警，删除分支优先并返回。
- 单个 `handActive` 事务失败不会在 `deleteAllActiveByActiveId` 中主动抛出，需从日志和残留数据识别。
- 历史 `CONF-001` 的创建/删除序列化层级风险已驳回。SREM 的运行结果仍需实查：Handler 捕获 Redis 异常，且未核验实际移除数；不能用该历史误报或方法正常返回证明成员是否移除。
- 非事务、Redis 或 ES 失败可能留下部分投影。
- 物理删除中事务链 Handler 返回 false 会抛 `ItemException`，但外层 try-catch 可能吞掉。
- 三类 Redis 缓存中任一维度失败不会阻断其余维度或 ES 物理删除；必须用活动品 ID、失败维度和应用日志定位后补偿。

## 补偿路径

- 过期活动逻辑删除：`autoDeleteActiveJobHandler`。查询 `active_end_date <= now() - 10min` 且 `active_state IN (0,1)` 的记录。通过 `processedKeys` 防止同一活动重复发 MQ。
- 历史三类 Redis 缓存补偿：人工执行 `cleanupPhysicalDeletedActiveCacheJobHandler`，从 `item_store_info_active_del` 以 `info_active_del_id` 键集分页读取历史记录。`{}` 默认每页 100，`batchSize` 允许 1–500；每次扫描启动时可见全量历史，单维度失败以成功摘要加失败明细返回。
- 删除 30 天后的物理清理：`autoPhysicalDeleteActiveJobHandler`（天数可由方法参数覆盖），查询 `is_delete=1 AND active_state=2 AND active_end_date <= now() - days`，按 `activeId-activeType-storeId` 分组发送 MQ。
- 局部投影缺失按规则使用重放或 Redis 修复。

## 并发、顺序与幂等

- 逻辑删除按游标分页分批处理，不依赖 offset，重复执行不会重复处理已删除记录。
- 物理删除查询"包含已删除"的关系记录，已物理删除的记录不会再次命中。

## 关联规则

`MC-DEL-001`、`MC-DEL-002`、`MC-CONS-001`

## 代码证据

- `ItemStoreSelfCreateApiImpl#deleteAllActiveByActiveId`：逻辑删除分批处理
- `ItemStoreSelfCreateApiImpl#handlePhysicalDeleted`：物理删除入口
- `ItemStoreThirdCreateApiImpl#deleteAllActiveByActiveId`：同上（三方）
- `ItemStoreThirdCreateApiImpl#handlePhysicalDeleted`：同上（三方）
- `ItemStoreInfoActiveMinApiImpl#jobAutoDeleteActive`：过期活动自动逻辑删除
- `ItemStoreInfoActiveMinApiImpl#jobAutoPhysicalDeleteActive`：过期已删除活动自动物理清理
- `ItemStoreInfoActiveMinApiImpl#createDBItemStoreInfoActiveDel`：归档到备份表
- `ItemStoreInfoActiveHandler#physicalDel`：先写备份表再物理删除
- `EsItemStoreSearchHandler#physicalDel`：先备份 ES 文档再物理删除
- `RedisItemStoreInfoActiveCreateHandler#physicalDel`：活动品三类 Redis 缓存清理入口
- `ItemStoreInfoActiveMinApiImpl#cleanupPhysicalDeletedActiveCacheHistory`：历史键集分页补偿


## 自营商品裂变专属删除与共享物理清理（2026-09-21）

`/item/store/fission/delete` 通过 CC 专属方法处理，与营销64消息分开：同商品规则锁内开启 REQUIRES_NEW 事务，检查店铺、自营/type2 和待上架1或已下架2；主表条件软删、关系软删及规则失效均要求影响行符合预期，否则抛异常回滚。商品已删除时先校验归属再幂等返回；商品查不到时直接幂等返回。

事务提交后按真实关系的 activeId/activeType/activeItemStoreId 构造双层序列化成员并 raw SREM 正向 Set，保留反向 Key；随后发送 Kafka `JZZC_ITEM_BASE` 的 is_delete=1/shelf_status=2 局部更新。Redis 与 Kafka 各自 catch，前者失败仍尝试后者，不能以返回成功断定 ES 已下线。

共享 PHYSICAL_DEL 事务链新增第5位 `ItemStorePriceActiveRuleHandler`：按活动品 ID 删除 `item_store_price_active_rule`，不限定类型或有效状态；SQL 异常抛出，后续阶段不执行，零行返回不报错。其他物理删除、备份及缓存边界仍见 `MC-DEL-002`。
