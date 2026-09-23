# PA-APPLY-002 合营候选新品类型与非新品提交提示

## 状态

有效。最后核验：2026-09-19。

## 规则

当前首营商品列表不按近三年 `first_sale_time` 计算新品类型：本级 SQL 固定返回 `newProductType=0`，上级固定为 `2`，标品固定为 `1`。`first_sale_time` 作为查询字段返回，不是当前候选筛选门禁。

合营批量导入 `matchingItemStore` 从行业库候选 ERP 编码调用 `getItemStoreIdInfo(..., type=1, branchId)`。当前 CC 直接透传 Mapper，SQL 按本分公司、有库存、ERP 启用/可售、经营简码非空、原品及特殊展示标记筛选，在排序后取一条；没有 `first_sale_time` 三年阈值条件。

非新品（applyType=2）正式提交时，`getFistSaleTimeNum` 查询已注释，`fistSaleTimeNum` 固定为 0，所以近三年购进记录不构成提交拦截，也不据此设置 TO_ERP_SUCCESS；返回 `statusHint=1` 并继续非新品状态流转。

## 适用范围

- 包含：合营首营商品列表候选标记、合营非新品申码（applyType=2, businessModel=2）
- 排除：新品申码（applyType=1）、三方申码

## 必要结果

| 表面 | 必须成立的结果 |
|---|---|
| 首营商品列表 | 本级候选固定 0、上级固定 2、标品固定 1 |
| 批量匹配 | type=1 按当前 SQL 过滤；不声称按首批购进日期排除老编码 |
| 非新品提交 | AUDITING 状态与 statusHint=1；ERP 推送另按 PA-APPLY-001 判断 |

## 代码证据

- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemSalesApplyController.java#matchingItemStore`：行业库候选调用 type=1 老码查询
- `item2/jzt-item-web/jzt-item-app/src/main/java/com/jzt/zhcai/item/store/service/ItemStoreInfoService.java#selectSalesApplyItemByPage`：补 branchId 后调用 CC
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemStoreInfoApiImpl.java#selectSalesApplyItemByPage`：顺序加载本级、上级、标品
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemStoreInfoApiImpl.java#getItemStoreIdInfo`：直接透传 Mapper
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/store/ItemStoreInfoMapper.xml`：上述 SQL 的固定类型与老码筛选
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/salesapply/service/ItemSalesApplyApiImpl.java#saveSalesApply`：fistSaleTimeNum 固定为 0

## 验证案例

| 场景 | 当前源码预期 |
|---|---|
| 本级 first_sale_time 为空、超三年或近三年 | 均不因该日期改变 newProductType=0 |
| 上级候选 / 标品候选 | 分别固定 newProductType=2 / 1 |
| type=1 老码满足本分公司、库存等既有条件，但购进日期为空 | 没有三年日期门禁；仍可参与 LIMIT 1 排序 |
| 非新品近三年有或没有购进记录 | 当前固定 statusHint=1，不走已注释查询的成功分支 |

## 异常与补偿

列表标记不写库，无补偿。提交阶段无自动补偿，需按新品申码流程重新提交。

## 当前代码边界

旧文档中的 `FirstSaleTimeEligibilityUtils.thresholdDate()` 和三年 SQL 条件在当前检出实现中不存在；本次按当前源码修正，不将历史描述当作现行规则。日期相关业务意图需要另行确认，不能由此推断当前实现满足历史需求。

## 来源与冲突

- 当前源码：2026-09-19 核对上述入口与 SQL。
- 旧文档和当前实现存在差异，本卡已收敛到当前实现；历史三年门禁业务意图未作确认。
- 未连接数据库或执行申码，运行行为未验证。

## 维护信息

- 最后核验：2026-09-19
- 关联规则：`PA-APPLY-001`
- 关联需求：无
