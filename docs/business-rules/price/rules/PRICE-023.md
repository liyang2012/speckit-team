# PRICE-023 开放平台价格查询多版本逻辑

## 状态

有效。最后核验：2026-09-19（Codex 当前源码审校；未执行业务运行验收）。

## 规则

先读取 Redis 版本开关，再校验请求；按平台、店铺查询未删除且启用的策略，SQL按关系sort升序。没有策略返回410。首条strategyType=2走 `getSalePriceListV5`，只返回其map命中的商品；其他类型依关系配置顺序填价，并非五种类型的固定优先级。

大类1调用商品价格接口按codeKey查询；2/3从ERP价读取；4仅在配置了该项时以请求invoicePrice填充，未配置时不是统一兜底。各填充方法本身都跳过已有非零价格。开关严格等于V2时，每轮还先过滤空/零商品；其他值（缺失按V1）走旧分支。

ERP新维护价V2跳过无客户身份项：每个客户的ES结果按策略类型/更新时间排序后，对每商品取首个正价，再跨客户取最大正价；不是所有命中策略的全局最高价。ES查询每次最多10000条并带时间、删除及状态过滤。V1先以itemStoreId建立结果map，最终却用erpNo取值，可能无法回填；并非“V1覆盖已有价格、V2才保护”。

## 适用范围

当前列明入口与当前源码；数据库、缓存、消息和下游投影的运行结果未验证。

## 必要结果

| 表面 | 必须成立的结果 |
|---|---|
| 路由 | type2走V5；其他按sort关系填价 |
| 价格 | 已有非零价跳过；开票价仅在配置项中参与 |
| 新维护价V2 | 每客户每商品首正价，再跨客户取最大 |
| 运行边界 | Redis版本值、ES命中完整性和实际返回未验证 |

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/open/service/OpenPlatformPriceImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/pricestrategy/service/PriceSourceService.java`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/openPrice/ItemOpenPriceStrategyMapper.xml`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/dictitem/service/enums/PriceTypeEnum.java`

## 验证案例

上述必要结果是源码推导的验证预期；验证矩阵见 `../verification/lifecycle-cases.md`，未执行。

## 异常与补偿

ES查询捕获异常返回空结果；V5捕获后仍有空指针风险；无写补偿，不承诺查询失败自动降级。

## 当前代码风险

V1按erpNo读取Long itemStoreId键；V5异常捕获后使用 data!=null || !data.isEmpty()，data为null仍会空指针。Redis读取在入参校验前，故不能声称参数错误或Redis异常均安全降级。

## 来源与冲突

- 当前代码为本轮事实来源；业务人员口径未提供，不将未经确认的业务意图写成已满足要求。
- 文档旧描述不符处按当前实现修正；运行行为未验证。

## 维护信息

- 审校者：Codex；核验日期：2026-09-19；依据：当前源码。
- 责任 Owner / Reviewer：待指定；本轮审校者不替代维护责任人。

## 关键配置项

| Key | 源码默认值 | 生效条件 | 影响 | 证据引用 |
|---|---|---|---|---|
| ITEM_OPEN_ERPNEWPRICE_PRICE_STRATERY_VERSION | V1（读取为空时） | 自定义策略；严格等于V2启用新分支 | 价格填充与ERP新维护价算法 | `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/open/service/OpenPlatformPriceImpl.java` |
| es.itemPriceStrategy.index | 无内联默认值 | ERP新维护价ES查询 | 读取价格策略索引 | `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/pricestrategy/service/PriceSourceService.java` |

以上仅为源码默认值，实际环境配置未验证。
