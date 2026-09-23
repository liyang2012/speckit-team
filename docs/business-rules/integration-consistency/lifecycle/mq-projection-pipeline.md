# mq-projection-pipeline：已验证阶段与边界

本页是具名入口导航，阶段可能属于独立链路。事实以规则卡及当前源码为准；最后核验2026-09-19，运行交付未验证。

## 入口与处理过程

1. 确认业务入口是否实际注册事务回调，及回调是MQ还是直接RPC；按具体方法检查异常是否传播。
2. Kafka生产样例构造投影消息，返回不表示ES写入完成。Redis是独立消费者，需核对listener是否启动、版本/索引门禁。
3. Redis UPDATE去null后局部持锁合并；DELETE删指定键。锁不能保证与ES/DB同一事务。
4. 失败按各消费者的精确阈值、catch和容器配置处理，不能套用全局重试次数。
5. 定位具体补偿/刷新入口后，仍需核验参数、运行调度、受影响投影与恢复结果；空参数的任务成功不是修复证明。

## 关联规则

- [IC-TXMQ-001](../rules/IC-TXMQ-001.md)
- [IC-ESPROJ-001](../rules/IC-ESPROJ-001.md)
- [IC-RETRY-001](../rules/IC-RETRY-001.md)
- [IC-COMPEN-001](../rules/IC-COMPEN-001.md)

## 代码证据


- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/common/rocketmq/MqSendMsgUtil.java` -- MQ发送路由（core_前缀 vs 默认）
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/config/Topics.java` -- 785行RocketMQ Topic定义
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/common/kafka/KafkaTopic.java` -- Kafka topic常量定义
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/es/service/impl/EsCommonOptionServiceImpl.java` -- Kafka ES投影核心
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/common/kafka/consumer/KafkaToRedisConsumer.java` -- Kafka->Redis消费同步
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/common/kafka/consumer/RedisConsumerSave.java` -- Redis安全写入（分布式锁）


## 验证边界

原证据指针保留供继续溯源。跨仓调用必须核对具体提供/消费接口；配置存在、回调注册、消息发送及任务返回都不能替代实际投影核验。

## 必要结果

具名本地入口的分支、调用与返回按关联规则逐项核对；整体交付需对账消息、目标字段和时间。当前仅完成源码审校，未验证线上一致性。

## 异常与补偿

按具体入口区分吞错、重抛、任务失败及空操作；补偿需另证调度启用、参数正确、目标覆盖和恢复结果，不能由任务名称推定。
