# IC-ESPROJ-001 Kafka ES 更新事件发送与 Redis 合并消费边界

## 状态

有效（当前源码/配置范围）。最后核验：2026-09-20（标题业务主题局部复核；其余未变化源码结论沿用 2026-09-19 审校）。运行行为未验证。

## 规则

EsCommonOptionServiceImpl的商品基础、上下架、限销和图片样例对空id直接返回，构造esid/index/esaction=UPDATE并通过kafkaTemplate.send发送JSON，未在这些方法等待Future确认。KafkaTopic仅定义路由常量，不证明下游ES已应用。

KafkaToRedisConsumer监听autoStartup=false并提供启动/停止入口；不同topic设置基础加载和TTL更新标志，handle转交RedisConsumerSave，异常重抛并在finally清理TLog。RedisConsumerSave仅处理save_version=V2与有效body/esid/目标索引；UPDATE移除null字段后合并，DELETE删除对应键。不能用null字段清空已有值。

saveRedis按商品锁tryLock(3,3,SECONDS)，锁失败抛ItemException；基础键缺失时仅允许的分支查DB初始化，否则不更新。已有值合并；需要更新TTL时，distribution_channel以btwob开头永久保存，其余一天，其他更新保留剩余TTL。Redis锁只限定该局部写入，不把DB/ES/Redis变成一致事务。

## 适用范围

仅Kafka生产样例与本地Redis消费实现；ES消费器/Logstash投递和落盘、在线listener状态、完整topic覆盖未验证。

## 必要结果

按本卡入口、条件、顺序与异常路径处理；声明发送、配置、任务入口与外围交付分别验证。

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/es/service/impl/EsCommonOptionServiceImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/common/kafka/KafkaTopic.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/common/kafka/consumer/KafkaToRedisConsumer.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/common/kafka/consumer/RedisConsumerSave.java`

## 验证案例

见 [生命周期验证矩阵](../verification/lifecycle-cases.md)。本轮源码/配置审校，未执行业务测试或中间件操作。

## 异常与补偿

RedisConsumerSave将ItemException重抛，JSON解析和其他Exception记录后吞掉；InterruptedException在内部转抛后仍可能被外层通用catch吞掉。因此不能声称所有消费失败都会重试或最终由Job修复。

## 当前代码风险

RedisConsumerSave将ItemException重抛，JSON解析和其他Exception记录后吞掉；InterruptedException在内部转抛后仍可能被外层通用catch吞掉。因此不能声称所有消费失败都会重试或最终由Job修复。

## 来源与冲突

GitNexus导航与当前源码/配置；历史全局一致性与运行承诺已纠正。保留原证据和审校历史，未提供外围运行/业务人员口径。

## 维护信息

- 最后核验：2026-09-20（局部复核范围见状态）
- 关联规则：无
- 关联需求：无
