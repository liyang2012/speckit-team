# MC-DEL-002 物理删除必须与逻辑删除分离

## 状态

有效。

## 规则

逻辑删除使用 `DELETE_ACTIVITY(64)` 和 `ActiveCreateTypeEnum.DELETE`；物理删除使用 `PHYSICAL_DELETE_ACTIVITY(128)` 和 `ActiveCreateTypeEnum.PHYSICAL_DEL`。物理删除通过消息中的店铺分组和原品列表定位包含已删除数据的活动关系。

## 适用范围

自营和三方活动整体删除及过期数据清理。

## 必要投影

逻辑删除保留删除态关系；物理删除清理活动关系及 Handler 负责的活动品派生数据，ES 搜索文档先备份再删除。Redis 不是“无残留”：物理删除会保留 `ITEM_ACTIVE_DEL + activeItemStoreId` 删除标记；正向 Set 成员由逻辑删除路径执行 SREM 移除，物理删除不补做该 SREM。`MC-DEL-001` 的历史序列化层级风险已驳回，但删除链会捕获 Redis 异常，反向 Key 也由当前代码保留，必须按实际运行结果核验各类关系和标记。

从 2026-08-24 起，`RedisItemStoreInfoActiveCreateHandler#physicalDel` 还以
`activeItemStoreId` 为唯一目标清理三类活动品 Redis 投影：

- 价格：删除 `ItemStoreUtils.redisKey(activeItemStoreId)`。
- 库存：删除第二 Redis 的 `JzzcErpStorageTypeRedisKeyPrefixJZZC:<activeItemStoreId>`。
- 医保：删除 `MEDICAL_INSURANCE_SETTING_CACHE + PLATFORM_STORE + ':' + activeItemStoreId`。

三类维度在当前调用线程中按“价格、库存、医保”顺序独立执行；不得为该清理引入多线程、线程池或异步并行。空 Key 和重复执行视为成功，单维度失败只记录该活动品与失败维度，不得阻断后续 ES 物理删除。`originalItemStoreId` 仅用于日志和审计关联，禁止作为上述 Key 的目标。限购、禁售/可售共享 Hash 不在本规则本次变更范围，不读取 ES 备份文档补充 `branchId`、`erpNo` 或 `ioId`。

## 代码证据

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/handle/tran/ItemStorePriceActiveRuleHandler.java`：物理删除规则表，异常向事务外传播
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/pricestrategy/mapper/ItemStorePriceActiveRuleMapper.java`：`physicalDel` 按活动品 ID 删除价格规则

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/dto/ActivityMQType.java`：`DELETE_ACTIVITY`、`PHYSICAL_DELETE_ACTIVITY`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/self/service/impl/ItemStoreSelfCreateApiImpl.java`：`handleDeleteActivity`、`handlePhysicalDeleted`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/third/service/impl/ItemStoreThirdCreateApiImpl.java`：同名方法
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/service/impl/ItemStoreInfoActiveMinApiImpl.java`：`jobAutoPhysicalDeleteActive`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/handle/redis/RedisItemStoreInfoActiveCreateHandler.java`：`physicalDel`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/service/impl/ItemStoreInfoActiveMinApiImpl.java`：`cleanupPhysicalDeletedActiveCache`、`cleanupPhysicalDeletedActiveCacheHistory`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/xxljob/handle/XxlJobHandler.java`：`cleanupPhysicalDeletedActiveCacheJobHandler`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/handle/redis/RedisItemStoreInfoActiveRelationHandler.java`：逻辑删除调用 SREM，物理删除写 `ITEM_ACTIVE_DEL` 标记
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/redis/RedisConfigure.java`：关系创建路径采用 `GenericFastJsonRedisSerializer`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/handle/MultipleCodeHandleService.java`：事务与后续非事务、Redis、ES 阶段
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/handle/ConcreteHandlerConfig.java`：Redis 关系与业务缓存 Handler 的执行位置
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/handle/es/EsItemStoreSearchHandler.java`：ES 备份在物理删除调用之前

## 验证案例

- **Given** 待物理清理活动品存在 `item_store_price_active_rule`。**When** `PHYSICAL_DEL` 进入共享事务链。**Then** 第 5 位 Handler 按 `activeItemStoreId` 删除规则，未附加 `isDuplicate/status/isDelete` 条件；零行返回不报错，SQL 异常转为 `ItemException` 导致事务路径失败，后三阶段不执行。是否有真实物理约束或已清理完整仍需运行核验。

- **Given** 一批逻辑删除超过 30 天的活动品关系。
- **When** 物理删除 Job 产生 `mqType = 128` 的消息。
- **Then** 使用 `PHYSICAL_DEL` 清理对应数据，不把它当作普通逻辑删除再次处理；写入 `ITEM_ACTIVE_DEL` 标记，清理目标活动品的价格、库存、医保三类 Redis 投影，并核验 ES 已备份后删除。原品和未删除活动品的三类 Key 保持不变。

- **Given** `item_store_info_active_del` 中存在历史物理删除审计记录。
- **When** 运维人工执行 `cleanupPhysicalDeletedActiveCacheJobHandler`（`{}` 或 `batchSize=1..500`）。
- **Then** 任务按启动时count计算ceil(count/batchSize)页上限，以 `info_active_del_id` 键集分页扫描；未捕获maxId或数据库一致快照，不能保证并发变更时正好覆盖启动瞬间全量记录；单条或单维度失败仍完成扫描并以成功摘要输出有界失败活动品 ID 与维度，完整失败详情从应用日志定位。

## 异常与补偿

删除位与其他操作位混合时当前代码只告警并优先走删除分支。若上游要求混合语义，属于来源冲突，必须停止修改并确认。

历史补偿的非法参数、历史表读取失败或页游标异常属于任务级失败；三类 Redis 投影的单条、单维度异常属于可重试的部分失败。重复执行只再次删除已不存在的 Key，不恢复任何活动品数据。

## 来源与冲突

- 代码行为：两个消息值和两类处理类型已核验。
- 业务人员口径：本轮未提供新增口径。
- 需求文档：现有 `ActivityMQType` Spec 将删除归为独立维度。
- 冲突：未发现已知冲突。

## 维护信息

- 最后核验：2026-09-22（Codex发布前增量源码审校；复核记录见 [发布收敛记录](../../../experiments/multiple-code-understanding/release-closure/README.md)；未执行真实中间件验收）
- 关联规则：`MC-ACT-001`、`MC-DEL-001`
- 默认物理清理保留期：当前代码为 30 天
