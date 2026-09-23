# PRICE-001 三方价格同步标识的已确认触发

## 状态

有效。最后核验：2026-09-19（Codex 当前源码审校；未执行业务运行验收）。

## 规则

价格同步标识消息请求开放平台重新推送商品价格，不能当作“价格值已完成同步”。本轮实际确认以下调用：

- Consumer `ItemPriceTrustListener.doEnd`：已有有效托管的三方商品结束托管后，若商品 isThirdErpPrice=1，构造含 itemStoreId、erpNo、thirdStoreId 的事件并发送。
- CC `batchReplaceItemStorePriceV2` 及已废弃 V3：按三方经营模式及 isThirdErpPrice=1 发送，代码位于审核分支之后，不以审核已通过或可售状态作为统一前置条件。
- 生产者发送到 `core_item-cc_third-item-open-price-flag`；消息体是请求标识及商品身份，不是保证包含有效 OpenPrice 的价格值。

原文把 `ItemPriceTrustListener.onMessage` 解释为“申码通过、价格合法、trustStatus=1 才发送”的入口没有源码依据，已删除这些虚构门禁。申码创建设置同步开关与首营成功回调是否另有推价路径，应从准入规则和实际调用点复核，不能由生产者名字/日志推断。接收开放平台价格的独立链见 PRICE-013。

## 适用范围

当前列明入口与当前源码；数据库、缓存、消息和下游投影的运行结果未验证。

## 必要结果

| 条件 | 当前结果 |
|---|---|
| 三方有效托管 END，isThirdErpPrice=1 | 请求开放平台重新推价 |
| 合营 END 或三方同步标识非1 | 此 END 分支不发送 |
| CC V2/V3 三方同步标识1且进入审核 | 此方法仍可发送标识请求，非审核成功后统一门禁 |
| 标识发送调用成功 | 只能证明本地发送调用完成；价格落库见独立消费链 |
| 任意申码成功 | 已列证据不足以证明必发送 |

## 代码证据

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/ItemPriceTrustListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/producer/ItemApplySendOpenPriceRocketService.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/config/Topics.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemStorePriceApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/common/rocketmq/producer/ItemApplySendOpenPriceRocketService.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/common/rocketmq/config/Topics.java`

## 验证案例

上述必要结果是源码推导的验证预期；验证矩阵见 `../verification/lifecycle-cases.md`，未执行。

## 异常与补偿

消息发送异常随调用点处理；没有通用定时补偿证据。申码通用触发尚无当前源码支持，运行外部推价与DataX一致性未验证，作为开放Gap。

## 当前代码风险

申码成功到该 topic 的通用触发约定没有在当前实际调用证据中建立，保留导航/确认待办。托管 END 消息在 DB 事务内发送，外部价格返回、补偿与 DataX 投影均未验证。V2/V3 不是全系统统一价格同步入口。

## 来源与冲突

- 当前代码为本轮事实来源；业务人员口径未提供，不将未经确认的业务意图写成已满足要求。
- 文档旧描述不符处按当前实现修正；运行行为未验证。

## 维护信息

- 审校者：Codex；核验日期：2026-09-19；依据：当前源码。
- 责任 Owner / Reviewer：待指定；本轮审校者不替代维护责任人。
