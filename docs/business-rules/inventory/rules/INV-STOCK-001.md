# INV-STOCK-001 AMS 库存同步使用分布式锁和版本控制

## 状态

有效；2026-09-19 完成当前源码审校，运行效果未验证。

## 规则

Kafka 入口 `ItemAmsStorageSyncEventHandler.handle` 反序列化消息后调用 `amsChangeItemDetailStorage`。该方法先执行 `amsStorage` 处理仓库维度，再识别默认仓；未配置默认仓、消息不属默认仓或没有对应商品时，默认仓分支直接返回成功。

仓库分支使用 `ITEM_LOCK_SYNC_AMSSTORAGE_WAREHOUSE:<itemStoreId>`，默认仓分支使用 `ITEM_LOCK_SYNC_AMSSTORAGE:<itemStoreId>`；均为 `tryLock(10, 5, SECONDS)`。仓库锁没有追加 warehouseCode。两条路径都仅在**库中旧版本 > 入站版本**时跳过，相等版本仍允许处理。

仓库分支写 `item_warehouse_storage_ams`，默认仓分支写 `item_storage_ams`。只有 Redis `ITEM_SYNC_AMSSTORAGE_TODB` 解析为 true 且分公司开启 AMS 库存时，才分别更新 `item_warehouse_storage`、`item_storage`。仓库分支注册 afterCommit 发送 `WAREHOUSE_STORAGE` Redis 同步事件；默认仓分支原有直接发送代码当前已注释，不能据其声明已发送。

### 门禁决策表

| 场景 | 当前源码判定 | 结果 |
|---|---|---|
| 旧版本 > 新版本 | 在获得对应锁后比较 | 该分支跳过写入 |
| 旧版本 = 新版本 | 不满足跳过条件 | 继续 upsert，不构成按版本严格幂等 |
| 旧版本缺失或小于新版本 | 继续构造记录 | 按开关决定是否兼写旧库存表 |
| tryLock 返回 false | 无重试或显式失败分支 | 结束该分支；外层可返回成功 |
| 锁内写入发生异常 | catch 记录日志和指标 | 异常被捕获；不能据成功响应认定全部持久化完成 |
| 负数库存 | 本方法未声明统一负数拦截 | 不得把“必拦截并告警”作为本入口保证 |

### 动态开关与配置依赖

| 配置 Key | 源码默认值 | 生效条件 | 影响 | 证据引用 |
|---|---|---|---|---|
| `cache:ITEM:SYNC_AMSSTORAGE_TODB` | 读取缺失时按 `false` | 与 `getIsOpenAmsStorage(branchId)` 同时为 true | 兼写旧默认/仓库库存表；不控制 AMS 表自身写入 | `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/storage/service/ItemStorageApiImpl.java`、`item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/base/constant/RedisKeyConstants.java` |

分公司 AMS 开关来自 `CommonCacheApi` 查询，本文没有把它当作固定 Nacos 默认值。实际运行值未读取。

## 适用范围

- 包含：AMS 库存同步的并发控制、版本控制、多仓库写入、Redis 异步同步
- 排除：三方库存手动录入（独立入口，本文未覆盖）、预售库存（属于 INV-STOCK-006）

## 必要结果

| 表面 | 源码约定与验证边界 |
|---|---|
| AMS 仓库表与默认仓表 | 对应分支获得锁并通过版本比较后 upsert |
| 旧库存表 | 双开关同时满足时才兼写 |
| MQ / Redis | 仓库分支 afterCommit 尝试通知；发送、消费与最终 Redis 值仍需运行核验 |

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/common/kafka/handle/ItemAmsStorageSyncEventHandler.java`：Kafka 入口及返回值处理。
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/storage/service/ItemStorageApiImpl.java`：`amsChangeItemDetailStorage`、`amsStorage`、`buildItemStorageAmsDO`；保留整文件证据覆盖方法注解和内部调用。
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/base/constant/RedisKeyConstants.java`：锁和 Redis 开关常量。

## 验证案例

1. 旧版本大于入站版本时检查对应分支未写入；相等版本应覆盖“仍继续处理”分支。
2. 分别模拟仓库锁失败、默认仓锁失败和写入异常，检查响应与日志，不能预设消息重试。
3. 开关组合 false/true × 分公司 AMS false/true，核对兼写范围。
4. MQ、Redis 最终一致性用实际运行对账验证；本轮未执行。

## 异常与补偿

入口标有 `@Transactional(rollbackFor = Exception.class)`，但锁内异常被 catch 吞掉，不能把事务注解等同于每种失败必回滚。锁获取失败没有显式重试；Kafka handler 不检查业务响应。MQ 消费和补偿效果未运行验证。

## 当前代码风险

5 秒锁租约、相同版本重复处理及失败后成功返回均是当前源码边界。应通过失败日志、指标、两类 AMS 表和实际投影对账验证；本轮不修改该实现，运行与并发风险待专项验证。

## 来源与冲突

- 代码行为：分布式锁和版本控制在 `ItemStorageApiImpl.amsChangeItemDetailStorage` 中核验。
- 业务人员口径：未提供额外口径。
- 需求或设计文档：未找到独立需求文档。
- 冲突：无。

## 维护信息

- 最后核验：2026-09-19（当前源码与文档治理；未执行中间件或业务运行验证）
- 关联规则：`INV-STOCK-002`（三级库存展示）
- 关联需求：无
