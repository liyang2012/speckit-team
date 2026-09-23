# 三方申码创建与匹配

## 触发条件与入口

三方店铺商品通过页面导入、开放平台同步或一键匹配进入申码流程。

- HTTP 入口：`POST /item/third/salesApply/uploadSfExcel`、`POST /item/third/salesApply/matchingSfItemStore`
- 开放平台入口：`POST /open/sync/createThirdGoods`
- Dubbo 入口：`ItemSalesApplyToThirdApi#createThirdGoods`、`ItemSalesApplyToThirdApi#createThirdGoodsOriginal`

## 核心业务对象

| 对象 | 标识 | 当前职责 |
|---|---|---|
| 三方原始记录 | `item_third_store_original_info` | 记录开放平台同步的原始商品数据 |
| 三方申码记录 | `item_sales_apply` (businessModel=3) | 三方商品申码和匹配状态 |
| 匹配事件 | `MatchingIndustryLibrariesEvent` | 行业库匹配请求，批次 25 条 |

## 正常处理过程

### 开放平台同步路径（createThirdGoodsOriginal）

1. 解析 `OpenThirdBaseEvent.data`，按 erpNo 去重
2. 查询已存在的 erpNo：`itemThirdStoreOriginalInfoMapper.getExistsErpNoList`
3. 新 erpNo 写入 `item_third_store_original_info`，状态 `AWAIT_APPLY(0)`，来源 `THIRD_ERP_SYNC`
4. 事务提交后发送 MQ 到 `thirdItemCreateAfterStorageSyncService` 进行库存资格匹配

### 申码记录创建路径（createThirdGoods）

1. erpNo 去重和 `filterExistErpNo()` 过滤
2. 批量写入 `item_sales_apply`：applyType=GOODS(2)，businessModel=THIRD_PARTY(3)，状态 TO_EXTRACT(2)
3. 发送行业库匹配 MQ（批次 25 条）：`matchingIndustryLibrariesRocketService` → topic `item_matching_industry_libraries`
4. 发送清洗 MQ：`itemCleanApplyBuildService`

### erpNo 双重过滤（filterExistErpNo）

1. 查询商品表 `item_store_info`：按 erpNo + storeId + isDuplicate=0
2. 查询申码表 `item_sales_apply`：按 erpNo + storeId + status 非 INVALID(98)
3. 已存在的 erpNo 推送异常信息到开放平台：`ThirdExceptionInfoEnum.ITEM_CREATE_EXISTS`
4. 已完成(6)的申码记录重新触发 `applySendOpen()`

### 行业库匹配结果处理

同步 fillThirdItemCreateInfo 先请求行业库再执行特管检查，特管条目跳过响应解析，不代表未请求行业库。CC 异步处理方法已注释迁出，不能从此同步实现推断 consumer 的全部分支。

| 匹配结果 | 状态 | 说明 |
|---|---|---|
| 数据中台无返回 | MATCH_FALSE(9) | 匹配失败 |
| 空匹配列表 | MATCH_FALSE(9) | 匹配失败 |
| 部分匹配（matchType=1） | TEMPORARY_STORAGE(12) | 待确认 |
| 完全匹配（厂家+包装+工艺标签） | TO_BE_RELEASED(14) | 待发布 |
| 完全匹配但无有效源商品 | QUALIFICATIONS_TO_BE_SUBMITTED(10) | 待提交资质 |

### 经营范围和生产企业校验

- `checkStoreJspAuthV2`：校验 jspClassifyNo/newClassifyCode/groupProdscopeno 是否在店铺经营范围内
- `checkHolderAndManufacturerAuthV2`：生产企业必须持有人或厂家名称与店铺企业名称一致

### 三方 MQ 批量创建路径（batchSaveSaleApplySfByMq）

1. Web/Dubbo 入口在 `applyWayType=BATCH_JK` 时转入 `ItemSalesApplyToSfApiImpl#batchSaveSaleApplySfByMq`
2. 方法外层带 `@Transactional`，每条 `ItemStoreMatchingCO` 再显式开启 `PROPAGATION_REQUIRES_NEW` 新事务
3. 匹配、经营范围、生产企业和模板条件均通过时，写入 `item_store_info`、扩展表、完成状态的 `item_sales_apply`、价格关系和三方 MQ 日志，单条事务提交后调用 `applySendOpen`
4. 校验失败或匹配失败时，写入或更新失败申码记录；存在同 erpNo 老申请时会把较早记录置为 INVALID(98)
5. 单条处理发生未捕获异常时，当前条目事务回滚并记录日志，方法继续处理后续条目；当前代码不会为该异常条目额外落一条失败申码记录
6. 外层事务提交后使用 syncItemStoreIds 发通知；该列表在单条事务提交前加入 ID，因此单条回滚也可能留下待通知 ID

## 状态变化与必要结果

| 表面 | 必要结果 | 代码或运行证据 |
|---|---|---|
| 数据库 `item_third_store_original_info` | 开放平台同步的原始记录写入 | `itemThirdStoreOriginalInfoMapper.batchSaveInfoList()` |
| 数据库 `item_sales_apply` | 三方申码记录创建，初始状态 TO_EXTRACT(2) | `iItemSalesApplyService.saveBatch()` |
| MQ `item_matching_industry_libraries` | 匹配请求发出，批次 25 条 | `matchingIndustryLibrariesRocketService` |
| 数据库 `item_sales_apply` | 匹配结果回写，状态更新为待发布/待确认/匹配失败 | `backWriteItemSalesApply()` |
| 数据库 `item_store_info`（三方 MQ 批量创建） | 单条成功时创建门店商品，失败或异常条目不创建 | `batchSaveSaleApplySfByMq()` |
| 数据库 `item_sales_apply`（三方 MQ 批量创建） | 校验失败时创建或更新失败申码记录；单条异常回滚时不额外落失败记录 | `batchSaveSaleApplySfByMq()` |
| MQ 基本信息/图片同步 | 外层事务提交后按缓存的 ID 列表发送；需注意单条回滚可能残留 ID | `TransactionSynchronization#afterCommit()` |

## 失败表现

- erpNo 已存在：推送异常信息到开放平台，不创建新记录
- 特管药品：状态设为 SUBMIT_FALSE(7)，原因"特管药品"
- 经营范围不匹配：SUBMIT_FALSE(7)，原因"当前店铺暂无此经营范围"
- 生产企业名称不一致：SUBMIT_FALSE(7)
- 三方 MQ 批量创建单条异常：当前条目事务回滚并记录日志，不影响后续条目；异常条目不会自动落失败申码记录

## 重试与补偿

- 定时器重检（cleanType=3）：仍为 QUALIFICATIONS_TO_BE_SUBMITTED 或 TEMPORARY_STORAGE 状态时降级为 MATCH_FALSE(9)
- 失败重提：通过 `retrySalesApplyFail` 重新过滤和校验
- 三方 MQ 批量创建单条异常：当前代码未发现自动补偿任务，需要依赖日志、上游重发或人工补偿重新进入创建链路

## 并发、顺序与幂等

- 三方 MQ 批量创建按条目开启 REQUIRES_NEW；CC backWriteItemSalesApply 先通知再批量更新，不具有相同事务边界
- erpNo 查询过滤用于减少重复，不能替代并发唯一约束验证

## 关联规则

`PA-APPLY-004`, `PA-APPLY-005`, `PA-APPLY-007`, `PA-APPLY-008`

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/third/salesapply/service/ItemSalesApplyToThirdApiImpl.java`：`createThirdGoodsOriginal`（行 329-387）、`createThirdGoods`（行 434-486）、`filterExistErpNo`（行 527-587）
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/salesapply/service/ItemSalesApplyToSfApiImpl.java`：`batchSaveSaleApplySfByMq`（行 541-798）、`retrySalesApplyFail`（行 2302-2361）
- `item2/jzt-item-web/jzt-item-infras/src/main/java/com/jzt/zhcai/item/store/remote/ItemSalesApplyToSfDubboApiClient.java`：`batchSaveSaleApplySf`（行 147-190），`applyWayType=BATCH_JK` 时转入 MQ 批量创建路径
