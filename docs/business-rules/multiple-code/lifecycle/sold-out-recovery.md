# 售罄与恢复

## 触发条件与入口

营销消息包含 `SOLD_OUT(16)` 或 `RECOVER_FROM_SOLD_OUT(32)`，经自营或三方商品维度分支进入 `handleSoldOutOrRecover`。

## 核心业务对象

- 原品 ID 与对应活动品关系。
- `activeState`：当前代码中 `1` 表示售罄，`0` 表示恢复，`2` 表示活动删除态。
- `isDelete`：已逻辑删除关系不再参与售罄或恢复。

## 正常处理过程

1. 根据消息中的原品 ID 查询活动关系。
2. 过滤 `activeState == 2` 或 `isDelete == 1` 的记录。
3. 售罄设置 `activeState = 1`，恢复设置 `activeState = 0`。
4. 使用 `ActiveCreateTypeEnum.RECOVER` 进入完整 `handActive` 链。
5. `handActive=true` 且活动品 ID 非空时尝试发送营销结果；原品缺失导致跳过四阶段时也可能发送，见 `MC-ACT-002`。

## 状态变化与下游投影

售罄状态通过正常活动品处理链传播到 DB、缓存和 ES。具体字段由各 Handler 决定。

## 失败表现

- 找不到活动关系时直接返回。
- 删除态记录被舍弃，不允许通过恢复消息重新激活。
- 非事务或 ES 局部失败不会阻止结果消息，需要额外一致性校验。

## 补偿路径

根据缺失维度使用 `fixSyncActiveInfo` 重放；Redis 关系异常使用 `refreshRedisActiveRelation`。

## 关联规则

`MC-SOLD-001`、`MC-SYNC-002`、`MC-CONS-001`

## 代码证据

- `ActivityMQType#SOLD_OUT`
- `ActivityMQType#RECOVER_FROM_SOLD_OUT`
- `ItemStoreSelfCreateApiImpl#handleSoldOutOrRecover`
- `ItemStoreThirdCreateApiImpl#handleSoldOutOrRecover`
