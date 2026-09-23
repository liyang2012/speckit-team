# MC-ACT-001 营销活动消息分流与活动商品仅调价字段合同

## 状态

业务口径有效，2026-06-11 已确认；`PRICE_ONLY` 的原品到活动品 ID 映射已在自营和三方代码中对齐。

## 规则

消息必须先按 `ActivityMQType` 校验 `mqType`。删除维度优先处理并返回，`PRICE_ONLY` 独立处理并返回，其余消息分别执行活动维度和商品维度；未知位、空值和非正数不进入业务处理。

营销活动消息中的 `insertItemStoreId[].itemStoreId` 永远是原品 ID。需要操作活动品时，消费侧必须通过活动关系解析活动品 ID；`PRICE_ONLY` 的 ES `es_id` 使用解析后的活动品 ID。

`PRICE_ONLY` 消费方法的注释假定三个业务字段非 null，但当前证据未包含营销生产者实现，消费侧也未对此做非空拦截；活动关系查询不额外过滤删除态。Listener声明ORDERLY和4条消费线程；实际队列有序交付仍需Broker/消费者运行证据。

Listener 对非空商品对象的 `activityLabelItemId` 空值校验只在店铺遍历 lambda 内返回，并未整体终止消费；它不能作为“整条消息已拦截”的保证。`PRICE_ONLY` 必须恰好等于 256，与其他位组合时不合法。

### 仅调价字段合同

自营和三方店铺的营销活动商品仅调整价格或供应商隐藏时，`PRICE_ONLY(256)` 走搜索轻量更新。这里的“展示状态”只指供应商隐藏，不代表商品上下架、禁销或所有展示状态；此路径不计算活动价格，也不执行完整商品变更链。

字段来自 `storeMap[groupId].insertItemStoreId[]` 中的单个商品对象：

| 输入 | Java 类型 | 业务含义与处理 | Kafka 局部更新字段 |
|---|---|---|---|
| `itemStoreId` | Long | 原品 ID；按顶层 `activeId + activeType + originalItemStoreId` 查询关系得到活动品 ID | 活动品 ID 转字符串写 `es_id` |
| `minActivityPrice` | BigDecimal | 营销提供的活动价，直接透传，不在此计算最小值 | `min_activity_price` |
| `maxActivityPrice` | BigDecimal | 营销提供的活动价，直接透传，不在此计算最大值 | `max_activity_price` |
| `isHideStore` | Integer | 是否隐藏供应商，0否/1是；当前路径无取值范围校验 | `is_hide_store` |
| `activityLabelItemId` | String | 营销标识，写入 QO；不是本次发送的三个业务字段 | 不写入仅调价 Kafka Map |

空商品对象、空原品 ID 会被跳过；找不到关系不发送该商品，不自动创建活动品或回退更新原品。关系 SQL 不额外过滤删除态、活动状态或店铺条件，不能把“查到关系”视为“有效活动”的证明。

三个业务值非 null 是历史合同假设，消费侧未做非空拦截。`JSON.toJSONString(map)` 的普通 null 可能省略，不能解释为清空 ES、归零或默认值，参见 [Logstash 序列化约束](../../../engineering/logstash-serialization.md)。价格币种、小数位、负值限制和最小最大价的计算口径需取得营销现行合同，不能由字段名称或 BigDecimal 推导。

自营普通/特价 Listener 均进入自营实现，设置 `BusinessModelEnum.SELF_OPERATED`；三方普通/特价 Listener 均进入三方实现，设置 `BusinessModelEnum.THIRD_PARTY`。两个实现经 `handPriceOnly` → `MultipleCodeHandleService.esPrice` → `EsItemStorePriceOnlyHandler.update` → `updateESItemStorePriceOnly` 发送：自营到 `jzzc-item-base`，三方到 `jzzc-item-thirdinfo`。`es_index` 来自 `es.itemStoreSearch.index` 配置，`es_action=update`，消息 key 为索引值拼接活动品 ID，不能把环境索引名当作硬编码合同。

此分支不进入本服务 DB/Redis 写链；Kafka `send` 返回的 Future 在本方法中未等待或检查，不能据此确认 Broker 已接收、ES 已写入或搜索已更新。完成条件是正确活动品、正确经营模式路由、三个字段符合合同、无关字段保留且实际搜索可见；下游其他副作用需按配置另验。补偿应受控重放对应营销消息，不以原品聚合补偿替代。上述运行闭环未验证。

## 适用范围

自营和三方营销活动消息。原品变更聚合消息不适用。

## 必要投影

由命中的位决定：活动主信息、限销、商圈、商品变化、售罄恢复、删除或 ES 价格局部更新。

## 代码证据

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/service/impl/ItemStoreInfoActiveMinApiImpl.java`：本轮源码复核补充

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/handle/es/EsItemStorePriceOnlyHandler.java`：本轮源码复核补充

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/core/ItemStoreInfoActiveThirdCreateMQListener.java`：本轮源码复核补充

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/core/ItemStoreInfoActiveSelfCreateMQListener.java`：本轮源码复核补充

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/dto/ActivityMQType.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/self/service/impl/ItemStoreSelfCreateApiImpl.java`：`createItemStoreInfo`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/third/service/impl/ItemStoreThirdCreateApiImpl.java`：`createItemStoreInfo`
- 删除优先：两个实现的 `handleDeleteActivity` 后立即 `return`
- 价格专用：两个实现的 `handlePriceOnly` 后立即 `return`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/mq/dto/v2/ItemStoreInfoActiveMarketV2DTO.java`：输入字段、类型与隐藏供应商含义
- `jzt-item-consumer/src/main/resources/mapper/multiplecode/ItemStoreInfoActiveMapper.xml`：`getListWithDeleteByOriginalItemStoreIds`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/handle/MultipleCodeHandleService.java`：`esPrice`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/core/ItemStoreInfoActiveSpecialSelfCreateMQListener.java`：特价自营入口
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/core/ItemStoreInfoActiveSpecialThirdCreateMQListener.java`：特价三方入口
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/kafka/KafkaTopic.java`：实际 Topic 字符串

## 验证案例

- **Given** 一条 `mqType = MAIN_INFO | ITEM_CHANGE` 的合法消息。
- **When** 自营或三方 `createItemStoreInfo` 处理该消息。
- **Then** 活动维度和商品维度都执行，删除和 `PRICE_ONLY` 分支不执行。

- **Given** 一条 `mqType = PRICE_ONLY` 的消息，`insertItemStoreId[].itemStoreId` 为原品 ID。
- **When** 自营或三方入口处理该消息。
- **Then** 先查询活动关系得到活动品 ID，再以活动品 ID 作为 ES `es_id`，不得直接使用原品 ID。

## 异常与补偿

非法类型只记录告警并返回，不会自动进入补偿。若类型来源与业务口径不一致，按冲突门禁停止修改。

## 来源与冲突

- 代码行为：分流和原品到活动品映射已在自营、三方实现中核验；三方使用 `BusinessModelEnum.THIRD_PARTY` 路由到 `JZZC_ITEM_THIRDINFO`。
- 业务人员口径：2026-06-11 明确 `insertItemStoreId` 永远承载原品 ID。
- 需求文档：`specs/003-mq-type-optimize-price-only/` 描述类型维度和 `PRICE_ONLY`。
- 冲突：无。

## 维护信息

- 最后核验：2026-09-22（Codex 源码审校，补充仅调价字段、路由与异步完成合同；未执行运行验收）
- 关联规则：`MC-SYNC-002`、`MC-DEL-002`
- 关联 Spec：`003-mq-type-optimize-price-only`
