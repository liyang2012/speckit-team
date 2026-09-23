# MC-COMP-001 指定投影能力可按原品重放

## 状态

有效。

## 规则

`fixSyncActiveInfo` 必须按输入的原品 ID 列表逐个发送聚合消息，并原样使用输入的 `methodNameList` 作为投影类型；补偿不能隐式扩大到未声明维度。

这里的范围约束指不额外拼接投影枚举。每个枚举内部的既有下游副作用仍会执行；特别是列表含主表或扩展表投影时，调度末尾会在原品属于三方且目标集合非空的条件下发送三方基础信息同步消息。Redis 正向集合为空时生产者不发送消息，见 `MC-SYNC-001`。

## 适用范围

原品变更聚合投影的 DB、Redis、ES 或 Kafka 局部修复。

## 必要投影

仅输入 `methodNameList` 对应的投影。执行后必须回查这些投影，而不是只检查 Job 成功。

## 代码证据

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/xxljob/handle/XxlJobHandler.java`：`fixSyncActiveInfoJobHandler`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/multiplecode/MultipleCodeSyncApiImpl.java`：公开 Dubbo 修复入口
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/service/impl/MultipleCodeSyncApiImpl.java`：`fixSyncActiveInfo`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/producer/AggMultiPleCodeRocketService.java`：`send`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/service/impl/ItemStoreCreateApiImpl.java`：`aggMultiPleCodeHandle`

## 验证案例

- **Given** 一个原品的 Redis 价格投影缺失，DB 价格正确。
- **When** 仅以对应 Redis 投影类型执行 `fixSyncActiveInfo`。
- **Then** Redis 恢复，未声明的 DB 和其他维度不被补偿流程主动改写。

## 异常与补偿

Job 参数错误或方法列表错误可能扩大影响或无法修复。执行前必须核对原品范围和枚举，执行后回查具体投影。

## 来源与冲突

- 代码行为：输入列表原样组装事件已核验。
- 业务人员口径：本轮未提供新增口径。
- 需求文档：未发现冲突。
- 冲突：未发现已知冲突。

## 维护信息

- 最后核验：2026-09-21（Codex增量源码审校；具体范围见本轮报告；未执行业务/运行验收）
- 关联规则：`MC-ENTRY-001`、`MC-SYNC-001`、`MC-CONS-001`
- Job：`fixSyncActiveInfoJobHandler`
