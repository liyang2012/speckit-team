# PRICE-008 客户定价策略的区域重叠与自主类型校验

## 状态

有效。最后核验：2026-09-19（Codex 当前源码审校；未执行业务运行验收）。

## 规则

新增/修改先 `checkEditFlag`：查询同店铺、商品类型、价格规则且未删除记录，编辑时跳过自己；客户类型有交集时再看区域。任一方含全国 01 则冲突；否则区域相同，或同省前两位且其中一个编码包含另一个编码，判冲突。通过后调用 PRICE-002 的自主定价类型校验，最后 insert/update。

该类新增/修改没有声明客户数 100、商品数 1000/100 的限制，也没有价格类型与加点二选一的主动清空逻辑；这些原文混入了商品客户策略校验（PRICE-009）。新增和修改没有直接发送 ES 或 RabbitMQ，`syncCustPriceStrategyToEs` 是独立入口逐条发送增/删事件，不能将它自动等同于保存后已同步。

## 适用范围

当前列明入口与当前源码；数据库、缓存、消息和下游投影的运行结果未验证。

## 必要结果

| 条件 | 当前结果 |
|---|---|
| 修改时查询遇到自身记录 | 跳过自身 |
| 客户类型交集且任一全国 | 拒绝 |
| 类型交集、同省且区域编码包含 | 拒绝 |
| 自主定价开启而 code 无有效配置 | 拒绝 |
| add 内部出现异常 | catch 后返回 data=false |
| modify 内部出现异常 | 本方法不 catch |

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/pricestrategy/service/CustPriceStrategyApiImpl.java`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/pricestrategy/CustPriceStrategyMapper.xml`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/pricestrategy/service/ItemIndependentPricingApiImpl.java`

## 验证案例

上述必要结果是源码推导的验证预期；验证矩阵见 `../verification/lifecycle-cases.md`，未执行。

## 异常与补偿

add吞异常返回false，modify异常向上；null或短区域编码可能异常。ES重推独立入口不证明已执行或有定时兜底；运行未验证。

## 当前代码风险

重叠检测是先查后写，未看到该入口显式互斥锁，不能据此证明并发排他。区域字符串 null 或长度不足可能导致异常。add 虽声明事务但 catch 后返回 false，不保证所有异常触发回滚；modify 无事务注解。

## 来源与冲突

- 当前代码为本轮事实来源；业务人员口径未提供，不将未经确认的业务意图写成已满足要求。
- 文档旧描述不符处按当前实现修正；运行行为未验证。

## 维护信息

- 审校者：Codex；核验日期：2026-09-19；依据：当前源码。
- 责任 Owner / Reviewer：待指定；本轮审校者不替代维护责任人。
