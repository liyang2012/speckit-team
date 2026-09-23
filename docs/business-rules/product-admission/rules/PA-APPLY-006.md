# PA-APPLY-006 跨店申码自动触发与店铺过滤规则

## 状态

有效。最后核验：2026-09-19。

## 规则

本卡从合营新品的跨店 MQ 消费入口核验。消费时根据 source 值分流：source=2 只对指定店铺执行；source=1 查询供应商所有采购关系店铺，移除源店铺和已手动跨店的店铺，对剩余店铺批量执行跨店申码。目标处理先跳过同供应商、同基本码已有成功或申码中记录的店铺，再依次检查合同、商业企业经营范围、证照及 DZSY 企业信息。业务校验失败与外部异常的处理不同。

## 适用范围

- 包含：合营新品申码（applyType=1, businessModel=2）的跨店复制
- 排除：三方申码、非新品申码

## 必要结果

| 表面 | 必须成立的结果 |
|---|---|
| 目标店铺 `item_sales_apply` | 跨店申码记录创建 |
| 跨店标签 | 源申码记录跨店标签更新 |

## 代码证据

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/core/AutoCrossStoreApplyListener.java`：MQ 消费入口
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/store/service/ItemSalesApplyService.java`：`crossStoreSalesApply`（行 43-71），source 分流和店铺过滤

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/store/remote/ItemSalesApplyDubboApiClient.java#crossStoreSalesApply`：目标资格校验、跳过已有成功/进行中同基本码记录及批量发送

## 验证案例

- **前提**：合营新品申码成功，source=1，供应商有 5 个采购关系店铺
- **动作**：自动跨店 MQ 消费
- **结果**：排除源店铺和已手动跨店店铺后，对剩余店铺执行跨店申码

- **前提**：source=2，指定 applyStoreId=100
- **动作**：自动跨店 MQ 消费
- **结果**：仅对店铺 100 执行跨店申码

## 异常与补偿

监听器仅对抛出异常发起 MQ 重试，计数达到 3 时记日志并停止重抛。source=1 的目标筛选后调用返回值未检查，随后更新跨店标签；标签更新不证明每个目标都创建成功。目标循环中的业务校验失败通常记入失败列表并 continue，但外部异常并非都按单店捕获，不能承诺任意单店异常均不影响其他店。

## 当前代码风险

无已知风险。

## 来源与冲突

- 代码行为：source 分流和店铺过滤在 crossStoreSalesApply 方法确认
- 业务人员口径：未提供
- 需求或设计文档：未找到
- 冲突：无

## 维护信息

- 最后核验：2026-09-19
- 关联规则：`PA-APPLY-001`
- 关联需求：无
