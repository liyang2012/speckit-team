# 三方申码失败重提

## 触发条件与入口

三方申码失败数据可从页面入口再次提交。2026-09-20 局部复核当前 CC 实现和 Consumer 本地实现，修正去重、状态、通知顺序及异常重投描述；未执行实际申码或 MQ 验证，关联规则原审校日期不因此刷新。

- HTTP 入口：`POST /item/third/salesApply/retrySalesApplyFailInfo`
- HTTP 入口：`POST /item/salesApplyToSf/retrySalesApplyFailInfo`；当前源码仍声明此入口，不据日志文字判断环境迁移进度
- MQ 消费入口：`RetrySalesApplyFailToCommitListener` 监听 `ITEM_THIRD_RETRY_APPLY_INFO_TOPIC`，调用 Consumer 内的 `batch.salesapply.api.ItemSalesApplyToSfApi` 实现
- CC 的 `ItemSalesApplyToSfApiImpl.retrySalesApplyFail` 是另一份实现；不能因同名就把该监听器画成直接调用 CC

## 核心业务对象

| 对象 | 标识 | 当前职责 |
|---|---|---|
| 失败申码记录 | `item_sales_apply` (status=SUBMIT_FALSE/MATCH_FALSE) | 需要重新处理的失败记录 |
| erpNo | 三方商品编码 | 重提时再次去重 |

## 正常处理过程

1. **合并本批输入**：按 erpNo 收集到 Map，冲突合并函数取后者。保留的是输入中最后遇到的一条，不按更新时间选最新，也不在该步骤把其他 DB 记录改为 INVALID。
2. **erpNo 存在性过滤**：`filterExistErpNo` 查询目标店铺原品及申码表；申码表排除 REJECTED、SUBMIT_FALSE、INVALID 状态。命中已存在编码的本次输入随后设为 SUBMIT_FALSE，失败原因是“当前店铺erp编码已存在”。过滤过程还可能对已完成的旧申码记录调用 `applySendOpen`。
3. **经营范围获取**：从模板商品或标品补齐 jspClassifyNo、groupProdscopeno、newClassifyCode，再由 `fillThirdItemQO` 判断。
4. **经营范围与状态**：经营简码集合非空时，超范围设 SUBMIT_FALSE，通过则设 TO_BE_RELEASED 并清空失败原因；经营简码集合为空时，该分支不重设输入状态，不能预期自动待发布。
5. **组装更新并调用通知 helper**：逐条创建更新对象，调用 `applySendOpen` 后才执行最终 `updateBatchById`。helper 仅在对象、storeId 和状态非空且状态为 COMPLETED 时发送创建成功消息；普通重提得到 TO_BE_RELEASED 不满足该条件。
6. **批量更新**：保存组装的状态和失败原因。本方法未声明整体事务；返回或 helper 调用不证明外部通知、DB 和后续商品创建已完成。

## 状态变化与必要结果

| 表面 | 必要结果 | 代码或运行证据 |
|---|---|---|
| 本批输入 | 每个 erpNo 保留最后遇到的输入，未据此作废其他记录 | `retrySalesApplyFail` 的 Map 合并函数 |
| 数据库 `item_sales_apply` | 已存在或超范围失败；简码非空且范围通过才待发布；空简码不在该分支重设状态 | `fillThirdItemQO`、`updateBatchById` |
| 开放平台 | 仅 COMPLETED 对象符合成功消息条件；待发布不能当作创建成功 | `applySendOpen` |

## 失败表现

- erpNo 已在店铺中存在：直接标记失败，不进入匹配
- 经营范围不匹配：设置失败状态和超范围原因
- 经营简码为空：不保证状态前进；输入状态、后续更新和业务预期需要分别验证
- 通知 helper 早于批量更新，且重复记录过滤阶段也可调用；不能宣称统一“先成功写库后通知”

## 重试与补偿

- MQ 监听器捕获异常：`reconsumeTimes == 16` 时仅记录日志，其他值重新抛异常请求重投；这是源码分支，实际重投次数、调度与积压未验证，不把等于判断说成严格上限。
- 两份 `retrySalesApplyFail` 方法自身没有统一的内部重试/补偿循环。是否重新提交及剩余状态恢复，需要按具体入口和运行记录核验。

## 并发、顺序与幂等

- 同批 Map 合并不保证跨请求幂等、并发排他或重复消息无副作用；未见本方法以整体事务把存在性判断、通知与批量更新原子化。

## 关联规则

`PA-APPLY-004`, `PA-APPLY-005`

## 代码证据

- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/third/store/controller/ItemThirdSalesApplyController.java`：页面入口声明
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemSalesApplyToSfController.java`：另一页面入口声明
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/salesapply/service/ItemSalesApplyToSfApiImpl.java`：`retrySalesApplyFail`、`fillThirdItemQO`、`filterExistErpNo`、`applySendOpen`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/salesapply/service/ItemSalesApplyToSfApiImpl.java`：Consumer 本地同名实现及其辅助方法
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/RetrySalesApplyFailToCommitListener.java`：MQ 消费入口
