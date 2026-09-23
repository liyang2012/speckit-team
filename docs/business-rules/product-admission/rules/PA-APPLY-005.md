# PA-APPLY-005 三方申码行业库匹配状态机

## 状态

有效。最后核验：2026-09-19。

## 规则

本卡核验 CC 的同步匹配结果处理与回写方法；三方异步匹配方法已从 CC 注释迁出，不以本卡证明 consumer 的全部实现。行业库匹配结果决定候选申码状态：数据中台无返回或空匹配列表 → MATCH_FALSE(9)；部分匹配（matchType=1）→ TEMPORARY_STORAGE(12)待确认；完全匹配（厂家+包装+工艺标签全部通过）→ TO_BE_RELEASED(14)待发布；完全匹配但无有效源商品 → QUALIFICATIONS_TO_BE_SUBMITTED(10)待提交资质。特管药品直接设为 SUBMIT_FALSE(7)。定时器重检（cleanType=3）时，仍为 QUALIFICATIONS_TO_BE_SUBMITTED 或 TEMPORARY_STORAGE 状态的记录降级为 MATCH_FALSE(9)。

## 适用范围

- 包含：三方申码的行业库匹配过程
- 排除：合营申码的预检匹配（getApplyForFastApply）

## 必要结果

| 表面 | 必须成立的结果 |
|---|---|
| 数据库 `item_sales_apply` | 匹配结果回写到申码记录状态字段 |
| MQ `item_matching_industry_libraries` | 异步发起入口按批次 25 条发出；同步 fillThirdItemCreateInfo 每批 50 条 |

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/third/salesapply/service/ItemSalesApplyToThirdApiImpl.java`：`thirdItemCreateQOListProcessor`（行 811-1098），匹配逻辑
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/third/salesapply/service/ItemSalesApplyToThirdApiImpl.java`：`backWriteItemSalesApply`（行 1351-1396），定时器降级逻辑

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/third/salesapply/service/ItemSalesApplyToThirdApiImpl.java#createThirdGoods`：本次复核补充证据
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/third/salesapply/service/ItemSalesApplyToThirdApiImpl.java#fillThirdItemCreateInfo`：本次复核补充证据

## 验证案例

- **前提**：三方商品在数据中台有完全匹配，厂家、包装和工艺标签均满足当前代码口径
- **动作**：行业库匹配
- **结果**：状态更新为 TO_BE_RELEASED(14)

- **前提**：三方商品在数据中台仅有部分匹配（matchType=1）
- **动作**：行业库匹配
- **结果**：状态更新为 TEMPORARY_STORAGE(12)

- **前提**：定时器重检，记录状态为 QUALIFICATIONS_TO_BE_SUBMITTED
- **动作**：定时器触发 backWriteItemSalesApply
- **结果**：状态降级为 MATCH_FALSE(9)

- **前提**：三方商品厂家和包装均通过，源商品未标注糖度但目标商品名称包含"有糖"
- **动作**：行业库匹配
- **结果**：当前代码按弱匹配通过糖度校验，并写入 sugarTag=2；该结果需业务确认是否符合标签口径

- **前提**：三方商品厂家和包装均通过，人工/天然标签依赖目标商品名称判断
- **动作**：行业库匹配
- **结果**：当前代码存在人工/天然分支复用糖度未标注变量的实现，需按实际样本复核是否造成误匹配

## 异常与补偿

定时器降级机制作为补偿，将长期挂起的中间状态降级为匹配失败。

## 当前代码风险

工艺标签匹配（糖度/浓缩/人工或天然）存在已确认的代码级弱匹配风险：糖度允许源商品未标注时匹配目标"有糖"并写入 `sugarTag=2`，浓缩仅区分"非浓缩"/"浓缩"/双方未标注，人工/天然分支存在复用糖度未标注变量的实现；该风险不影响当前状态机事实，但需要业务确认是否接受该弱匹配口径。

## 来源与冲突

- 代码行为：匹配状态机在 thirdItemCreateQOListProcessor 方法行 811-1098 确认；糖度、浓缩、人工/天然标签判断在同方法行 927-985 确认
- 业务人员口径：未提供
- 需求或设计文档：未找到
- 冲突：无

## 维护信息

- 最后核验：2026-09-19
- 关联规则：`PA-APPLY-004`, `PA-APPLY-007`
- 关联需求：无
