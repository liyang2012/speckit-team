# PRICE-016 价格策略消息投影与重推边界

## 状态

有效。最后核验：2026-09-19（Codex 当前源码审校；未执行业务运行验收）。

## 规则

三个单线程监听器按事件分别处理：客户策略 INSERT/UPDATE 查当前记录并发送策略 Kafka，ID 为普通数字、strategyBgType=3，随后发送店铺 Rabbit Fanout；商品客户策略 ID 为 CUSTPROD_+明细ID、背景2、itemType固定1，strategyType=1映射31、其他33，随后重算商品旗标。记录不存在时转DELETE。

ERP 新维护价监听器 INSERT/UPDATE 只按erpPk查商品并重算旗标，没有在该分支写策略索引；DELETE 才发送 erp_+erpPk 的策略删除消息，再尝试查商品更新旗标。因此不能从这三个监听器推出ERP策略新增投影已完成。核算成本日志消息是PRICE-010的另一条链，不是第四类策略索引消息。

策略消息发往 jzzc-item-erpnewprice；商品旗标发往 jzzc-item-ext，并为关联活动品分别发送。商品策略旗标SQL检查is_delete=0且end_time>now，ERP旗标另加erp_status=1且act_end_time>now；两者都未检查开始时间，不能将true解释成此刻已生效。ERP旗标接口缺ID返回true但不发送。

InitPriceStrategyApiImpl只有客户策略/商品客户策略两种重推：校验固定字符串后，查询ID列表并逐条同步发送INSERT。客户策略筛未删；商品策略筛未删且start_time<now<end_time。不是清空重建ES，不包含ERP新维护价全量，不保证清除历史孤儿记录。

## 适用范围

当前列明入口与当前源码；数据库、缓存、消息和下游投影的运行结果未验证。

## 必要结果

| 表面 | 必要观察点 |
|---|---|
| 策略消息 | 客户/商品新增更新及三类删除的准确ID与动作；ERP新增更新本监听无策略写入 |
| 商品旗标 | 当前SQL存在性及活动品逐条消息；不等于当前已生效策略 |
| 客户缓存 | 客户策略消息后Rabbit广播店铺ID，消费刷新结果单独验证 |
| 重推 | 两类候选ID的INSERT发送及后续实际落地；不宣称完整重建 |

## 代码证据

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/CustPriceStrategyListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/CustProdPriceStrategyListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/ErpNewPriceStrategyListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/pricestrategy/service/ProdPriceStrategyApiImpl.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/pricestrategy/service/ErpNewPriceApiImpl.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/mq/service/ItemCustPriceStrategyToMemoryFanoutService.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/kafka/KafkaTopic.java`
- `jzt-item-consumer/src/main/resources/mapper/pricestrategy/ItemCustProdPriceStrategyMapper.xml`
- `jzt-item-consumer/src/main/resources/mapper/pricestrategy/ErpNewPriceMapper.xml`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/pricestrategy/service/InitPriceStrategyApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/common/rocketmq/producer/CustPriceStrategyRocketService.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/common/rocketmq/producer/CustProdPriceStrategyRocketService.java`

## 验证案例

上述必要结果是源码推导的验证预期；验证矩阵见 `../verification/lifecycle-cases.md`，未执行。

## 异常与补偿

监听外层异常在reconsumeTimes==16时停止抛出，其他次数抛出重试；异步Kafka失败可能不被该catch观测。重推只重发当前候选，未见历史孤儿清理补偿。

## 当前代码风险

Kafka send未等待future；发送顺序不证明跨Topic/系统到达顺序。删除后查不到原商品时旗标可能不刷新。ERP活动品消息沿用原商品key但payload为活动品ID。固定校验字符串不构成已验证的外部访问控制。

## 来源与冲突

- 当前代码为本轮事实来源；业务人员口径未提供，不将未经确认的业务意图写成已满足要求。
- 文档旧描述不符处按当前实现修正；运行行为未验证。

## 维护信息

- 审校者：Codex；核验日期：2026-09-19；依据：当前源码。
- 责任 Owner / Reviewer：待指定；本轮审校者不替代维护责任人。

## 关键配置项

| 配置 Key | 源码默认值 | 生效条件 | 影响 | 证据引用 |
|---|---|---|---|---|
| es.itemPriceStrategy.index | 无内联默认值 | 策略消息组装 | 目标策略索引 | `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/CustPriceStrategyListener.java` |
| es.itemStoreSearch.index | 无内联默认值 | 商品及活动品旗标消息 | 目标商品索引 | `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/pricestrategy/service/ProdPriceStrategyApiImpl.java` |

以上仅为源码默认值，实际环境配置未验证。
