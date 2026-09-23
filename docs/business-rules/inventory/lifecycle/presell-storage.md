# 预售库存变更

## 入口与处理过程

2026-09-19 审校 `presellStorageIncrement`、`presellStorageDecrement`、`appendPresell`。2026-09-20 仅核对追加入口命名：`appendStorage` 是 `appendPresell` 内的局部数量变量，不是方法名。增库存使用固定 PRESELL_INC_STORAGE 锁，扣库存使用固定 PRESELL_DEC_STORAGE 锁，均等待 30 秒、租约 5 秒；两种操作不共用锁。逐商品判断预售与可用状态，扣减额超过当前库存拒绝；增加还校验未终止和发货时间未到。

逐条变更调用 `ItemPresellService.updateStorageAndAddLog`，该方法事务内更新库存和写操作日志；外层批量无整体事务保证。追加库存独立检查最大值、终止等条件，写追加日志。`realStorageSync` 当前直接返回 null，并未实现实物库存同步。

## 完成条件

逐商品响应及库存/操作日志必须相符；批量可能部分成功。增减并发、锁租约、异常响应和追加路径的写入一致性需运行验证，本轮未执行。

## 失败与补偿

增减锁失败或 catch 后可返回 null，不能视为成功或已补偿。不同锁下增减交错及追加记录两步写入保留为风险；没有据此宣称实现保证永不负数。

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/presell/service/ItemPreSellApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/presell/service/ItemPresellService.java`

## 关联规则

- [INV-STOCK-006](../rules/INV-STOCK-006.md)
