# PRICE-006 合营商品级与店铺级环形加价

## 状态

有效。最后核验：2026-09-19（Codex 当前源码审校；未执行业务运行验收）。

## 规则

`getHyRoundAddPriceMap` 要求客户类型、区域非空，从已有正最终价、合营商品及**卖方商品 branchId 已开启电商 ERP**中选候选；不检查买方店铺的 ERP 开关。区域候选为全国 `01` 及输入区域的 2/4/8 位前缀。

先尝试商品级策略。仅当开始、结束时间都存在时按时间过滤；命中会标记已加价，单体或连锁客群选择对应加价值。然后加载供应商及商品黑名单，最后尝试店铺级策略：已被商品级命中的商品先跳过，两个黑名单仅排除**店铺级加价**。商品级策略不存在或不满足时间时仍可能进入店铺级。

店铺策略从缓存返回的区域候选列表取第一个满足 `原价 > minPrice && 原价 <= maxPrice` 的条目；此处不另排序“最精确区域”。加价类型 2 为原价乘百分比，其他类型按固定加价值；差额两位 `UP`，最终价为原价加差额。不存在符合配置时保留原价。

## 适用范围

当前列明入口与当前源码；数据库、缓存、消息和下游投影的运行结果未验证。

## 必要结果

| 条件 | 当前结果 |
|---|---|
| 自营/三方、非正价、卖方 branch ERP 未开启 | 不进入候选 |
| 商品级策略命中且商品在黑名单 | 商品级加价保留，黑名单不回退它 |
| 无商品级命中且命中任一黑名单 | 跳过店铺级加价 |
| 原价等于区间下限/上限 | 下限不命中，上限命中 |
| 商品级策略过期 | 可继续尝试店铺级策略 |

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/pricestrategy/service/SalePriceDubboApiImpl.java`

## 验证案例

上述必要结果是源码推导的验证预期；验证矩阵见 `../verification/lifecycle-cases.md`，未执行。

## 异常与补偿

没有配置时保留原价，但异常没有统一catch兜底；商品日期单端缺失、店铺日期空、商品ID黑名单混店铺风险保留。实际配置和运行结果未验证。

## 当前代码风险

商品黑名单最终以商品 ID 集合判断；跨店铺混合批次隔离需核验。商品级日期只在两端均存在时判断，店铺级日期访问没有相同空值保护。缓存/Redis 错误不等于自动保留原价。

## 来源与冲突

- 当前代码为本轮事实来源；业务人员口径未提供，不将未经确认的业务意图写成已满足要求。
- 文档旧描述不符处按当前实现修正；运行行为未验证。

## 维护信息

- 审校者：Codex；核验日期：2026-09-19；依据：当前源码。
- 责任 Owner / Reviewer：待指定；本轮审校者不替代维护责任人。

## 关键配置项

| 配置 Key | 源码默认值 | 生效条件 | 影响 | 证据引用 |
|---|---|---|---|---|
| hyRoundAddPrice.individualCompanyTypes | 3,5,6 | 客户类型匹配 | 选择单体加价值 | `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/pricestrategy/service/SalePriceDubboApiImpl.java` |
| hyRoundAddPrice.chainCompanyTypes | 2,4,7 | 客户类型匹配 | 选择连锁加价值 | `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/pricestrategy/service/SalePriceDubboApiImpl.java` |

以上仅为源码默认值，实际环境配置未验证。
