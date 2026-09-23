# POOL-COUNT-001 商品池 V1 数量统计与 ERP 标记装配

## 状态

有效（当前源码范围）。最后核验：2026-09-20（标题业务主题局部复核；其余未变化源码结论沿用 2026-09-19 审校）。运行行为未验证。

## 规则

Web 入口先按请求 storeId 查询 ZAD 分公司编码并传给 CC；CC 读取 ERP 开关并将 erpOpenFlag 设为字符串 1/0，然后逐项计数。

- `onShelf`：shelf_status=3；storeId、businessModelRange、非空 supplierId 是条件式附加过滤，并非强制必传。
- `toOnShelf`：shelf_status != 3；沿用上述条件，额外仅在 isDuplicate 非空时过滤。不能改写为固定 in(1,2,4)。
- `firstMarketingReview`：按 storeId 分别统计 TO_SUBMIT、TO_EXTRACT、TO_AUDIT、AUDITING 后相加；Mapper 明确要求 is_delete=0。该计数没有复用供应商、经营模式筛选。
- `inventoryWarning`：调用 selectWarningStoreItemCount；SQL 合并指定商品/默认策略，计算自有库存减自有专属和自有公共占用，小于 warning_value，另有上架、有效、ERP 可售、禁销排除及可选范围过滤。
- `immovablePin`：本入口固定为 0。

## 适用范围

仅 /item/store/count 对应 findItemPoolCount；不包含 findItemHomeCount 或三方专属统计。

## 必要结果

| 表面 | 必须成立的结果 |
|---|---|
| 当前入口 | 响应字段为 onShelf、toOnShelf、firstMarketingReview、inventoryWarning、immovablePin；不同计数有不同筛选口径。 |

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemStoreInfoApiImpl.java#ItemStoreInfoApiImpl#findItemPoolCount`
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemStoreInfoController.java#ItemStoreInfoController#findItemPoolCount`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/salesapply/ItemSalesApplyMapper.xml`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/store/ItemStoreInfoMapper.xml`

## 验证案例

传 storeId/businessModelRange/supplierId 时核对上下架计数条件；对比首营计数仅接收 storeId+状态；验证 isDuplicate 仅附加到待上架 wrapper。ERP 开关 true/false 对应 1/0。

以上为源码导出的待执行案例，本轮未执行业务测试。

## 异常与补偿

此方法未包裹统一兜底或事务一致性快照；缓存、RPC、Mapper 失败能否由外围处理须另查，不能承诺默认值或网关熔断。

## 当前代码风险

多次查询不是此方法声明的单一数据库快照；并发变更可能导致各计数观察时点不同。不能据上下架过滤推断首营计数的供应商隔离。

## 来源与冲突

- 代码行为：GitNexus 定位后阅读上述当前源码。
- 业务人员口径、需求文档：未提供。
- 历史 Wiki 的超范围保证已按源码收窄，原审校记录保留于 review.json history。

## 维护信息

- 最后核验：2026-09-20（局部复核范围见状态）
- 关联规则：无
- 关联需求：无
