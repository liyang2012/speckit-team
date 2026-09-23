# MC-SYNC-002 活动品处理必须保持四阶段顺序

## 状态

有效，2026-07-12 已修正阶段异常边界描述。

## 规则

普通活动品创建、更新、售罄恢复和删除必须按 `tran -> noTran -> redis -> es` 顺序处理。事务段有独立 `try/catch`，失败立即返回 `false`。`noTran`、`redis`、`es` 三段共用另一个外层 `try/catch`：多数具体 Handler 会自行捕获异常并继续，但异常一旦逃出当前 Handler/阶段，就会跳过当前责任链余项以及尚未调用的后续阶段；外层记录日志后 `handActive` 仍返回 `true`。

## 适用范围

自营和三方 `handActive`。`PRICE_ONLY` 不适用，它只执行 `esPrice`。非 `DELETE/PHYSICAL_DEL` 操作还会先查询原品主表；查不到时直接返回 `true`，四阶段均不执行。该查询在事务段的 `try/catch` 之外，查询本身抛异常时会向调用方传播。

## 必要投影

- `tran`：门店商品和活动关系等事务链。
- `noTran`：商圈、库存、价格、文件、限销等非事务链。
- `redis`：活动品缓存及不可上架原因等。
- `es`：搜索、分类、平台分类、销售投影。

各阶段内部 Handler 顺序以 `ConcreteHandlerConfig#initHandlers` 为准。当前事务链 9 个 Handler：第 5 位新增 `ItemStorePriceActiveRuleHandler`，位于扩展表之后、渠道状态之前；Redis 关系 Handler 随之成为第 8 位，仍不随 DB 回滚。`tran` 在进入链前将空 `isDuplicate` 归一为 1，非 1/2 值抛异常。非事务链仍为 16 个 Handler，最后的 `ItemAutoOnShelftHandler` 仅在 NEW 时调用 `autoOnShelf`，捕获异常并记录 error；它不会回滚已完成事务，也不会因为被捕获的异常阻断后续 Redis/ES，具体门禁见 `MC-SHELF-001`。

启动时，`MultipleCodeHandleService` 通过 `@DependsOn("concreteHandlerConfig")` 等待四条链全部组装完成后才初始化；组装抛异常则阻止服务及依赖它的消费者初始化。RocketMQ Spring 2.3.0 会在监听器 Bean 初始化后注册并启动消费容器，因此不能仅依赖所有单例最终都会初始化。未组装的 `next=null` 会被 `Handler.process` 当作链尾正常结束，可能造成部分处理成功；该依赖约束覆盖自营、三方和裂变创建共用的处理服务。

## 代码证据

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/service/impl/ProductFissionCreateService.java`：专属创建编排及事务提交后的异常边界
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/core/ProductFissionCreateMQListener.java`：顺序消费及重试上限
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/handle/tran/ItemStorePriceActiveRuleHandler.java`：规则写入参与创建事务
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/dto/ItemStoreActiveCreateQO.java`：`normalizeCreateType`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/pricestrategy/mapper/ItemStorePriceActiveRuleMapper.java`：按店铺与原品查询有效规则
- `item2/jzt-item-web/jzt-item-app/src/main/java/com/jzt/zhcai/item/fission/service/ProductFissionService.java`：生成消息标识
- `item2/jzt-item-web/jzt-item-app/src/main/java/com/jzt/zhcai/item/fission/service/ProductFissionCreateRocketService.java`：按店铺与原品顺序发送

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/handle/Handler.java`：本轮源码复核补充

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/self/service/impl/ItemStoreSelfCreateApiImpl.java`：`handActive`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/third/service/impl/ItemStoreThirdCreateApiImpl.java`：`handActive`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/handle/MultipleCodeHandleService.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/handle/ConcreteHandlerConfig.java`：`initHandlers`

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/handle/notran/ItemAutoOnShelftHandler.java#ItemAutoOnShelftHandler#create`：非事务链末尾自动上架异常边界

## 验证案例

- **Given** 一个合法新增活动品消息。
- **When** `handActive` 执行。
- **Then** 先完成事务链，再依次执行非事务、Redis 和 ES；事务异常时后三段和结果消息都不执行。

- **Given** 事务段成功，但 `noTran` 中有异常逃出具体 Handler。
- **When** 异常到达 `handActive` 的后三段共享 `try/catch`。
- **Then** `redis` 和 `es` 不再执行，`handActive` 仍返回 `true`；任务必须记录为残缺投影并进入补偿核验。

- **Given** 处理服务先于配置注册，初始化完成时立即发起处理。
- **When** Spring 创建处理服务及其显式依赖。
- **Then** 首次调用完整执行事务 9、非事务 16、Redis 2、ES 4 个 Handler；组装失败时不得执行任何 Handler。隔离生命周期测试见 `MultipleCodeHandleServiceInitializationTest`，真实 MQ 启动联验未执行。

## 异常与补偿

具体 Handler 已捕获的异常通常允许责任链继续；逃出 Handler 的非事务或 Redis 异常会跳过后续阶段，ES 异常则结束 ES 链。上述场景下 `handActive` 仍返回 `true`。必须通过 `MC-CONS-001` 检查残缺投影，并选择指定重放或 Redis 修复。

## 来源与冲突

- 代码行为：两条 `handActive` 的两个异常边界、基类 `Handler.process` 和 Handler 配置已核验。
- 业务人员口径：本轮未提供新增口径。
- 需求文档：现有 Spec 未改变该四阶段顺序。
- 冲突：未发现已知冲突。

## 维护信息

- 最后核验：2026-09-22（Codex发布前增量源码审校；复核记录见 [发布收敛记录](../../../experiments/multiple-code-understanding/release-closure/README.md)；未执行真实中间件验收）
- 启动顺序专项核验：2026-09-22，范围和验证结果见[修复记录](../../../../specs/021-product-fission-zy/verification/handler-startup-order-2026-09-22.md)。
- 关联规则：`MC-ACT-002`、`MC-CONS-001`
- 特例：`PRICE_ONLY`

## 商品裂变创建特例（2026-09-21，本地实现）

`ProductFissionCreateService#create` 在顺序消费线程中检查有效规则后按 NEW 执行四阶段，不调用旧 `Self.handActive`，不发送营销创建结果。旧消息 null/缺失 isDuplicate 显式归一为1；新入口显式2。Consumer复用已有 pricestrategy DO/Mapper；`ItemStorePriceActiveRuleHandler` 注册在 tran 内，规则写失败抛异常。商品、关系、规则 DB 事务提交即创建成功；后续阶段逃出异常只记录失败，消息重投发现有效规则即 ACK，不引入恢复阶段。

`activeId` 由 Web 在准入通过后按 Asia/Shanghai 格式化 yyyyMMddHHmmss 为 Long 一次；`activeTimestamp` 仍为 epoch 毫秒。该时间标识不能作为全局唯一性证明；代码未实现碰撞后换 ID。若 DB 插入抛出唯一约束异常，将沿事务路径抛出，本轮未查物理索引，不能证明所有并发重复都被数据库挡住。新监听器使用 `reconsumeTimes >= 3` 时记录失败并结束消息，否则重抛；耗尽结束不代表 DB 创建成功。

`findEffectiveByOriginal` 只以 `storeId + originalItemStoreId + status=1 + isDelete=0` 判断已有有效规则，不比较消息 `activeId` 或价格参数。命中即在原品校验和四阶段之前返回；因此重投既不重新克隆，也不重放失败投影。创建成功与必要投影全部一致分别按本规则和 `MC-CONS-001` 判断。

2026-09-22 当前实现还在进入事务链前将 type2 的 `activityLabelItemId` 显式设为字符串 `"0"`。这是独立裂变创建路径的赋值，不代表取得营销标签，也未改变事务提交、后置异常捕获或有效规则命中即返回的边界。

证据：`ProductFissionCreateService`、`ProductFissionCreateMQListener`、`ItemStorePriceActiveRuleHandler`、`ConcreteHandlerConfig`；`ProductFissionCreatePipelineTest`、`ProductFissionRuleHandlerTest`、`ProductFissionCreateMQListenerTest`。真实事务回滚及投影一致性仍待 dev 联验。
