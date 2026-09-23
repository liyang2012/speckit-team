# sales-restriction 深度扫描冲突与发现

## 扫描概况

| 维度 | 数量 |
|---|---|
| 扫描源文件 | 6 |
| 扫描行数 | ~2,800 |
| 新增发现 | 3 open TODO + 3 resolved TODO |

## 代码证据路径验证

### 1. 限购加购（ItemRestrictApiImpl）

**源文件**：
- `jzt-item-cc/.../store/service/ItemRestrictApiImpl.java`（~2100 行，Dubbo API）
- `jzt-item-consumer/.../store/service/ItemRestrictApiImpl.java`（~480 行，内部实现）

**限购维度**（7 个字段）：
| 字段 | 含义 |
|---|---|
| orderCount | 单次订单限购数量 |
| monthCount | 月度限购总量 |
| monthTimes | 月度限购次数 |
| weekCount | 周度限购总量 |
| weekTimes | 周度限购次数 |
| dayCount | 日限购总量 |
| dayTimes | 日限购次数 |

**步长逻辑（findStepInfoV3 / findStepInfoV2）**：
1. 大包装数量 > 0 且不可拆零 → startNum/addNum/subtractNum = bigPackageAmount
2. 中包装数量 > 0 且不可拆零 → startNum/addNum/subtractNum = middlePackageAmount
3. 默认 → startNum = middlePackageAmount（或 1），subtractNum = 1
4. 最小可售单位存在时 → canSaleNum = minUnit
5. 可为小数时 → canSaleNum = 0.01
6. **2024-10-14 变更**：加购步长 addNum 强制等于减购步长 subtractNum

**客户限购（itemRestrictCust）**：
- 限购绑定到具体客户，通过 restrictId 关联
- findRestrictByItemStoreIds 支持区域+类型匹配
- 审核流程 addExamine → ItemChangeAuditApi

**ES 同步**：
- syncRestrictToEsRocketService（限购信息同步）
- multiPleCodeSyncApi.syncActiveRestictInfo（一品多码同步）
- hasRestrictedRocketService（是否有限购标记同步）

### 2. 出库限制（ItemOutBoundLimitApiImpl）

**源文件**：`jzt-item-cc/.../outBoundLimit/ItemOutBoundLimitApiImpl.java`（200 行）

**表结构**：`item_outbound_limit`
| 字段 | 含义 |
|---|---|
| item_outbound_limit_id | 主键 |
| store_id | 店铺 ID |
| branch_id | 分公司 ID |
| item_store_id | 商品 ID |
| erp_no / specs / manufacturer | 冗余字段 |
| business_model | 经营模式 |
| ou_id / ou_name / usage_id / usage_name | 组织单位 |
| io_id / io_name | IO 信息 |

**batchSave 逻辑**（L104-174）：
1. 查询已配置的 itemStoreIds
2. 计算差集（needAdds）
3. 查询商品基本信息冗余到出库限制表
4. **手动事务管理**：dataSourceTransactionManager.getTransaction() → commit/rollback
5. 事务外：MQ 发送 ES 同步 + 一品多码同步

**batchDel 逻辑**（L178-197）：
1. 物理删除 item_outbound_limit 记录
2. MQ 发送 ES 同步
3. 一品多码同步

**代码风险**：batchSave 使用手动事务（@Transactional 被注释），batchDel 无事务保护

### 3. 禁退品种（ItemBackLimitApiImpl）

**源文件**：`jzt-item-consumer/.../store/api/impl/ItemBackLimitApiImpl.java`（70 行）

**表结构**：`item_back_limit`
| 字段 | 含义 |
|---|---|
| back_limit_id | 主键 |
| store_id | 店铺 ID |
| item_store_id | 商品 ID |
| limit_type | 禁退类型（1=商品编码） |
| item_store_name | 商品名称 |
| create_user_name | 创建人 |

**batchFindBackLimitByItemStoreIdList**：
1. 支持活动品原品映射：通过 `batchGetOriginalItemStoreId` 将活动品 ID 替换为原品 ID
2. 查询 item_back_limit 表（is_delete=0）
3. 将结果映射回原始请求的 itemStoreId

**一品多码同步**：
- `ItemStoreInfoActiveMinApiImpl.createDBItemBackLimit`：创建活动品禁退记录
- `ItemStoreInfoActiveMinApiImpl.updateDBItemBackLimit`：删除旧记录 + 重新创建
- `ItemBackLimitToEsRocketService`：ES 同步

**注意**：仅 jzt-item-consumer 实现，无 @DubboService 注解，仅被 ES 构建和一品多码内部调用

## 代码风险

### RISK-001：出库限制手动事务与 MQ 发送不一致
- **位置**：`ItemOutBoundLimitApiImpl.java` L102-174
- **现象**：@Transactional 被注释，改用手动事务；MQ 和多码同步在事务外执行
- **影响**：事务提交后 MQ 失败，ES 标志位不一致
- **级别**：P1

### RISK-002：限购步长代码双副本
- **位置**：jzt-item-cc L1874 vs jzt-item-consumer L45
- **现象**：findStepInfoV3 两个仓库各一份实现
- **影响**：修改时容易遗漏同步
- **级别**：P2

## 规则卡完整性

| 规则 | 源码路径已验证 | 逻辑已核验 | 备注 |
|---|---|---|---|
| SR-LIMIT-001 限销校验优先级 | ✅ ItemLimitSaleEsHandler | — | 本扫描聚焦限购/出库/禁退 |
| SR-LIMIT-002 五种规则维度 | ✅ ItemStoreLimitSaleApiImpl | — | 同上 |
| 限购加购规则 | ✅ ItemRestrictApiImpl | ✅ 7 维度 + 步长 + 客户限购 | 双副本风险 |
| 出库限制规则 | ✅ ItemOutBoundLimitApiImpl | ✅ batchSave/batchDel 完整 | 手动事务风险 |
| 禁退品种规则 | ✅ ItemBackLimitApiImpl | ✅ 查询 + 活动品映射 | 仅消费端实现 |
