# INV-STOCK-004 三方预占库存清零与已售重算

## 状态

有效；2026-09-19 完成当前源码审校，运行效果未验证。

## 规则

`resetReservationStorageById(ids, itemStoreIds)` 按调用者提供的预占记录 ID 把 `reservation_storage` 更新为 0，**不物理删除记录，也不在本方法按一个月筛选**。随后按商品 ID 汇总 `is_delete=0` 的预占数量并写回 `item_third_storage_info.sold_storage`；汇总结果没有该商品时当前代码直接跳过，不主动写零。成功更新的商品在事务提交后发送库存变更通知。

`XxlJobHandler.initItemThirdStorageReservationHandler` 调用的是同名 Redis 初始化方法：按有预占的记录计数确定最大页数，再分页写 Redis 订单维度预占值。它不是月度清理入口。历史“月度清理”的调度频率、过期筛选调用方和部署配置没有在本轮证据内确认。

## 适用范围

- 包含：显式 ID 的预占清零、已售重算及 afterCommit 通知；Redis 初始化入口的区别。
- 排除：未经核验的月度调度承诺、物理删除记录和订单业务自动到期策略。

## 必要结果

| 表面 | 源码约定与边界 |
|---|---|
| 预占表 | 指定 ID 的 reservation_storage 置零 |
| 库存表 | 有汇总结果的商品更新 sold_storage |
| MQ | 提交后尝试发送库存变更；消费结果未验证 |

## 代码证据

- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/thirdstorage/api/ItemThirdStorageInfoApi.java`：显式 ids/itemStoreIds 接口。
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/thirdstorage/service/ItemThirdStorageInfoApiImpl.java`：`resetReservationStorageById`、`initItemThirdStorageReservationHandler`。
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/common/xxljob/handler/XxlJobHandler.java#initItemThirdStorageReservationHandler`：初始化任务。
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/thirdstorage/ItemThirdStorageReservationMapper.xml`：清零 UPDATE、SUM 和分页条件。

## 验证案例

1. 指定 ids 调用后，记录仍存在但 reservation_storage 为零；汇总更新有数据商品。
2. 商品无有效预占汇总行时核对 sold_storage 未被本方法主动改零。
3. Redis 初始化任务与清零接口分别核验，不能混作月度清理。
4. 调度频率和消息消费结果未运行验证。

## 异常与补偿

清零方法标有 @Transactional，捕获异常后重新抛出 ItemException；正常路径提交后发送 MQ。Redis 初始化任务发生异常由 XXL-Job 标记失败，是否重新调度取决于外部配置，未验证。

## 当前代码风险

清零接口信任调用方提供的 ID 范围；无汇总行时跳过库存更新。Redis 初始化的计数条件包含 reservation_storage>0，而分页 SQL 未含该条件，扫描覆盖效果需专项验证。

## 来源与冲突

- 代码行为：清理逻辑在 `XxlJobHandler.initItemThirdStorageReservationHandler` 中核验。
- 业务人员口径：未提供额外口径。
- 需求或设计文档：未找到独立需求文档。
- 冲突：无。

## 维护信息

- 最后核验：2026-09-19（当前源码与文档治理；未执行中间件或业务运行验证）
- 关联规则：无
- 关联需求：无
