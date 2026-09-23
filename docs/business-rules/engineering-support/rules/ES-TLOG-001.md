# ES-TLOG-001 TLog Consumer 集成与两种 MQ 传播样例

## 状态

有效（声明源码范围）。最后核验：2026-09-19。运行效果未验证。

## 规则

Consumer build.gradle 声明 TLog Dubbo/Feign/Web starter，logback.xml 使用 com.jzt.wotu.tlog 的 TLogLogbackTTLMdcListener 和 AspectLogbackEncoder。只确认声明，不把依赖存在等同于全链路追踪运行成功。

MqSendMsgUtil.buildMessage 将 TLOG_TRACE_KEY/TLOG_SPANID_KEY 写入 Spring Message header；traceId 空则新建，spanId 空则使用0。RocketMQHandlerLogAspect 拦截 consumer 包的 onMessage，读取 MessageExt 属性，traceId 空时新建，建立上下文后 proceed，finally 清理线程上下文。其 catch Throwable 会包装 RuntimeException 重抛，因此不能说追踪相关异常绝不影响业务。

UserDanwNmToCompanyIdService 是另一条真实发送路径：用 TLogMqWrapBean 包装事件后直接 rocketMQTemplate.syncSend。直接调用模板并不必然没有 trace，需看 payload/头及消费者协议。

## 适用范围

仅 Consumer 依赖、日志配置、工具/切面和包装生产者样例；不外推五仓全部日志、Kafka或全部异步链路。

## 必要结果

| 表面 | 必须成立的结果 |
|---|---|
| 源码声明 | 仅按上文文件/方法确认配置和处理分支；部署有效配置与运行结果独立核验 |

## 代码证据

- `jzt-item-consumer/build.gradle`
- `jzt-item-consumer/src/main/resources/logback.xml`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/MqSendMsgUtil.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/aop/RocketMQHandlerLogAspect.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/producer/UserDanwNmToCompanyIdService.java`

## 验证案例

逐项检查上文配置值与分支；对实际环境检查配置来源、成功路径、失败传播和并发边界。本轮只读源码，未启动服务、未压测、未访问外部系统。

## 异常与补偿

切面 Throwable 会重抛；普通工具 syncSend 有记录吞错路径，另有 syncSendStrict 检查 SEND_OK 并抛错。追踪失败/发送失败不能统一认定业务继续。

## 当前代码风险

仅 Consumer 依赖、日志配置、工具/切面和包装生产者样例；不外推五仓全部日志、Kafka或全部异步链路。

## 来源与冲突

GitNexus 定位与当前源码复核；历史全库/运行保证已收窄。业务口径与需求未提供，旧记录保留于 review.json history。

## 维护信息

- 最后核验：2026-09-19
- 关联规则：无
- 关联需求：无
