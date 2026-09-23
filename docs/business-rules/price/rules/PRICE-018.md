# PRICE-018 合营门槛加价与特殊加价规则

## 状态

有效。最后核验：2026-09-19（Codex 当前源码审校；未执行业务运行验收）。

## 规则

门槛策略按店铺/区域/价格区间管理；价格匹配为minPrice < 原价 <= maxPrice，priceType=1固定、2百分比，按客户类型区分单体/连锁。商品特殊加价按itemStoreId/区域管理。两种save入口的operateType=0均在店铺已存在策略时拒绝新增；时间统一成开始日00:00:00到结束日23:59:59，新增/变化记录分500条保存并记录差异日志，再执行显式删除列表。

特殊加价上限从Redis读取，默认2000；实际检查本次DTO列表size，不是数据库现存+本次新增总数，不能宣称店铺累计永不超限。保存后只对变化/删除涉及商品注册afterCommit通知。

门槛变化afterCommit用RabbitMQ Fanout广播店铺ID；特殊加价也是RabbitMQ EventTemplate事件（非旧卡所写RocketMQ）。Consumer Handler调用本仓本地ItemHyCustProdPriceStrategyApiImpl更新Redis，不是CC同名实现。SQL选择未删除且end_time>=now策略，包括尚未开始者，按更新时间倒序；按逗号拆区域组装Hash，无记录删除整个key，有记录删旧field再putAll，均不设置TTL。CC提供同名同步和按100条游标初始化入口。

黑名单请求表示整份替换（空列表清空），商品/供应商各最多1000。DB更新前按店铺tryLock(10秒等待,10秒租期)，商品后供应商；方法finally释放锁后事务才提交。afterCommit用另一个缓存锁tryLock(5,5)刷新Redis Set，先删再加；未获得缓存锁只记录后返回。黑名单影响门槛加价的价格计算范围见PRICE-006，不是禁止商品销售。

变更日志服务失败Response没有被调用方检查，不能把每次接口成功视为日志一定完整。CC及Consumer的门槛Fanout监听声明autoStartup=false，消息能否消费需运行确认。

## 适用范围

当前列明入口与当前源码；数据库、缓存、消息和下游投影的运行结果未验证。

## 必要结果

| 表面 | 必须成立的结果 |
|---|---|
| DB | 两类策略变化/删除及日志写入调用；返回值边界见风险 |
| RabbitMQ | 提交后发送门槛广播或商品级事件，不是RocketMQ |
| Redis | 特殊策略区域Hash，黑名单Set；真实缓存与消费未验证 |
| 初始化 | CC按100条游标、有计数上限；不替代运行补偿验收 |

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/pricestrategy/service/hy/ItemHyCustPriceStrategyApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/pricestrategy/service/hy/ItemHyCustProdPriceStrategyApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/pricestrategy/service/hy/ItemHyChangeCustPriceStrategyLogApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/pricestrategy/service/SalePriceDubboApiImpl.java#SalePriceDubboApiImpl#getItemJoinRoundAddPriceMemoryDTOByPrice`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/common/mq/service/ItemJoinRoundAddPriceToRedisService.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/common/mq/service/ItemJoinRoundAddPriceToMemoryFanoutService.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/common/mq/config/RabbitmqConfiguration.java#RabbitmqConfiguration#itemJoinRoundAddPriceToRedisService`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/common/mq/handler/fanout/ItemJoinRoundAddPriceToMemoryFanoutHandler.java`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/pricestrategy/hy/ItemHyCustProdPriceStrategyMapper.xml`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/mq/handler/ItemJoinRoundAddPriceToRedisHandler.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/mq/fanout/ItemJoinRoundAddPriceToMemoryFanoutHandler.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/pricestrategy/service/hy/ItemHyCustProdPriceStrategyApiImpl.java`
- `jzt-item-consumer/src/main/resources/mapper/pricestrategy/hy/ItemHyCustProdPriceStrategyMapper.xml`

## 验证案例

上述必要结果是源码推导的验证预期；验证矩阵见 `../verification/lifecycle-cases.md`，未执行。

## 异常与补偿

初始同步只遍历当前DB记录，不自动发现全部孤立旧key；事件异常传播，Fanout catch记录；无运行完成证据。

## 当前代码风险

黑名单DB锁在提交前释放且固定租期，缓存锁失败直接跳过；删Set后加成员不原子。特殊策略只限制请求size。afterCommit发送失败不能回滚已提交DB；门槛监听autoStartup=false且catch吞异常，日志失败Response未检查。

## 来源与冲突

- 当前代码为本轮事实来源；业务人员口径未提供，不将未经确认的业务意图写成已满足要求。
- 文档旧描述不符处按当前实现修正；运行行为未验证。

## 维护信息

- 审校者：Codex；核验日期：2026-09-19；依据：当前源码。
- 责任 Owner / Reviewer：待指定；本轮审校者不替代维护责任人。

## 关键配置项

| Key | 源码默认值 | 生效条件 | 影响 | 证据引用 |
|---|---|---|---|---|
| cache:ITEM:HY_CUST_PROD_PRICE_STRATEGY_COUNT | 2000 | 保存特殊加价策略 | 限制本次DTO列表数量 | `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/pricestrategy/service/hy/ItemHyCustProdPriceStrategyApiImpl.java` |

以上仅为源码默认值，实际环境配置未验证。
