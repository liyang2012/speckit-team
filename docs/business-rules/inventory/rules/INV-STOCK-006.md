# INV-STOCK-006 预售库存独立池扣减与回退

## 状态

有效；2026-09-19 完成当前源码审校，运行效果未验证。

## 规则

预售扣减和回退操作 `item_pre_sell.presell_vendibility_storage`，由 `ItemPreSellApiImpl` 实现。

- 扣减：记录/库存为空、非预售或可售库存小于扣减量时，返回该条失败结果；通过后减库存，并通过独立 Service 的 `updateStorageAndAddLog` 更新库存、写 `item_pre_sell_storage_log`。
- 回退：还检查预售已终止、到货时间已过；通过后增加库存并记录取消订单日志。
- 扣减锁为固定 `cache:ITEM:PRESELL_DEC_STORAGE`，回退锁为固定 `cache:ITEM:PRESELL_INC_STORAGE`，均 `tryLock(30,5,SECONDS)`；**没有 presellId 后缀，两种操作不是同一把锁**，不能声明扣减与回退互斥。
- `appendPresell` 校验记录、启用/终止状态、追加量和总量上限，再用 SQL 加法更新库存，另写追加日志；不能归为每次都写扣减日志。
- `realStorageSync` 当前直接 `return null`，没有实现预售转实际库存。

## 适用范围

- 包含：预售库存的扣减、回退、追加、实际库存同步、分布式锁
- 排除：普通库存管理（属于 INV-STOCK-001）

## 必要结果

| 表面 | 源码约定与边界 |
|---|---|
| 预售可售量 | 每条通过校验后更新 |
| 扣减/回退日志 | 与该条库存更新在 ItemPresellService 的事务内执行 |
| 锁 | 同类操作使用固定锁；异类并发和租约超时效果未验证 |
| 实际库存同步 | 当前未实现，不声明完成 |

## 代码证据

- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/presell/api/ItemPreSellApi.java`：接口合同。
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/presell/service/ItemPreSellApiImpl.java`：扣减、回退、追加和未实现的 realStorageSync。
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/presell/service/ItemPresellService.java`：事务更新与日志调用。
- `item2/jzt-item-cc/jzt-item-infra/src/main/java/com/jzt/zhcai/item/presell/entity/ItemPresellStorageLogDO.java`：日志实体字段。
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/base/constant/RedisKeyConstants.java`：两种固定锁常量。

## 验证案例

1. 库存小于扣减量时返回该条失败，不调用成功写入路径。
2. 回退时已终止或过到货时间返回失败。
3. 同时扣减与回退需检查不同锁下的并发行为，未运行验证。
4. 锁失败/异常路径可能返回 null，调用方不能直接认定成功。
5. realStorageSync 返回 null，不执行实际库存更新。

## 异常与补偿

扣减/回退方法捕获异常并记录日志，锁失败或捕获异常后可返回 null；每条 Service 事务不等于整批原子性。未发现本入口自动补偿保证，重复订单与并发回退须专项运行验证。

## 当前代码风险

扣减/回退锁不同且仅有5秒租约；主流程逐条读改写，不能据锁存在证明异类操作并发安全。realStorageSync 未实现。源码风险保留开放，本轮未连接中间件。

## 来源与冲突

- 代码行为：预售库存操作在 `ItemPresellService` 和 `ItemPreSellApi` 中核验。
- 业务人员口径：未提供额外口径。
- 需求或设计文档：未找到独立需求文档。
- 冲突：无。

## 维护信息

- 最后核验：2026-09-19（当前源码与文档治理；未执行中间件或业务运行验证）
- 关联规则：无
- 关联需求：无
