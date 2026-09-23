# 监控与追踪配置导航

## 范围

本页是源码配置导航，声明存在不等于启动、注册、指标抓取、限流和追踪运行成功。各文件的核验范围以关联规则为准，未读取远程配置或调用外部系统。

## 处理阶段

1. 读取部署实际 profile 与配置来源。三份已声明 bootstrap 的共享配置 refresh=false；远程内容、客户端容错与刷新结果仍待验证。
2. 根据具体配置类创建 Redisson 与线程池。不同静态池/Bean 参数和拒绝策略存在差异，不是统一三池保证。
3. 指标依赖与 CC/front-server local 的 Dubbo指标开关是配置证据。CC bootstrap 的 Consul enabled=false，不据超时属性判定已启用。
4. Consumer MQ工具构建追踪头，消费切面建立上下文后执行目标，最终清理；另一生产者用 TLogMqWrapBean 协议。切面异常会重抛。
5. Sentinel 依赖存在，但资源和规则生效未验证；PC/APP Redis频控检查异常返回 null，解锁多步写不构成原子事务。

## 必要结果与失败边界

源码审校只确认相关配置与分支。实际 Bean 初始化、线程池拒绝、锁租期、Prometheus抓取、MQ上下文传播、Sentinel生效和定时任务交付需独立运行记录。不能承诺框架全库覆盖、任务不丢失、断连统一降级或自动补偿。

## 关联规则

`ES-ACTUATOR-001`、`ES-TLOG-001`、`ES-SENTINEL-001`、`ES-THREADPOOL-001`

## 代码证据

- `jzt-item-consumer/build.gradle`：actuator + prometheus + wotu-actuator + Sentinel 依赖声明
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/MqSendMsgUtil.java`：TLog traceId 写入 MQ message header
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/xxljob/config/XxlJobConfig.java`：XXL-Job 配置，executor 注册
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/common/thread/AsyncUtil.java`：SkyWalking RunnableWrapper 包装异步任务
- `item-front/item-front-web/src/main/java/com/jzt/zhcai/item/front/store/service/impl/PcRateLimitServiceImpl.java`：Redisson RRateLimiter 频率控制

原有其他源码指针继续保留作后续导航；ClickHouse、全局异常处理、XXL-Job配置的完整行为不由本轮六卡证明。
