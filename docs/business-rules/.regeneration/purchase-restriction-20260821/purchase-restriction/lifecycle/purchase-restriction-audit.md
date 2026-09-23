# 限购审核与生命周期

> 最后核验：2026-08-21

## 概述

限购变更（新增/修改/删除）在自营/合营模式下受审核配置管控。审核流程由 `ChangeAuditCfgEnum.CONTROL_SALES_CHANGE`（"加购限购变更"，枚举值 3）驱动。三方模式使用独立的 `ItemThirdChangeAuditService`。新明细入口 `/item/restrictRecord`（自营/合营新增）不经过审核，直接写入 `item_restrict_record`。

## 审核流程

```
Web 页面提交限购变更
  │
  ├─ 1. 前置校验: isUnderReview(CONTROL_SALES_CHANGE, itemStoreId)
  │     ├─ 已有待审核记录 → 拒绝提交（防止并发编辑）
  │     └─ 无待审核记录 → 继续
  │
  ├─ 2. 审核配置判断: isExamine(CONTROL_SALES_CHANGE, businessModel)
  │     ├─ 需要审核 → 写入 item_change_audit (PENDING_REVIEW)
  │     │     └─ 审核通过后回调 controlSalesChange()
  │     │           ├─ 构建变更日志（before/after 对比）
  │     │           └─ 调用 addItemRestrict() 实际应用变更
  │     │
  │     └─ 不需要审核 → 直接执行
  │           ├─ 写入变更日志
  │           └─ 调用 addItemRestrict() 立即应用
  │
  └─ 3. addItemRestrict() 副作用链
        ├─ item_restrict 写入/更新
        ├─ item_restrict_cust 先删后批量写入
        ├─ item_restrict_cust_change_record 记录客户增删
        ├─ 事务提交后（afterCommit）发送 MQ:
        │     ├─ ES 同步（syncRestrictToEsRocketService）
        │     ├─ active 同步（syncActiveRestictInfo / syncActiveItemStoreInfo）
        │     └─ hasRestricted 同步（HasRestrictedSyncEvent，由 HasRestrictedListener 统一处理订单 Redis + hasRestricted DB/ES + 商品 ES）
        └─ 活动品投影（multiPleCodeSyncApi.syncActiveRestictInfo）
```

## 审核通过回调详情

`ItemChangeAuditApiImpl` 的 `CONTROL_SALES_CHANGE` 分支（line 872-940）在审核通过时：

1. 构建详细变更日志，追踪 before/after 值：
   - `monthCount`、`monthTimes`、`weekCount`、`weekTimes`、`dayCount`、`dayTimes`（额度字段）
   - `startNum`（起订量）
   - `area`（区域）、`custTypeNo`/`custTypeName`（客户类型）、`custLabels`（客户标签）
   - 客户数量变化

2. 调用 `controlSalesChange()`（line 1453-1460）：
   - 反序列化 `afterInfo` JSON 为 `ItemRestrictDTO`
   - 调用 `itemRestrictApi.addItemRestrict()` 实际应用

## 删除级联

`deleteRestrictByIds()`（line 2137-2180）执行"软清理"：

1. **客户关系硬删除**：`itemRestrictCustMapper.deleteBatchByRestrictIds(restrictIds)` — 物理删除 `item_restrict_cust` 记录
2. **限购记录软清理**：`itemRestrictMapper.updateNullByRestrictIds(restrictIds)` — 将额度/范围字段设为 NULL/空字符串，**但保留 `start_num` 和 `min_unit`**
3. **事务后级联**（每个受影响的 itemStoreId）：
   - 同步 ES：`syncRestrictToEsRocketService.send()`
   - 同步活动品：`multiPleCodeSyncApi.syncActiveRestictInfo("deleteRestrictByIds")`
   - 发送 `HasRestrictedSyncEvent`：由 `HasRestrictedListener` 统一清理订单 Redis（`syncRestrictOrder` operatorType=2）、更新 `hasRestricted` DB/ES 和商品 ES

### 已知数据残留风险

`updateNullByRestrictIds` SQL 不清理 `start_num` 和 `min_unit` 字段（`ItemRestrictMapper.xml` line 804-828）。`hasRestricted` 标志计算（`fillHasRestricted` line 363-372）只检查额度字段，不检查 `startNum`/`minUnit`。如果下游消费者独立读取 `start_num`/`min_unit`，可能读取到已删除限购的残留数据。

## Excel 导入流程

### 导入入口

| 经营模式 | 入口 | 行数上限 |
|---|---|---|
| 自营 | `ItemRestrictController /uploadExcel` | 1000 |
| 合营 | `ItemRestrictController /uploadExcel` | 1000 |
| 三方 | `ItemThirdRestrictController /uploadExcelFile` | 5000 |

### 导入验证链

```
Excel 上传
  │
  ├─ 1. 行数校验（超上限拒绝）
  │
  ├─ 2. 数据校验
  │     ├─ itemStoreId + erpNo 匹配验证
  │     ├─ orderCount >= startNum
  │     ├─ orderCount 是中大包装倍数
  │     ├─ monthCount 范围 0.01-99999999.99
  │     ├─ monthCount 是包装量倍数
  │     └─ 次数类字段正整数检查
  │
  ├─ 3. 拆分为成功/失败列表
  │
  └─ 4. 成功列表批量写入（走审核或直接执行）
       └─ 失败列表可导出（/failExport）
```

### 三方导入特殊模型

三方使用 `ThirdRestrictNumTypeEnum`（DAY_COUNT / WEEK_COUNT / MONTH_COUNT）+ 单一 `count` 字段，而非自营的分列 `dayCount`/`weekCount`/`monthCount`。

## 批量操作限流

自营/合营批量更新 `/batchUpdateItemRestrictAll`（line 2570-2657）使用 Redis 限流：

- Key：`ITEM_RESTRICT_CUST_RELATION_MAX_NUM`
- 默认上限：10000
- 计算公式：`custSize * itemListSize <= maxNum`
- 超限拒绝，防止批量操作压垮系统

## 完成条件与必要结果

| 表面 | 必要结果 |
|---|---|
| item_change_audit | 审核记录写入，审核通过后状态变更 |
| item_restrict | 限购规则实际写入或更新 |
| item_restrict_cust | 客户关系先删后批量写入 |
| 订单 Redis | `HasRestrictedSyncEvent` 消息发送并由 `HasRestrictedListener` 消费完成 |
| 商品 ES | syncRestrictToEsRocketService 消息发送并消费 |
| hasRestricted | HasRestrictedSyncEvent 同步完成（DB 聚合回写 + Kafka `JZZC_ITEM_RESTRICT` ES 更新） |
| 活动品投影 | multiPleCodeSyncApi.syncActiveRestictInfo 调用成功 |
| /item/restrictRecord 新明细入口 | 不写审核记录、直接生效；按 PR-AUDIT-001 边界留证 |

## 失败表现与补偿

- **addItemRestrict 事务失败**：整个事务回滚，限购规则和客户关系均不变更，审核记录保持 PENDING_REVIEW。
- **MQ 发送失败**：afterCommit 后发送 MQ，如果发送失败则 ES / hasRestricted / 活动品投影不更新，需人工触发全量重发（repairItemHasRestrictedJobHandler / syncEsItemHasRestrictedJobHandler / 全量 ES 重发）。
- **审核回调同步失败**：`audit()`、审核状态更新和 `controlSalesChange()` 位于同一数据库事务，异常向外传播时审核状态与限购 DB 一起回滚；订单侧事件已不在事务内提前发送（`syncRestrictOrder` 收敛到 `HasRestrictedListener`），事务回滚不会再产生未提交规则的订单 Redis 投影。
- **删除级联残留**：updateNullByRestrictIds 不清理 start_num 和 min_unit 字段，下游可能读取到已删除限购的残留数据。

## 关联规则

`PR-AUDIT-001`、`PR-CUST-001`、`PR-SYNC-001`、`PR-THIRD-001`

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictApiImpl.java`：addExamine() 审核判断，addItemRestrict() 副作用链
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/change/service/ItemChangeAuditApiImpl.java`：CONTROL_SALES_CHANGE 审核通过分支，controlSalesChange() 回调
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/config/enums/ChangeAuditCfgEnum.java`：CONTROL_SALES_CHANGE(3, "加购限购变更")
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemRestrictController.java`：Web 入口，isUnderReview 前置检查
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemRestrictRecordController.java`：新明细入口，无审核检查
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/third/store/controller/ItemThirdRestrictController.java`：三方限购独立入口
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/core/HasRestrictedListener.java`：订单 Redis、hasRestricted DB/ES、商品 ES 统一同步
