# PR-THIRD-001 三方限购经营模式差异

## 状态

有效。最后核验：2026-06-16。

## 规则

三方限购使用独立 Controller（ItemThirdRestrictController）和独立审核服务（ItemThirdChangeAuditService）。三方限购使用"限制周期 + 单一额度"模型（ThirdRestrictNumTypeEnum + count），而非自营/合营的分列 dayCount/weekCount/monthCount。客户类型使用大分类（custBigTypeNo）而非小分类（custTypeCode）。导入上限为 5000 行（自营/合营 1000 行）。

## 适用范围

- 包含：三方限购独立入口、type + count 额度模型、客户大分类映射、导单系数联动、三方 Excel 导入
- 排除：自营/合营限购逻辑（使用 ItemRestrictController）、三方限购的投影同步逻辑（PR-SYNC-001）

## 必要结果

| 表面 | 必须成立的结果 |
|---|---|
| ItemThirdRestrictController | 三方限购独立入口，不经过自营/合营 Controller |
| type + count 模型 | ThirdRestrictNumTypeEnum (DAY/WEEK/MONTH) + count 写入对应 dayCount/weekCount/monthCount |
| custBigTypeNo | 三方使用大分类，通过 redisCacheUtil.getThirdBigTypeMap() 映射到小分类 |
| Excel 导入上限 | 三方 5000 行，自营/合营 1000 行 |

## 代码证据

- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/third/store/controller/ItemThirdRestrictController.java`：三方限购独立 Controller 入口
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/third/store/controller/ItemThirdRestrictController.java`：三方 Excel 导入（上限 5000 行）和批量更新
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemRestrictController.java`：自营/合营导入上限 1000 行（对照）
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/vo/ItemThirdLimitNumberExcelRes.java`：三方 Excel 模板模型（type + count）
- `item2/jzt-item-web/jzt-item-app/src/main/java/com/jzt/zhcai/item/third/store/service/ItemThirdRestrictService.java`：三方导入验证逻辑

## 验证案例

- **前提**：三方限购新增，选择 MONTH_COUNT + count=100
- **动作**：写入 DB
- **结果**：monthCount=100，dayCount 和 weekCount 为 0 或 null

- **前提**：三方 Excel 导入 6000 行
- **动作**：行数校验
- **结果**：超过 5000 行上限，拒绝导入

- **前提**：三方限购使用 custBigTypeNo="001"
- **动作**：redisCacheUtil.getThirdBigTypeMap() 映射
- **结果**：映射到对应小分类 custTypeCode 写入 item_restrict_cust

## 异常与补偿

三方限购使用独立的审核服务 ItemThirdChangeAuditService，审核失败时三方限购变更不执行。导单系数验证失败时拒绝提交。客户大分类映射失败时（字典中没有对应大分类）写入失败。Excel 导入验证失败的部分可导出为失败列表（/failExport），成功部分正常写入。

## 当前代码风险

1. **数据模型转换**：三方前端使用 type + count，写入 DB 时转换为 dayCount/weekCount/monthCount，查询展示时反向转换，存在转换遗漏风险。
2. **客户大分类映射依赖 Redis 缓存**：redisCacheUtil.getThirdBigTypeMap() 如果缓存失效，映射会失败。
3. **导单系数是三方独有**：itemRatio 与限购联动仅在三方场景存在，影响最终限购额度计算。

## 来源与冲突

- 代码行为：三方独立 Controller 和审核服务，type + count 模型
- 业务人员口径：未提供
- 需求或设计文档：未找到
- 冲突：无

## 维护信息

- 最后核验：2026-06-16
- 关联规则：PR-AUDIT-001（三方使用独立审核服务）、PR-QUOTA-001（三方额度模型差异）、PR-CUST-001（三方客户大分类映射）
- 关联需求：无
