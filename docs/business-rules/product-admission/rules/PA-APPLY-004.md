# PA-APPLY-004 三方申码 erpNo 双重去重

## 状态

有效。最后核验：2026-09-19。

## 规则

三方新建入口 `ItemSalesApplyToThirdApiImpl#filterExistErpNo` 联合过滤商品表的 `erpNo + storeId + isDuplicate=0`，以及申码表除 INVALID(98) 外的记录。已有 SUBMIT_FALSE(7) 也被该入口过滤；重复项发送 ITEM_CREATE_EXISTS，并对已有申码调用 applySendOpen 按实际状态通知。

失败重提入口使用另一个实现 `ItemSalesApplyToSfApiImpl#filterExistErpNo`，申码表排除 REJECTED、SUBMIT_FALSE、INVALID 后再去重。因此两条路径的失败单处理不同，不能把“允许重提”推广到所有新建入口；过滤通过也不保证最终待发布。

## 适用范围

- 三方新建与失败重提的 erpNo 过滤入口；不包含全部页面校验或后续创建结果。
- 两个同名方法必须按类名区分，Sf 实现不等于合营申码路径。

## 必要结果

| 表面 | 必须成立的结果 |
|---|---|
| 数据库 `item_sales_apply` | 已存在 erpNo 不创建新记录 |
| 开放平台 | 重复 erpNo 异常信息推送 |
| 开放平台 | 已完成记录重新通知创建成功 |

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/third/salesapply/service/ItemSalesApplyToThirdApiImpl.java#filterExistErpNo`：新建入口排除 INVALID 后查重复
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/salesapply/service/ItemSalesApplyToSfApiImpl.java#filterExistErpNo`：重提入口排除 REJECTED、SUBMIT_FALSE、INVALID
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/salesapply/service/ItemSalesApplyToSfApiImpl.java#batchSaveSaleApplySfByMq`：单条事务与失败边界

### 门禁决策表

| 入口/条件 | 过滤结果 |
|---|---|
| 任一入口，商品表已有同店原品 erpNo | 过滤 |
| Third 新建入口，申码为失败或审核中 | 都过滤；不自动重置为待发布 |
| Third 新建入口，仅有 INVALID | 不因该失效申码过滤 |
| Sf 失败重提入口，仅有 REJECTED/SUBMIT_FALSE/INVALID | 不因该记录过滤，仍须通过后续匹配与保存 |

## 验证案例

- **前提**：三方店铺已有 erpNo=A001 的商品
- **动作**：开放平台再次同步 erpNo=A001
- **结果**：不创建新记录，推送异常信息到开放平台

- **前提**：三方店铺已有 erpNo=A001 的已完成申码
- **动作**：再次创建同 erpNo 申码
- **结果**：不创建新记录，重新触发 applySendOpen

## 异常与补偿

无自动补偿，需确认 erpNo 唯一性后重新导入。

## 当前代码风险

`ItemSalesApplyToSfApiImpl#batchSaveSaleApplySfByMq` 在 `BATCH_JK` 批量创建中，单条商品写库或补充信息异常时只回滚该条事务并记录日志，不额外落失败申码记录；后续条目继续处理。失败商品可能无法通过 `item_sales_apply` 追踪。syncItemStoreIds 在单条事务提交前加入 ID，回滚时未移除，外层提交后通知也可能包含该 ID；需结合日志与实际记录确认补偿，不将通知 ID 等同于成功商品。

## 来源与冲突

- 代码行为：双重去重在 filterExistErpNo 方法行 527-587 确认
- 业务人员口径：未提供
- 需求或设计文档：未找到
- 冲突：无

## 维护信息

- 最后核验：2026-09-19
- 关联规则：`PA-APPLY-005`
- 关联需求：无
