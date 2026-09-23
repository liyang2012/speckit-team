# 旅程连接源码复核笔记

本笔记记录 2026-09-19 Codex `review_journey_governance` 逐段读取的源码及边界，用于后续独立审校。它不是 `review.json`，没有确认连接，没有刷新语义日期或发布基线。最终正文、依赖规则与证据稳定后，必须重新 prepare，实际复核再 mark；不得只复制新指纹。

GitNexus 使用 `@item-domain/item2/jzt-item-cc` 的 `context` 查询 `thirdItemCreateQOListProcessor`、`initItemInfo` 和带文件限定的 `amsChangeItemDetailStorage`，以及 `@item-domain/jzt-item-consumer` 的带文件限定 `updateItemShelfStatus`。AMS 查询有接口分派 lower-bound 提示，未将图谱结果视为完整调用链。下面连接以当前源码为依据。

## JOURNEY-01

证据文件：`item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/third/salesapply/service/ItemSalesApplyToThirdApiImpl.java`。

| 连接 | 规则/完成条件 | 顺序 | 事务与异常 |
|---|---|---|---|
| E01 | `fillThirdItemCreateInfo` 将输入按 50 分批，处理后累加返回 QO；未在此承诺数据库落库 | 当前源码 2654 附近依次构建匹配参数、调用 `matchingIndustryLibraries`、调用 `thirdItemCreateQOListProcessor`、累加结果 | 该方法未声明本地事务注解，也没有本地 catch；异常路径不能描述为已完成整个批次 |
| E02 | processor 的特药 true 分支设 `SUBMIT_FALSE`、失败原因和异常条目，然后跳过本条后续处理 | 当前源码 826 方法，849 附近特药分支先于正常返回结果的后续匹配处理；行业库外部调用已在前面发生 | 当前分支直接改入参 QO 并 continue；不证明申码表已经更新，不声明订单/门店商品/上下架结果 |

待依赖规则核验：PA-APPLY-005、PA-APPLY-007。尤其原 PA-APPLY-007 “不进入匹配流程”应限定成“处理匹配结果时不进入后续正常结果处理”。

## JOURNEY-02

库存证据：`item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/storage/service/ItemStorageApiImpl.java`。

价格证据：`jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/CostAccountingPriceRealChangeListener.java`。

| 连接 | 规则/完成条件 | 顺序 | 事务与异常 |
|---|---|---|---|
| E01 | AMS 入口首先处理多仓路径；该调用返回后检查默认仓配置 | 246 附近 `amsChangeItemDetailStorage` 第一项业务调用为 `amsStorage`；392 附近为多仓实现 | 外层有事务声明，但实际代理生效未验证；多仓方法内部 catch 记录错误及指标，finally 按锁持有状态释放。方法返回不证明多仓写入成功 |
| E02 | 仅默认仓配置/消息仓/商品/锁等条件通过后写默认 AMS 表；旧版本严格大于新版本才跳过，版本相等继续 | 多仓调用后才进行默认仓判断；取得锁、查旧版本、构建/写 AMS，再根据两个开关决定是否写旧库存表 | `tryLock(10,5,SECONDS)`；try 中异常被 catch 记录后仍可返回成功；默认仓后的 MQ 块当前注释。不能承诺自动重试或统一最终一致 |
| E03 | `getCompareCostAccountAndSalePriceMap` 返回非空映射时，以 key 集合发起 B2B 下架调用 | 67 附近 `onMessage` 中先比较，再 `updateItemShelfStatus`；100 附近下架请求设置 btwob、TAKE_DOWN、原状态 PUT_ON 和成本倒挂原因 | consumer 本地代码没有包裹下架与通知的共同事务；异常进入 onMessage catch。此连接只到下架调用，不能单凭返回证明所有投影完成 |
| E04 | 下架调用正常返回后才进入 `sendMessage`；采购员/主管及 HR ID 条件决定是否发起通知 | `onMessage` 源码中 update 调用先于 sendMessage；后者遍历 DTO 并分别检查人员字段 | 通知调用可能抛异常并使消费者重试；实际收件、去重与下架副作用一致性未验证。不能把“执行通知方法”写成“人员已收到消息” |

待依赖规则核验：INV-STOCK-001、PRICE-011。库存和价格是独立入口，不声明两者之间的有向连接。

## JOURNEY-03

证据文件：`item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/limitSale/service/ItemLimitSaleEsHandler.java`。

| 连接 | 规则/完成条件 | 顺序 | 事务与异常 |
|---|---|---|---|
| E01 | DTO/渠道转换有效，既有证照/状态/机构/时间处理后 `effectiveStatus==1` 才继续 | `initItemInfo` 437 附近初始化；后面依次商品商圈、自营集团内码、自营好药师，每步重新判断状态 | 此段装配 DTO，不能推断跨服务事务；异常没有在本方法统一 catch 后转为允许购买 |
| E02 | 前序检查后状态仍为 1 才调用普通 `checkLimitSale` | 531 附近明确 if；普通白名单无法解除之前已阻断的状态 | 当前 DTO 判定不证明 ES 或订单服务成功；上下文加载异常策略需要独立查证 |
| E03 | 客户信息非空，按 saleType 选择药九九/智药通字段；白名单、禁销、专销按 flag 短路 | `checkLimitSale` 1099 附近：白名单先设 flag；未命中才禁销，仍未命中再专销 | 本方法本身没有 ES 查询和统一 catch；不将此优先级推广成整个商品域的绝对白名单优先 |
| E04 | 普通限销返回后仅状态仍为 1 且活动品标记为 1 才调用活动品规则，随后返回 DTO | `initItemInfo` 尾部实际先 `checkLimitSale` 再 `checkLimitMarket` 再 return | SR-LIMIT-006维护客户类型配置及投影；本边单独读取checkLimitMarket调用，不声称两入口投影闭环；此边没有订单写入、库存扣减或定时释放 |

待依赖规则核验：SR-LIMIT-001、004、005、006。额度与订单预占保留为独立阶段导航，不在本契约内增加未经定位的连接。
