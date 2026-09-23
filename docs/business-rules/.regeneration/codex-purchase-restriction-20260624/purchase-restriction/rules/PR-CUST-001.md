# PR-CUST-001 限购客户关系管理与变更追踪

## 状态

有效。最后核验：2026-06-16。

## 规则

限购规则通过 `item_restrict_cust` 表维护指定客户关系。新增/修改限购时，系统先删后批量写入客户记录，并在 `item_restrict_cust_change_record` 中记录增删变更。批量操作受 Redis 限流保护（`custSize * itemListSize <= 10000`）。一品多码场景下客户关系从原品复制到活动品。

## 适用范围

- 包含：限购客户关系 CRUD、客户变更追踪记录、批量操作限流、一品多码客户复制
- 排除：限购额度规则（PR-QUOTA-001）、限购投影同步（PR-SYNC-001）

## 必要结果

| 表面 | 必须成立的结果 |
|---|---|
| item_restrict_cust | 限购新增/修改时先删后批量写入客户记录 |
| item_restrict_cust_change_record | 记录客户增删变更（isDelete=0 新增，isDelete=1 删除） |
| Redis 限流 | custSize * itemListSize <= 10000，超限拒绝 |

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictCustApiImpl.java`：Dubbo 服务，CRUD for item_restrict_cust
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictApiImpl.java`：addItemRestrict 中客户关系先删后批量写入
- `item2/jzt-item-cc/jzt-item-infra/src/main/java/com/jzt/zhcai/item/store/mapper/ItemRestrictCustMapper.java`：batchReplaceItemRestrictCust 批量写入
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemRestrictController.java`：/batchUpdateItemRestrictAll Redis 限流
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/service/impl/ItemStoreInfoActiveMinApiImpl.java`：一品多码场景客户关系复制

## 验证案例

- **前提**：限购新增，包含 3 个客户
- **动作**：addItemRestrict 写入客户关系
- **结果**：item_restrict_cust 写入 3 条记录，item_restrict_cust_change_record 写入 3 条 isDelete=0 记录

- **前提**：限购修改，客户列表从 3 变为 2
- **动作**：先删后写
- **结果**：旧 3 条记录删除，新 2 条写入，change_record 记录 2 条新增和 1 条删除

- **前提**：批量操作 custSize=100, itemListSize=200
- **动作**：custSize * itemListSize = 20000 > 10000
- **结果**：Redis 限流拒绝，返回超限提示

## 异常与补偿

先删后写在同一事务中执行，如果批量写入失败则整个事务回滚（删操作也回滚）。变更追踪记录仅用于导出功能，不参与投影或同步。一品多码客户复制失败不影响原品限购规则。Redis 限流超限时操作被拒绝，不做部分执行。

## 当前代码风险

1. **先删后写非原子**：使用先删后写模式（非 UPSERT），如果新列表为空，旧客户记录会被全部清除。
2. **变更追踪仅用于导出**：item_restrict_cust_change_record 不参与投影或同步。
3. **Redis 限流是乘积模型**：custSize * itemListSize 限制操作总量，100 商品 x 100 客户 = 10000 恰好触达上限。

## 来源与冲突

- 代码行为：先删后写模式，变更追踪记录仅用于导出
- 业务人员口径：未提供
- 需求或设计文档：未找到
- 冲突：无

## 维护信息

- 最后核验：2026-06-16
- 关联规则：PR-AUDIT-001（审核后触发客户关系写入）、PR-SYNC-001（客户关系写入后触发投影）
- 关联需求：无
