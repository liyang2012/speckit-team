# QC-VALID-001 效期ERP同步与多仓管理

## 规则

`updateItemValidityInfo` 查询 ERP 效期，默认仓与非默认仓都写 item_warehouse_storage；默认仓另写 item_store_info_ext。无默认/指定仓或 ERP 地址时直接返回。空响应和解析后的空列表分别处理：首次 retryCount=0 发送一次 RabbitMQ 重试；重试后仍为空字符串不写，空列表则清空对应效期字段。

`syncJzzcerpValidity` 是另一条批量入口，按每批 100 条更新 JZZC 效期字段后逐商品发起活动品同步。这里没有 90/180 天锁库、过期自动下架或三次 RocketMQ 重试门禁。

## 状态

已验证。基于 `ItemValidityApiImpl` 代码确认。

## 适用范围

商品效期数据从 ERP 系统获取，支持多仓库维度存储。默认仓库的效期同步到 `item_store_info_ext` 表，非默认仓库存入 `item_warehouse_storage` 表。

## 必要结果

| 条件 | 源码动作 |
|---|---|
| 有有效 ERP 结果 | 写仓库效期；默认仓另写 ext |
| 空字符串首次/重试后 | 首次发 RabbitMQ；重试后不写 |
| 空列表首次/重试后 | 首次发 RabbitMQ；重试后对应效期字段写 null |
| JZZC 批量入口 | 分批更新 ext，再调用活动品同步 |
| ES | 源码注释描述 DataX 后续路径；本卡不证明运行投影完成 |

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemValidityApiImpl.java#updateItemValidityInfo`：ERP 与重试分支
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemValidityApiImpl.java#saveWarehouseStorageInfo`：仓库记录
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemValidityApiImpl.java#syncItemStorageValidity`：补全入口
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemValidityApiImpl.java#syncJzzcerpValidity`：批量更新及多码通知
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/common/mq/service/ItemValidityIncrementRetryService.java#send`：RabbitMQ 发送

### 门禁决策表

| 场景 | 动作 |
|---|---|
| 默认仓有效返回 | 写仓库和 ext |
| 非默认仓有效返回 | 写仓库，跳过默认 ext |
| 首次无响应或空列表 | retryCount 加 1，发送 RabbitMQ |
| 重试后空响应 | 返回，不写 |
| 重试后空列表 | 清空效期/生产日期 |
| 日期临期或已过期 | 此方法无库存锁定/自动下架分支 |

## 验证案例

| 场景 | 当前源码预期 |
|---|---|
| 默认仓/非默认仓 | 验证分别落入上述表面 |
| 无 ERP 地址 | 直接返回，未主动发重试 |
| retryCount=0 且响应为空 | 发送一次 RabbitMQ |
| retryCount=1 且响应为 [] | 写入空效期字段 |
| ERP 请求抛异常 | 本方法向上传播，不能归为普通空响应重试 |
| JZZC 批量同步 | DB 分批写后通知活动品；单独验收 DataX/ES |

## 异常与补偿

本方法没有整体事务注解；先仓库后 ext、先批量 DB 后活动品通知均存在部分完成边界。补全任务扫描有库存无效期记录重新发送获取消息，但运行执行和 ES/DataX 恢复结果未验证。重试通道在当前发送器确认为 RabbitMQ，不将注释中的历史延迟实现视为现行保证。

## 来源与冲突

来源为 `ItemValidityApiImpl` 代码行为。默认仓库与非默认仓库分表存储是设计意图，与代码一致。

## 维护信息

- 创建时间：2026-06
- 最后验证：2026-09-19
- 验证方式：代码审查
