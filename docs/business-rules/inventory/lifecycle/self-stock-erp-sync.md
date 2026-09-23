# 自营库存 AMS 同步

## 入口与处理过程

2026-09-19 按当前源码审校。Kafka handler 解析消息后调用 `amsChangeItemDetailStorage`，先执行仓库维度 `amsStorage`，再在默认仓匹配时处理默认仓表。

1. 仓库分支以 `ITEM_LOCK_SYNC_AMSSTORAGE_WAREHOUSE:<itemStoreId>` 尝试加锁；默认仓分支以 `ITEM_LOCK_SYNC_AMSSTORAGE:<itemStoreId>` 尝试加锁。均等待 10 秒、租约 5 秒，仓库锁没有 warehouseCode 后缀。
2. 仅旧版本大于入站版本时跳过；版本相等仍允许处理。
3. 分别写 `item_warehouse_storage_ams` 与 `item_storage_ams`；Redis 兼写开关和分公司 AMS 开关同时为 true 才写对应旧库存表。
4. 仓库分支注册 afterCommit 发送 WAREHOUSE_STORAGE 同步事件。默认仓原直接发送块已注释，不能据此认定默认库存事件已发出。

## 完成条件

| 表面 | 源码约定与验收边界 |
|---|---|
| AMS 表 | 获得锁、通过版本判断且写入未异常时落库 |
| 旧库存表 | 仅双开关开启时兼写 |
| MQ / Redis | 仓库分支有提交后通知代码；投递、消费、最终值须另取运行证据 |

## 失败与补偿

锁失败没有显式重试；锁内异常被记录并捕获，入口可能仍返回成功，Kafka handler 不检查业务返回值。事务注解不能证明被吞异常时整体回滚。5 秒租约下长耗时并发行为、补偿及最终 Redis 状态未验证。

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/common/kafka/handle/ItemAmsStorageSyncEventHandler.java`：消息入口。
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/storage/service/ItemStorageApiImpl.java`：默认仓、仓库路径和事务边界。

## 关联规则

- [INV-STOCK-001](../rules/INV-STOCK-001.md)：AMS 同步。
- [INV-STOCK-002](../rules/INV-STOCK-002.md)：查询响应库存展示。
