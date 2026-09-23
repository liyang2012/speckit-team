# 跨店申码

## 触发条件与入口

合营新品申码成功后，系统自动触发跨店申码，将商品复制到其他关联店铺。

- MQ 消费入口：`AutoCrossStoreApplyListener#onMessage`
- Topic：`item-cc_auto-cross-store-apply`
- Consumer Group：`AUTO_CROSS_STORE_APPLY`

## 核心业务对象

| 对象 | 标识 | 当前职责 |
|---|---|---|
| 跨店事件 | `ItemCrossStoreApplyEvent` | 包含 applyId、supplierId、storeId、source、applyStoreId |
| 关联店铺列表 | supplierId 关联的采购关系店铺 | 自动跨店时的目标店铺候选 |

## 正常处理过程

1. 消费 MQ 消息，解析 `ItemCrossStoreApplyEvent`
2. 根据 `source` 值分流：
   - `source=2`（指定店铺）：直接对 `applyStoreId` 指定的店铺执行跨店申码
   - `source=1`（全部店铺）：
     a. 查询供应商的所有采购关系店铺：`getStoreIdsBySupplierId(supplierId)`
     b. 移除源店铺
     c. 查询已手动跨店的店铺：`getAlreadyCrossSalesApplyStoreIs(applyId, supplierId)`
     d. 移除已手动跨店的店铺
     e. 对剩余店铺执行跨店申码
     f. 更新跨店标签：`updateCrossSalesApplyTag(applyId)`
3. consumer 自己的 ItemSalesApplyDubboApiClient 先跳过已有同基本码成功/申码中记录，再逐目标编排并通过 Dubbo 提交； `crossStoreSalesApply` 执行：
   - 合同有效期校验
   - 经营范围校验
   - 证照有效期校验
   - DZSY 企业信息校验
   - 从父商品复制证照

## 状态变化与必要结果

| 表面 | 必要结果 | 代码或运行证据 |
|---|---|---|
| 目标店铺 `item_sales_apply` | 跨店申码记录创建 | `ItemSalesApplyDubboApiClient.crossStoreSalesApply()` |
| 跨店标签 | 源申码记录跨店标签更新 | `updateCrossSalesApplyTag(applyId)` |
| 目标店铺证照 | 从父商品复制证照 | Web 层 cross-store license copy |

## 失败表现

- 目标业务校验失败可记录失败店铺并继续；外部异常未全部隔离，不能承诺任意单店故障都无影响
- MQ 重试 3 次后放弃：日志告警

## 重试与补偿

- RocketMQ 自动重试：最多 3 次，每次重新消费整条消息
- 超过重试：日志记录后不再重试，需人工介入

## 并发、顺序与幂等

- 监听器配置单线程；不能据此保证多实例下同一供应商的全局顺序
- 已手动跨店的店铺被排除，避免重复

## 关联规则

`PA-APPLY-006`

## 代码证据

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/core/AutoCrossStoreApplyListener.java`：`onMessage`（行 19-70）
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/store/service/ItemSalesApplyService.java`：`crossStoreSalesApply`（行 43-71）
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/store/remote/ItemSalesApplyDubboApiClient.java`：`crossStoreSalesApply`（行 1294）
