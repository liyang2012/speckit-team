# PA-APPLY-001 合营申码 applyType 分流

## 状态

有效。最后核验：2026-09-19。

## 规则

合营申码提交时（isApply=true），根据 applyType 决定后置链路：applyType=1（新品）再按 `authType` 选择电子首营路径：0/1 发 `item_apply_license_to_sy` MQ；2 同步请求手动签署，可能返回 `signUrl/flowGroupId` 并保存待签署会话；为空时不推送并保留待提交状态，applyType=2（非新品）走 ERP 推送（MQ: item_sales_apply_to_erp）。ERP 消费端先以消息中的 `branchId` 判断是否走共享审核；旧消息缺少 `branchId` 时，会按 `applyId` 回查 `item_sales_apply.branch_id` 后再分流。消费端只回写申码记录的 ERP 单号、ERP 编码、状态、失败原因和通知，不负责创建门店商品。暂存（isApply=false）不触发任何后置分流。

## 适用范围

- 包含：合营经营模式（businessModel=2）的商品首营申请
- 排除：三方申码（businessModel=3）、自营商品创建（businessModel=1）

## 必要结果

| 表面 | 必须成立的结果 |
|---|---|
| MQ `item_apply_license_to_sy` | applyType=1 且 authType=0/1 时发出电子首营推送消息；authType=2 走同步手动签署 |
| MQ `item_sales_apply_to_erp` | applyType=2 时发出 ERP 推送消息 |
| 数据库 `item_sales_apply` | 新品 `authType` 非空时状态 TO_EXTRACT(2)，为空时 TO_SUBMIT(1)；非新品状态 AUDITING(4) |
| 数据库 `item_sales_apply`（ERP 消费） | ERP 返回 billId 时回写 `extract_billid` 和 `license_status=TO_ERP_SUCCESS`；非新品主数据返回 erpNo 时回写 `erp_no`；失败时回写 `sales_apply_status=SUBMIT_FALSE` 与 `fail_reason` |
| 通知链路 | ERP 成功后发送站内信/短信消息；ERP 失败时必要场景通知电子首营回写失败 |

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/salesapply/service/ItemSalesApplyApiImpl.java`：`saveSalesApply`（行 634-640），isApply && applyType==2 → saleApplyToErp()，isApply && applyType==1 → saleApplyToDZSY()
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/SalesApplyToErpListener.java`：`handle`（行 104-205），普通分支调用 ERP 首营接口，成功回写 billId/licenseStatus/erpNo，失败回写提交失败和失败原因
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/salesapply/service/impl/ItemOldSales2ApplyServiceImpl.java`：`appFroMainDataV2` / `updateSalesApplyStatus`（行 58-331），共享审核分支调用主数据 V2 并回写 erpNo/licenseStatus 或失败原因

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/salesapply/service/ItemSalesApplyApiImpl.java#saleApplyToDZSY`：authType 与 MQ/同步手动签署分流

## 验证案例

- **前提**：合营新品申码，applyType=1，operationType=2，authType=0/1
- **动作**：提交申码
- **结果**：申码记录状态为 TO_EXTRACT(2)，发出 item_apply_license_to_sy 消息

- **前提**：合营非新品申码，applyType=2，operationType=2
- **动作**：提交申码
- **结果**：申码记录状态为 AUDITING(4)，发出 item_sales_apply_to_erp 消息

- **前提**：合营非新品申码已发出 ERP MQ，ERP 返回 billId，非新品主数据返回 erpNo
- **动作**：`SalesApplyToErpListener` 消费消息
- **结果**：申码记录回写 `extract_billid`、`license_status=TO_ERP_SUCCESS` 和 `erp_no`，并发送站内信/短信消息；不创建 `item_store_info`

- **前提**：合营非新品申码已发出 ERP MQ，ERP 返回失败或主数据返回失败
- **动作**：`SalesApplyToErpListener` 消费消息
- **结果**：申码记录回写 `sales_apply_status=SUBMIT_FALSE` 与 `fail_reason`；必要时通知电子首营回写失败

- **前提**：历史 ERP MQ 未携带 `branchId`，但 `applyId` 对应申码记录存在 `branch_id`
- **动作**：`SalesApplyToErpListener` 消费消息
- **结果**：先从 `item_sales_apply` 回填 `branchId`，再按该分公司判断共享审核或普通 ERP 分支

## 异常与补偿

`saveSalesApply` 的事务注解已注释：申码与证照先写库，再发送 MQ 或同步请求签署；同步签署返回失败不会自动撤销已写入记录。ERP 普通分支 `handle` 的内部异常被捕获并回写提交失败，不再抛给 MQ；共享审核或其他逃逸异常才进入 `onMessage` 重试，重试计数达到 16 后只记录日志。取锁失败可以直接返回，不能把消费返回视为 ERP 已完成。需要结合申码记录、发送结果与外围回执安排重放，当前审校未验证运行结果。

## 当前代码风险

先落库后同步签署/MQ，失败不自动回滚已落记录；普通 ERP handle 捕获异常及取锁失败返回不会保证触发 MQ 重试。当前只能确认此失败边界，运行补偿状态未验证。

## 来源与冲突

- 代码行为：applyType 分流逻辑在 saveSalesApply 方法行 634-640 确认；ERP 消费端回写逻辑在 SalesApplyToErpListener 和 ItemOldSales2ApplyServiceImpl 中确认
- 业务人员口径：未提供
- 需求或设计文档：未找到
- 冲突：无

## 维护信息

- 最后核验：2026-09-19
- 关联规则：`PA-APPLY-002`, `PA-APPLY-009`
- 关联需求：无
