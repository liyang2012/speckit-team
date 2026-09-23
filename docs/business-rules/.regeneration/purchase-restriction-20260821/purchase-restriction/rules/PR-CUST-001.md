# PR-CUST-001 限购客户关系管理与变更追踪

## 状态

有效，但单笔保存与批量保存的客户关系语义不同。最后核验：2026-08-21。

## 规则

限购规则通过 `item_restrict_cust` 表维护指定客户关系。单笔 `addItemRestrict()` 更新时先删除该规则旧关系，再批量写入新关系，并在同一数据库事务中写入 `item_restrict_cust_change_record`。批量 `batchUpdateItemRestrictAll()` 不执行完整集合替换：旧关系删除代码被注释，提交后仅通过 MQ `REPLACE` 本次传入关系。批量入口受 Redis 阈值保护（`custSize * itemListSize <= maxNum`，默认 `10000`，恰好等于允许执行）。一品多码场景下客户关系从原品复制到活动品。

新明细入口 `batchAddRestrictRecord()` 的客户关系语义与旧表不同：

- 客户关系以明细维度存于 `item_restrict_record`（RESTRICT_COMPANY 类型，custId + custName）。
- 合营和三方设置限购时，先删除该商品历史客户标签/客户单位限购明细（`getRestrictRecordIdSByDel`），再写入本次明细。
- 商品 ES 的客户范围投影来源已切换为 `item_restrict_record`：`SyncRestrictToEsListener` 通过 `getRestrictCustInfoByItemStoreId(itemStoreId)` 查询客户单位明细，命中时 `isCustRef=true`；客户数小于 500 时写入真实 `custIds`，大于等于 500 时只写 `isCustRef=true` 且 `custIds` 为空。

## 适用范围

- 包含：限购客户关系 CRUD、客户变更追踪记录、批量操作限流、一品多码客户复制、新明细客户关系语义与 ES 客户范围投影
- 排除：限购额度规则（PR-QUOTA-001）、限购投影同步（PR-SYNC-001）

## 必要结果

| 表面 | 必须成立的结果 |
|---|---|
| item_restrict_cust | 单笔更新在事务内先删后写；批量更新必须额外核验旧关系是否残留 |
| item_restrict_cust_change_record | 记录客户增删变更（isDelete=0 新增，isDelete=1 删除） |
| Redis 限流 | custSize * itemListSize <= 10000，超限拒绝 |
| item_restrict_record 客户单位明细 | 合营/三方先删历史客户标签/客户单位明细，再写入本次 RESTRICT_COMPANY 明细 |
| ES custIds / isCustRef | 按 item_restrict_record 查询；<500 写 custIds，>=500 只写 isCustRef=true |

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictCustApiImpl.java`：Dubbo 服务，CRUD for item_restrict_cust
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictApiImpl.java`：addItemRestrict 中客户关系先删后批量写入
- `item2/jzt-item-cc/jzt-item-infra/src/main/java/com/jzt/zhcai/item/store/mapper/ItemRestrictCustMapper.java`：batchReplaceItemRestrictCust 批量写入
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemRestrictController.java`：/batchUpdateItemRestrictAll Redis 限流
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictRecordApiImpl.java`：batchAddRestrictRecord 合营/三方先删历史客户标签/客户单位明细
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/SyncRestrictToEsListener.java`：ES 客户范围投影按 item_restrict_record 查询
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

- **前提**：合营商品通过新明细接口设置客户单位限购
- **动作**：batchAddRestrictRecord
- **结果**：先删除该商品历史客户标签/客户单位明细，再写入本次客户单位明细

- **前提**：商品客户关系客户数 >= 500
- **动作**：SyncRestrictToEsListener 构建 ES 客户范围
- **结果**：isCustRef=true，custIds 为空，不写入实际客户 ID 列表

## 异常与补偿

单笔先删后写在同一事务中执行，如果批量写入失败则删操作一起回滚；新客户列表为空时会在事务内清空全部旧关系，这是当前明确行为，不是"非原子"。批量 `batchUpdateItemRestrictAll()` 的关系写入在主事务提交后通过 MQ 执行，且不先删除未再次传入的旧关系。变更追踪记录仅用于导出，不参与投影或同步。一品多码客户复制失败不影响原品限购规则。Redis 阈值超限时操作被拒绝，不做部分执行。

新明细的客户关系投影由 ES 同步链路按 `item_restrict_record` 重建；消息失败时重放同步，不得回退按 `item_restrict_cust` 查询旧来源。

## 当前代码风险

1. **空列表清空语义**：单笔更新的新客户列表为空时会删除全部旧关系；这一步与主表更新同事务，但是否符合所有页面的"空列表"业务语义仍需调用方确认。
2. **变更追踪仅用于导出**：item_restrict_cust_change_record 不参与投影或同步。
3. **Redis 限流是乘积模型**：custSize * itemListSize 限制操作总量，100 商品 x 100 客户 = 10000 恰好触达上限。
4. **批量集合不是替换语义**：`batchUpdateItemRestrictAll()` 不删除旧关系，减少指定客户时可能残留；MQ 成功也只能证明本批关系已写入。
5. **ES 客户范围投影 500 阈值截断**：客户数 >= 500 时只写 isCustRef=true、custIds 为空，消费方无法从 ES 还原完整客户列表，只能感知"存在指定客户关系"。
6. **新明细客户关系删除范围**：合营/三方 `batchAddRestrictRecord` 先删该商品历史客户标签/客户单位明细，自营不删；跨经营模式的删除语义不一致，需按入口分别核验。

## 来源与冲突

- 代码行为：单笔事务内先删后写；批量提交后 MQ 追加/替换单行且不删除旧集合；变更追踪记录仅用于导出；新明细客户关系与 ES 投影来源已切换
- 业务人员口径：未提供
- 需求或设计文档：未找到
- 冲突：无

## 维护信息

- 最后核验：2026-08-21
- 关联规则：PR-AUDIT-001（审核后触发客户关系写入）、PR-SYNC-001（客户关系写入后触发投影）
- 关联需求：无
