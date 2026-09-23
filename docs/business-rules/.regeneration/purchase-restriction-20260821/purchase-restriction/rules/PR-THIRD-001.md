# PR-THIRD-001 三方限购经营模式差异

## 状态

有效。最后核验：2026-08-21。

## 规则

三方限购使用独立 Controller（ItemThirdRestrictController）和独立审核服务（ItemThirdChangeAuditService）。三方限购使用"限制周期 + 单一额度"模型（ThirdRestrictNumTypeEnum + count），而非自营/合营的分列 dayCount/weekCount/monthCount。客户类型使用大分类（custBigTypeNo）而非小分类（custTypeCode）。导入上限为 5000 行（自营/合营 1000 行）。

自营、合营的限购新增已迁移至新的限购规则接口（/item/restrictRecord），旧 `ItemRestrictController#addItemRestrict` 只保留三方场景：非 `businessModel=3` 的请求直接拒绝并提示"自营、合营请使用新的限购新增接口"。

三方通过 `ItemRestrictApiImpl#updateItemRatio` 维护导单系数（仅 `businessModel=3` 可调用，非三方直接失败"非三方店铺不支持导单系数修改"）。导单系数是 ERP 限购明细换算的基准：ERP 明细写入时 `orderCount = ERP 数量 ÷ 导单系数`（FLOOR），导单系数变化时按 `×旧系数 ÷新系数`（FLOOR）重算所有 ERP 来源明细。

## 适用范围

- 包含：三方限购独立入口、type + count 额度模型、客户大分类映射、导单系数维护与 ERP 明细联动、三方 Excel 导入、三方明细查询接口
- 排除：自营/合营限购逻辑（使用 ItemRestrictController / 新明细接口）、三方限购的投影同步逻辑（PR-SYNC-001）

## 必要结果

| 表面 | 必须成立的结果 |
|---|---|
| ItemThirdRestrictController | 三方限购独立入口，不经过自营/合营 Controller |
| ItemRestrictController#addItemRestrict | 仅接受 businessModel=3；自营、合营请求被拒绝并提示使用新接口 |
| type + count 模型 | ThirdRestrictNumTypeEnum (DAY/WEEK/MONTH) + count 写入对应 dayCount/weekCount/monthCount |
| custBigTypeNo | 三方使用大分类，Controller 直接转换客户类型中文为 custBigTypeNo 后写入 |
| Excel 导入上限 | 三方 5000 行，自营/合营 1000 行 |
| updateItemRatio | 仅三方可修改导单系数；更新大/中包装、拆零、小数、startNum、导单系数并同步 ES |
| ERP 明细换算 | orderCount = ERP 数量 ÷ 导单系数（FLOOR）；系数变化后按 ×旧 ÷新（FLOOR）重算 source=1 明细 |

## 代码证据

- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/third/store/controller/ItemThirdRestrictController.java`：三方限购独立 Controller 入口
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemRestrictController.java`：/add 仅保留三方场景（非 businessModel=3 拒绝）；自营/合营导入上限 1000 行（对照）
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictApiImpl.java`：`updateItemRatio` 仅三方，更新包装、拆零、小数、startNum、导单系数，写 ITEM_RATIO 日志并同步 ES
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictRecordApiImpl.java`：`erpBatchAddRestrictRecord` 仅自营，`orderCount.divide(itemRatio, 0, FLOOR)`；`getThirdRecordInfoByItemStoreId` 按 area/costType 列表取第一条返回明细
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
- **动作**：Controller 转换客户类型中文
- **结果**：映射到对应 custBigTypeNo 写入 item_restrict_cust

- **前提**：自营/合营通过 ItemRestrictController /add 提交
- **动作**：businessModel 校验
- **结果**：拒绝提交，提示"自营、合营请使用新的限购新增接口"

- **前提**：三方修改导单系数从 2 变为 3
- **动作**：updateItemRatio 更新并发出 ERP 重算消息
- **结果**：系数生效；ERP 来源明细 orderCount 按 ×2 ÷3（FLOOR）重算

## 异常与补偿

三方限购使用独立的审核服务 ItemThirdChangeAuditService，审核失败时三方限购变更不执行。导单系数验证失败时拒绝提交。客户大分类转换失败时写入失败。Excel 导入验证失败的部分可导出为失败列表（/failExport），成功部分正常写入。

ERP 明细重算由 `ItemRatioSyncErpRestrictRecordListener` 消费 `ITEM_RATIO_SYNC_ERP_RESTRICT_RECORD` 完成：查询 source=1 明细，`erpOrderCount = orderCount × beforeItemRatio`，再 `orderCount = erpOrderCount ÷ itemRatio`（FLOOR），先删后插（每批 1000），随后同步咆哮位图、active 和 ES。

## 当前代码风险

1. **数据模型转换**：三方前端使用 type + count，写入 DB 时转换为 dayCount/weekCount/monthCount，查询展示时反向转换，存在转换遗漏风险。
2. **客户大分类转换无缓存兜底**：Controller 侧已简化为直接转换客户类型中文为 custBigTypeNo，转换失败时写入失败。
3. **导单系数链路横跨 ERP 明细与三方限购**：`updateItemRatio` 更新包装、价格和库存相关字段并同步 ES，同时触发 ERP 明细重算；重算先删后插，FLOOR 取整可能使多次系数调整产生累积误差。
4. **getThirdRecordInfoByItemStoreId 取首条语义**：新三方明细查询按 area/costType 列表取第一条记录返回，多条作用域规则并存时查询结果只代表首条，不代表聚合后额度。

## 来源与冲突

- 代码行为：三方独立 Controller 和审核服务，type + count 模型；旧 /add 仅保留三方；导单系数维护与 ERP 明细换算链路
- 业务人员口径：未提供
- 需求或设计文档：未找到
- 冲突：无

## 维护信息

- 最后核验：2026-08-21
- 关联规则：PR-AUDIT-001（三方使用独立审核服务）、PR-QUOTA-001（三方额度模型差异）、PR-CUST-001（三方客户大分类映射）、PR-SYNC-001（ERP 明细同步与重算投影）
- 关联需求：无
