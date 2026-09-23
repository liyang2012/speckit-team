# PRICE-013 三方 ERP 入站价格同步与部分完成边界

## 状态

有效。最后核验：2026-09-20（入站同步的业务对象与入口局部复核；其余未变化源码结论沿用 2026-09-19 审校，未执行业务运行验收）。

## 规则

三方店铺商品的 ERP 价格入站同步由 `ThirdPriceSyncListener.syncThirdPriceV2` 处理，分别尝试未完成申码的原始资料价格和已申码商品价格更新。这不是库存入站入口，也不证明商品创建完成会自动触发同步。

真实 MQ 链是 Consumer `ThirdPriceSyncListener → ItemStorePriceService → ItemStorePriceDubboApiClient → 本地 ItemStorePriceApiImpl`；名字中带 Dubbo 的 client 对此价格方法注入的是本地 ItemStorePriceApi，不能与 CC 同名方法合并。两份实现独立核对，Consumer 额外发送维护价变更事件。

监听器先检查三方店铺和开放平台 appJoinStatus/interfaceJoinStatus 都开启，批次须 1~10000。先尝试未申码完成原始资料价格异步变更，再按 ERP 编号找到已申码原品；商品同步标志转换后为 0 的跳过，标志为 1 才查询有效托管并跳过托管商品，剩余调用本地 V2。

V2 销售价必须非空、>0、<=999999999，不合法则提交异常信息；成本和零售价独立判断相同数值区间，无效仅不纳入更新。因此销售价无效并不一律阻断该行合法成本/零售价。销售价和零售价比较旧值，仅变化时写；成本直接纳入 upsert。

销售价每 500 行写 DB，随后多码同步，再 Redis pipeline 删除整个商品价格 hash 并仅写本次价格类型，随后异步日志；零售价写扩展表后发基础资料同步及多码，成本写关系表。店铺自动上架开启且销售价发生变化时，筛候选发送 B2B 上架事件，随后发送比价变更消息；这里没有 afterCommit 注册。

## 适用范围

当前列明入口与当前源码；数据库、缓存、消息和下游投影的运行结果未验证。

## 必要结果

| 条件 | 当前结果 |
|---|---|
| 开放平台开关查询异常 | 返回 false，监听器按未开启终止 |
| 商品标记1且存在有效托管 | 跳过三方 ERP 入站价格 |
| 销售价非法但成本/零售价合法 | 销售价报异常，其他合法维度仍可入更新集合 |
| 销售价与旧值相同 | 跳过该价写入及相关销售价变化事件 |
| 中途缓存/同步失败 | 前面DB可能已写；方法返回失败，监听器抛出触发重试 |
| 异常重消费次数恰为16 | 记录最大重试日志，不继续抛出 |

## 代码证据

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/core/ThirdPriceSyncListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/store/service/ItemStorePriceService.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/store/remote/ItemStorePriceDubboApiClient.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/store/api/impl/ItemStorePriceApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemStorePriceApiImpl.java`

## 验证案例

上述必要结果是源码推导的验证预期；验证矩阵见 `../verification/lifecycle-cases.md`，未执行。

## 异常与补偿

开关查询catch false，V2 catch失败使监听器重试到==16；但已写价同值会跳过缓存等未完副作用。null DTO提前解引用、非0/1标志、全hash删除和最后branch来源保留风险，运行未验证。

## 当前代码风险

两份 V2 均没有方法事务；DB、Redis、消息分阶段执行。失败后重试因数据库价格已相同，可能跳过此前未完成的缓存/多码/通知，不能视为可靠补偿。pipeline 不提供事务原子性且删除整个 hash 可能移除其他类型。dto 在空判断前已解引用；商品同步标志非0非1时可能绕过托管查询；输入 branchId 取最后商品。

## 来源与冲突

- 当前代码为本轮事实来源；业务人员口径未提供，不将未经确认的业务意图写成已满足要求。
- 文档旧描述不符处按当前实现修正；运行行为未验证。

## 维护信息

- 审校者：Codex；核验日期：2026-09-20（局部复核范围见状态）；依据：当前源码。
- 责任 Owner / Reviewer：待指定；本轮审校者不替代维护责任人。
