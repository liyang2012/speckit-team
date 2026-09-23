# 限销规则配置与投影

## 入口与处理过程

普通限销由 `ItemStoreLimitSaleApiImpl#batchSaveItemStoreLimitSale` 处理。商品>100、客户>500或组合数>2000时转 `batchSaveItemStoreLimitSaleSendMQ` 发送构建消息，不能把返回成功当作同步落库。小批量校验后可能先删旧记录并发送删除事件，再分批写入、发送插入事件；当前方法的事务注解已注释。

`ItemLimitSaleListener` 处理变化消息，查询当前有效期内的商品/标签规则，再按禁销/专销/白名单和渠道生成投影。type=5拼接 `limit_rule_no + '_' + area_type_code`。B2B保留isShow，智药通强制0-。Kafka发送不是ES落地回执。

活动品客户类型禁销走 `ItemActiveLimitApiImpl#addOrUpdate`，客户大类展开为小类；写入1行后才构建投影，无活动关系则跳过消息。其删除方法仅操作Mapper。该表不是商品分类表。

## 状态变化与必要结果

| 阶段 | 本地可核验事实 | 运行待验证 |
|---|---|---|
| 保存/异步构建请求 | 参数、批量分流、写入及消息调用顺序 | 真实DB结果、消息到达 |
| Consumer投影 | 当前有效记录、五维token、渠道字段 | 消费进度、重试结果 |
| Kafka发送 | esId/esIndex与规则字段 | 下游ES实际应用及缓存读取 |
| 查询 | 普通限销作用于已装配DTO | 页面和下单端真实阻断 |

## 失败与补偿

普通Consumer外层异常在reconsumeTimes=16时记录后返回，其他次数抛出；逐商品投影调用另有catch后继续，Kafka结果未等待。集团内码Consumer也有16次代码边界。不得承诺单条独立事务、全链必重试或自动保证最终一致。实际遗漏须按商品核对DB、消息、ES，并确认适用补偿入口。

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/limitSale/service/ItemStoreLimitSaleApiImpl.java#batchSaveItemStoreLimitSale`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/limitSale/service/ItemStoreLimitSaleApiImpl.java#batchSaveItemStoreLimitSaleSendMQ`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/ItemLimitSaleListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/ItemBlocLimitSaleListener.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/limitSale/service/ItemActiveLimitApiImpl.java`

## 关联规则

- [SR-LIMIT-002](../rules/SR-LIMIT-002.md)：五维与批量入口
- [SR-LIMIT-003](../rules/SR-LIMIT-003.md)：聚合展示字段
- [SR-LIMIT-004](../rules/SR-LIMIT-004.md)：ERP集团内码
- [SR-LIMIT-005](../rules/SR-LIMIT-005.md)：渠道差异
- [SR-LIMIT-006](../rules/SR-LIMIT-006.md)：活动品客户类型限制
