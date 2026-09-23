# IC-RETRY-001 按消费者区分重试、阈值吞错与死信配置

## 状态

有效（当前源码/配置范围）。最后核验：2026-09-19。运行行为未验证。

## 规则

AutoCrossStoreApplyListener在处理异常且reconsumeTimes恰好等于3时记录告警并返回，其他值抛异常；这不是统一core=3/nocore=16，也不是大于等于上限全部停止。电子首营样例分别为JzzcLicenseValidityListener=4（ORDERLY）、SalesApplyRejectedFromDzsyListener=16，详见IC-DZSY-001。

RabbitmqConfiguration多个工厂配置RetryStrategy.SAME，该框架枚举不能单独证明无限次、延迟或最终成功。LMIS队列声明x-message-ttl=600000毫秒并配置死信交换机/路由；这是队列TTL配置，不是某次业务失败后必定600秒投递的实测承诺。ItemValidityIncrementRetryHandler消费死信后捕获异常仅记录，没有本地再次重抛。

HysKafkaConsumer监听autoStartup=false，通过ApplicationReadyEvent启动配置的listener；dataFlag=1插入、9删除，其他直接返回，endFlag=Y时触发ES消息发送。catch后抛RuntimeException，本方法没有手动ack或无限重试定义；偏移提交/次数需容器配置和运行证据。

## 适用范围

仅上述RocketMQ/RabbitMQ/Kafka样例；具体业务重试不得按集群名称推断。

## 必要结果

按本卡入口、条件、顺序与异常路径处理；声明发送、配置、任务入口与外围交付分别验证。

## 代码证据

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/core/AutoCrossStoreApplyListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/mq/config/RabbitmqConfiguration.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/mq/handler/ItemValidityIncrementRetryHandler.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/kafka/consumer/HysKafkaConsumer.java`

## 验证案例

见 [生命周期验证矩阵](../verification/lifecycle-cases.md)。本轮源码/配置审校，未执行业务测试或中间件操作。

## 异常与补偿

精确次数分支返回可终止该次异常传播，但告警不是补偿；死信处理吞错；框架确认/重试策略及任务可用性未验证。

## 当前代码风险

精确次数分支返回可终止该次异常传播，但告警不是补偿；死信处理吞错；框架确认/重试策略及任务可用性未验证。

## 来源与冲突

GitNexus导航与当前源码/配置；历史全局一致性与运行承诺已纠正。保留原证据和审校历史，未提供外围运行/业务人员口径。

## 维护信息

- 最后核验：2026-09-19
- 关联规则：无
- 关联需求：无
