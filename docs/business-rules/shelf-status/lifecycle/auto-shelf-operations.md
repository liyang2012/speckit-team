# 自动上下架与原因维护

## 入口与处理过程

StopReasonEnum包含自动恢复文案及原因层级；文案不是调度机制，不能凭非空文案认定一定有恢复执行。2026-09-19 核验的具体自动路径如下。

- ItemStopSaleApiImpl.updateStatusByStopReason先对oprateType=0候选执行putOnCheckCommon；按店铺/供应商调用CC V3，完整返回有效ID后才执行恢复。指定开票原因3另受isAssignpersonAutoOn开关控制。成本失败日志按实际尝试IDs交集保留，发Kafka日志事件，不在该方法写item_change_log DB。
- AssignpersonAutoShelfStatusListener在开启自动恢复时先做成本过滤，再调用checkAndUpdateShelfStatus；该调用进一步走V2。消费端V2成本段已注释，不能把它作为单独成本门禁。
- 新品自动上架先查店铺与核心证照，正常阻断DTO使候选待上架；RPC返回null时isShelfByChannal日志有空指针风险，不能保证正常回退。ZYT新建渠道仍被写入端强制待上架。
- 正常上下架日志由writer按changeLogType与当前QO状态分类，null+3为19、null+2为29；仅changeCreateUser/name改为系统。失败日志走独立的事件构造路径。

不可上架原因producer按商品顺序键发有序消息；consumer扩展原品/活动品，先DB增删后刷新Redis。CC读取不自动回源修复；V2按显式原因与经营模式处理、V3跳过原因12改实时判断。因此清除一条原因不保证最终可上架，其他门禁仍需成立。

## 完成条件

候选通过对应入口实际生效的门禁、状态正确写入，日志及外部投影独立取得证据。并未完成20余种原因所有触发/恢复路径的运行验收；其他来源保留Gap导航，不由枚举推导已覆盖。

## 失败与补偿

状态写入与updateStatusByStopReason的事务注解已注释，失败日志不存在所声称的独立DB事务。原因Consumer在重试次数等于16时记录后结束，不保证无限补偿。价格调用异常无helper降级，向上失败；Kafka投递与ES消费效果待运行核验。

## 代码证据

- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/store/enums/StopReasonEnum.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemStoreInfoApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemStopSaleApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/salesapply/service/ItemSalesApplyApiImpl.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/AssignpersonAutoShelfStatusListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/ItemCannotPutonReasonListener.java`

## 关联规则

- [SS-SHELF-004](../rules/SS-SHELF-004.md)
- [SS-SHELF-005](../rules/SS-SHELF-005.md)
- [SS-SHELF-007](../rules/SS-SHELF-007.md)
- [SS-SHELF-008](../rules/SS-SHELF-008.md)
