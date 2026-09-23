# SR-LIMIT-006 活动品禁销按客户类型大类/小类限制

## 状态

有效（当前源码范围）；2026-09-19 核验。环境配置、DB/ES 投影结果及页面行为未执行运行验证。

## 规则

活动品的 `item_active_limit.limit_type` 表示**客户类型**大类(1)/小类(2)，不是商品分类。`limit_cust_originality` 保留输入用于展示；`limit_cust` 用于计算。

`ItemActiveLimitApiImpl.addOrUpdate` 校验商品ID和limitType，查询含已删除记录后新增/更新，写入恰好1行才调用updateEs。type=1时按businessType=3选择三方客户大小类映射，否则用通用映射，将选中大类展开为小类；type=2直接用输入，其他类型返回null。

`updateEs` 将小类构造为 `0-cust_type:<小类>`，结合活动关系、历史营销限制及已有全国禁销标志，发 Kafka `jzzc-item-active-limit`。找不到活动关系时直接返回，此时addOrUpdate仍可能返回true。特药活动品Listener是另一条事件更新入口，不等于该表的唯一持久化入口。

## 适用范围

- 包含：三方店铺后台活动品客户类型禁销配置和当前投影发送逻辑
- 排除：商品分类限制、普通限销五维、活动品创建全流程

## 必要结果

| 表面 | 必须成立的结果 |
|---|---|
| DB | 客户类型原始选择及展开值按输入写入 |
| Kafka消息 | 满足活动关系等条件时构建客户类型禁销token；发送完成和ES效果未验证 |

## 代码证据

- `item2/jzt-item-cc/jzt-item-infra/src/main/java/com/jzt/zhcai/item/limitSale/entity/ItemActiveLimitDO.java`：客户类型字段声明
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/limitSale/api/ItemActiveLimitApi.java`：增改/删除合同
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/limitSale/service/ItemActiveLimitApiImpl.java`：大小类转换、写入、Kafka发送、删除不发消息
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/ItemLimitSaleActiveListener.java`：特药活动品事件分支
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/kafka/KafkaTopic.java`：活动品限销topic

### 配置依赖

| 配置 Key | 源码默认值 | 生效条件 | 影响 | 证据引用 |
|---|---|---|---|---|
| `es.itemStoreSearch.index` | 未声明（注入表达式无默认值） | updateEs发送Kafka消息 | 指定投影目标，不等于ES已应用 | `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/limitSale/service/ItemActiveLimitApiImpl.java` |

## 验证案例

- **前提**：客户大类A映射到小类A1/A2，type=1
- **动作**：addOrUpdate
- **结果**：limit_cust为A1,A2，构建客户小类禁销token

- **前提**：type=2
- **动作**：转换
- **结果**：小类输入原样保留

- **前提**：写入1行但没有活动关系
- **动作**：updateEs
- **结果**：跳过投影，接口返回不能证明ES完成

## 异常与补偿

addOrUpdate无声明本地事务，DB写入后才调用投影；异常无本方法catch，Kafka发送结果未等待。del/physicalDel只操作Mapper，不在这两个方法内发投影消息。特药Listener在16次边界只记录，其余异常请求重试；不能推断Kafka下游重试策略。

## 当前代码风险

DB写成功不等于投影完成；未找到活动关系可静默跳过，删除入口也未在本方法触发投影。均登记为源码边界，实际影响需以专用运行数据核验；本轮不修改业务代码。

## 来源与冲突

- 代码行为：活动品限销实体、API 接口和 ES 同步 Consumer 均在源码中核验。
- 业务人员口径：未提供额外口径。
- 需求或设计文档：未找到独立需求文档。
- 冲突：无。

## 维护信息

- 最后核验：2026-09-19
- 关联规则：`SR-LIMIT-001`（校验优先级）、MC-LIMIT-001（一品多码限销投影）
- 关联需求：无
