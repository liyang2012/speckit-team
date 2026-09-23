# engineering-support 覆盖率扫描报告

- schema_version: 2
- wiki_revision: 14
- 规则数: 6
- 生命周期数: 2
- 验证案例数: 6

## 人工审校概况

- 已审校: 6
- 未审校: 0
- 需要复核: 0

## Gap

## 风险整改概况

- 已登记: 0
- 需要复核: 0

- COV-0DD862CA86B0 [open] [medium] open_item：仅依赖选择及上述频控方法；内部 starter 自动配置、Nacos 内容、资源生效和熔断降级未验证。具体前台规则见 FQ-RATE-001。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-40DA552D3A44 [open] [medium] open_item：仅上述配置和两个调用样例；不再声明所有调用均 tryLock、所有 finally 都检查持有者、全库 leaseTime 最大为300秒或 Redis 故障统一降级。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-4765E667D1C9 [open] [medium] open_item：仅声明文件中的依赖/本地配置。端点路径、鉴权、Prometheus 抓取、Dubbo 指标实际注册和线上 Consul 状态均未验证。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-A84880F07C05 [open] [medium] open_item：仅 Consumer 依赖、日志配置、工具/切面和包装生产者样例；不外推五仓全部日志、Kafka或全部异步链路。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-E1961A2956D5 [open] [medium] open_item：共享配置的内部内容、客户端缓存/启动容错、网络区域、动态刷新成功和 Dubbo 重建影响均需实际配置或框架/运行证据；不再宣称 Nacos 断连必然启动失败且无缓存。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-F8450AD9D3CE [open] [medium] open_item：仅声明的五个配置/工具文件；MQ/Dubbo框架池、全库调用清单和运行上下文传播未验证。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
