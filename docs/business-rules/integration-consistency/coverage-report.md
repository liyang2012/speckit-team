# integration-consistency 覆盖率扫描报告

- schema_version: 2
- wiki_revision: 19
- 规则数: 6
- 生命周期数: 2
- 验证案例数: 10

## 人工审校概况

- 已审校: 6
- 未审校: 0
- 需要复核: 0

## Gap

## 风险整改概况

- 已登记: 5
- 需要复核: 0

- COV-078171550BAB [open] [medium] open_item：提交后发送失败不能回滚已提交DB；普通发送和价格回调存在吞错。进程崩溃、回调未运行、外围处理失败需逐业务找到补偿与运行证据，不能以有XXL-Job替代证明。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-0A8736FFADC4 [closed] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-cc:集成与数据一致性 / 定时任务与补偿；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-1487C67432CA [closed] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：jzt-item-consumer:集成与数据一致性 / RocketMQ 核心消费；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-1ADE82959C79 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-web:集成与数据一致性 / RabbitMQ 事件处理；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-1E300E11ADAB [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-web:集成与数据一致性；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-227F80A00D8F [open] [medium] open_item：精确次数分支返回可终止该次异常传播，但告警不是补偿；死信处理吞错；框架确认/重试策略及任务可用性未验证。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-2463C921D34F [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-web:集成与数据一致性 / 定时任务与补偿；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-2503A5EC5AB3 [open] [medium] open_item：RedisConsumerSave将ItemException重抛，JSON解析和其他Exception记录后吞掉；InterruptedException在内部转抛后仍可能被外层通用catch吞掉。因此不能声称所有消费失败都会重试或最终由Job修复。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-25D039F55102 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item-front/item-front-web:集成与数据一致性 / RocketMQ 生产与事件；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-366202B5BCDB [open] [medium] open_item：SalesApplyToSY MAX=3，UpdateLicenseToDzsy与ItemLicenseToSY MAX=16；异常达到精确阈值告警并返回，其余重抛。false、空token、空回传可正常返回，无全局重试/补偿保证。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-3C443C3CE4E0 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：jzt-item-consumer:集成与数据一致性 / ERP、开放平台与外围系统；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-406B9AA0AF8D [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-web:集成与数据一致性 / RocketMQ 核心消费；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-419921617F0F [closed] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-cc:集成与数据一致性 / 消息基础设施；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-4FE4A136BC3E [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-web:集成与数据一致性 / 缓存、搜索与数据投影；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-59FD0FF8C88E [closed] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-cc:集成与数据一致性 / Kafka 集成；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-5AC03B194D71 [closed] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：jzt-item-consumer:集成与数据一致性 / Kafka 集成；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-62112A48E346 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：jzt-item-consumer:集成与数据一致性 / RocketMQ 生产与事件；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-622B6877B553 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：jzt-item-consumer:集成与数据一致性 / 缓存、搜索与数据投影；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-6AE2F3077744 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item-front/item-front-web:集成与数据一致性 / 缓存、搜索与数据投影；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-6C212C4CC8FC [closed] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：jzt-item-consumer:集成与数据一致性 / RabbitMQ 事件处理；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-6E318C7A67B7 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item-front/item-front-web:集成与数据一致性 / 消息基础设施；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-6E7728221595 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-cc:集成与数据一致性 / RabbitMQ 事件处理；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-7ABE316D5DFC [closed] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-cc:集成与数据一致性 / 缓存、搜索与数据投影；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-7E6265B139ED [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-web:集成与数据一致性 / 消息基础设施；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-86F1B191F774 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：jzt-item-consumer:集成与数据一致性；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-8813E36018D7 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-cc:集成与数据一致性 / RocketMQ 核心消费；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-91CAAFD5B4F7 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：jzt-item-consumer:集成与数据一致性 / 消息基础设施；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-94131E60B7FB [closed] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：jzt-item-consumer:集成与数据一致性 / RocketMQ 非核心消费；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-9FEB722BD139 [open] [medium] open_item：cron间隔不是执行完成时限，Hermes延迟不保证8分钟兜底；样例无20000页约束证据。HTTP失败后的框架重试、配置pause_other字符串含义和实际清队列行为需引擎/运行核验。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-A1680FE79FE6 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item-front/item-front-web:集成与数据一致性；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-B1121EDFC119 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item-front/item-front-web:集成与数据一致性 / RabbitMQ 事件处理；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-B1CC6FE8150B [closed] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-cc:集成与数据一致性 / RocketMQ 生产与事件；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-C6CA456FF893 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-web:集成与数据一致性 / ERP、开放平台与外围系统；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-CFE7366D18EA [closed] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：jzt-item-consumer:集成与数据一致性 / 定时任务与补偿；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-DC8BC92C6282 [open] [medium] open_item：XXL异常报告失败不等于自动重试，空参数报告成功不等于修复；税务刷新失败可能留下空缓存，实际调度、失败告警和恢复需运行核验。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-E41C072A2F60 [closed] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-cc:集成与数据一致性 / ERP、开放平台与外围系统；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-ECC0DA360F96 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-web:集成与数据一致性 / RocketMQ 生产与事件；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-EE27CAF36D2A [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-cc:集成与数据一致性；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
