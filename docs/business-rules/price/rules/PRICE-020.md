# PRICE-020 V2 批量价格查询双源路由

## 状态

有效。最后核验：2026-09-19（Codex 当前源码审校；未执行业务运行验收）。

## 规则

getPrice先解析店铺价格类型映射，实际codeKey以MP_/CP_开头读ERP Redis Hash，否则DB按转换后的code查询。配置通过CommonCacheApi.getPriceTypeByRedis读取，实际是Redis读穿：未命中从DB加载并缓存10小时，并非纯本地内存；空配置/缺codeKey回退原始类型，读取或JSON解析异常不在本层兜底。

getPriceByPriceTypes把ERP实际codeKey与DB原始请求类型分组，先Redis后DB再合并；ERP结果map使用实际codeKey，DB使用原始类型，不统一返回原始别名。多类型DB分支与单类型分支存在“原始类型/转换code”的差别。DTO版本按请求商品和价格类型顺序输出，记录priceFlag、原始priceTypeCode和actual codeKey，跳过无价格项。

Redis按500商品一组，单价HGET、多价HMGET；这是每个pipeline的商品数，不限制价格类型数或总请求条数。DB查询不分组且按商品ID/价格类型筛选，没有额外storeId条件。

selectItemPriceList是另一入口：要求storeId/priceTypeCode/非空商品集合且最多1000；直接查ERP配置，无配置查DB，有配置level2替换X后读Redis；有配置但编码为空返回成功且无价格数据。selectItemYDJERPPriceList使用配置的药店ERP类型调用它。

## 适用范围

当前列明入口与当前源码；数据库、缓存、消息和下游投影的运行结果未验证。

## 必要结果

| 表面 | 必须成立的结果 |
|---|---|
| 路由 | MP_/CP_→Redis，其他DB；不同入口映射细节不同 |
| 分批 | Redis每批500商品；DB无本地拆批 |
| DTO | 保持输入顺序、跳过无价格、保留原始与实际类型 |
| 缓存 | 价格类型缓存未命中时会回填Redis；不写价格业务表 |

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/v2/service/ItemStorePriceV2ApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/commonCache/service/CommonCacheApiImpl.java#CommonCacheApiImpl#getPriceTypeByRedis`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/pricestrategy/PriceTypeMapper.xml`

## 验证案例

上述必要结果是源码推导的验证预期；验证矩阵见 `../verification/lifecycle-cases.md`，未执行。

## 异常与补偿

仅空配置/缺映射回退原始编码；外部异常传播，null ID pipeline可能错位，无补偿。

## 当前代码风险

单价pipeline跳过null商品ID发命令，但按原partition长度取返回，可能错位或越界；Redis/解析异常无本层降级。多价DB分支使用原始类型而单价用actual codeKey，映射到非ERP别名时结果可能不同。

## 来源与冲突

- 当前代码为本轮事实来源；业务人员口径未提供，不将未经确认的业务意图写成已满足要求。
- 文档旧描述不符处按当前实现修正；运行行为未验证。

## 维护信息

- 审校者：Codex；核验日期：2026-09-19；依据：当前源码。
- 责任 Owner / Reviewer：待指定；本轮审校者不替代维护责任人。

## 关键配置项

| Key | 源码默认值 | 生效条件 | 影响 | 证据引用 |
|---|---|---|---|---|
| store.pricetype.ydjerp | 无内联默认值 | selectItemYDJERPPriceList | 传入独立价格查询的药店ERP类型 | `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/v2/service/ItemStorePriceV2ApiImpl.java` |

以上仅为源码默认值，实际环境配置未验证。
