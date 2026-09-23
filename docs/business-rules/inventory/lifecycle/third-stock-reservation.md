# 三方预占清零与 Redis 初始化

## 入口与处理过程

2026-09-19 当前源码只支持下列可核实入口，历史“月度删除一月前预占”描述已纠正。

`resetReservationStorageById(ids, itemStoreIds)` 在事务内按显式记录 IDs 把 reservation_storage 置 0，再按调用方商品 IDs 汇总 is_delete=0 的预占，更新已有库存行的 sold_storage。没有汇总结果的商品被跳过，没有无条件归零。每个更新注册 afterCommit 发送三方库存通知。

XXL `initItemThirdStorageReservationHandler` 调用同名 API，以固定 500 条分页读取记录，把商品和订单对应预占量回填 Redis。它不是按月份筛选或删除的任务；count 使用正预占过滤而分页 SQL 未使用同一过滤，完整性需进一步验证。

## 完成条件

清零入口需核对实际入参 IDs、更新后的 reservation 与 sold_storage；Redis 初始化需核对全量目标键。提交后通知不等于 MQ 已消费或下游已一致。订单创建、取消、手工录入及合营预占是其他入口，本轮没有由此推断其完整运行效果。

## 失败与补偿

reset 捕获异常后抛 ItemException；事务内写入和 afterCommit 通知有顺序约束。初始化失败返回调度失败，但未从源码证明“下次必自动重试”或月度调度。责任人待指定，运行验收待专项执行。

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/thirdstorage/service/ItemThirdStorageInfoApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/common/xxljob/handler/XxlJobHandler.java#initItemThirdStorageReservationHandler`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/thirdstorage/ItemThirdStorageReservationMapper.xml`

## 关联规则

- [INV-STOCK-004](../rules/INV-STOCK-004.md)：显式 IDs 清零与重算。
