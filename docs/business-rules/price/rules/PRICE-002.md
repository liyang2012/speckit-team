# PRICE-002 店铺自主定价允许的价格类型校验

## 状态

有效。最后核验：2026-09-19（Codex 当前源码审校；未执行业务运行验收）。

## 规则

`checkIndependentPricingTypeCode` 是允许类型校验，不创建商品独立价格，也不证明独立价格必定覆盖其他策略。storeId 或 priceTypeCode 为空时直接返回 true；店铺未开启自主定价时返回 true。仅当店铺开启时，查询 `item_independent_pricing_config` 中同 code 且 `is_delete=0` 的记录，未找到返回 false。

列表接口在 storeId 为空或功能关闭时返回空列表；开启时返回配置表的有效类型。配置 SQL 没有 storeId 条件，是开启店铺共用的有效类型集合。最终价选择见 PRICE-004；各保存入口是否调用本校验需分别确认（PRICE-008/009 已确认）。

## 适用范围

当前列明入口与当前源码；数据库、缓存、消息和下游投影的运行结果未验证。

## 必要结果

| 输入/开关 | 当前结果 |
|---|---|
| storeId 或 priceTypeCode 为空 | 校验 true |
| 店铺自主定价未开启 | 校验 true |
| 已开启且有效配置有该 code | true |
| 已开启但 code 未配置或已逻辑删除 | false |
| 类型列表且未开启 | 空列表 |

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/pricestrategy/service/ItemIndependentPricingApiImpl.java`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/dictitem/ItemIndependentPricingConfigMapper.xml`

## 验证案例

上述必要结果是源码推导的验证预期；验证矩阵见 `../verification/lifecycle-cases.md`，未执行。

## 异常与补偿

外部缓存/查询异常没有本层兜底；空参数true不能替代业务必填门禁。实际店铺开关、数据与售价覆盖效果未运行验证。

## 当前代码风险

空参数放行不等于参数合法，外围入口仍需自己的必填校验。当前文件不足以证明“独立价最高优先级”；旧文档的写表与覆盖价格承诺已移除。

## 来源与冲突

- 当前代码为本轮事实来源；业务人员口径未提供，不将未经确认的业务意图写成已满足要求。
- 文档旧描述不符处按当前实现修正；运行行为未验证。

## 维护信息

- 审校者：Codex；核验日期：2026-09-19；依据：当前源码。
- 责任 Owner / Reviewer：待指定；本轮审校者不替代维护责任人。
