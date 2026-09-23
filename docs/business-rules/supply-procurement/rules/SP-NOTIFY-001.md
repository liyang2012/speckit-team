# SP-NOTIFY-001 采购价格/信息事件类型与发送结果边界

## 状态

有效（具名源码范围）。最后核验2026-09-19；运行交付未验证。

## 规则

PriceChangeSendPurchaseEnum定义3药店价、4诊所价、5核算成本价；ItemChangeSendPurchaseEnum定义1品牌、2渠道。事件DTO含branchId/ioId/erpProdId/itemStoreId/type/price，这些类型不能证明所有变更入口均发消息。

CC ItemStorePriceApiImpl.sendMqToCGZC在已取列表逐商品发3再发4；sendMqToCGZCByCostPrice查询核算成本并发5，未取到价格时可用0。CC ItemOperationThirdStoreInfoApiImpl.sendMqToPurchase筛选isDuplicate=0的商品后组装渠道type=2，渠道非空才置相应上架标志。

Consumer ItemBaseInfoSyncEsListener在itemStoreId分支查列表，先尝试基础ES消息/其他平台通知，再局部try品牌通知；品牌方法过滤三方且只对isDuplicate=0查询命中的商品发type=1。itemId分页分支没有同样品牌通知调用，不能说所有基础信息变更必定通知采购。

CC和Consumer的采购事件生产者调用普通MqSendMsgUtil.syncSend，是同步等待发送接口；工具内部catch发送异常/非SEND_OK仅记录，生产者随后仍可return true。构造Message在try之外仍可异常。发送结果不能等同采购消费/持久化完成。

## 适用范围

价格/渠道/品牌具名发送样例与两个仓库普通发送工具；不宣称所有变更触发、全量消费覆盖或采购中心最终落地。

## 必要结果

价格样例同商品先3后4，成本5独立入口；品牌仅itemStoreId分支局部通知，非itemId分页分支；发送等待不证明外围应用顺序。

本地写入、消息发送、任务返回及外围投影分别取证；此卡不以正常返回替代业务完成。

## 代码证据

- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/config/enums/PriceChangeSendPurchaseEnum.java`
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/config/enums/ItemChangeSendPurchaseEnum.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/common/rocketmq/dto/ItemPriceChangeSendPurchaseEvent.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/common/rocketmq/producer/ItemPriceChangeSendPurchaseRocketService.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/common/rocketmq/producer/ItemInfoChangeSendPurchaseRocketService.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/common/rocketmq/MqSendMsgUtil.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemStorePriceApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/third/store/service/ItemOperationThirdStoreInfoApiImpl.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/core/ItemBaseInfoSyncEsListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/producer/ItemInfoChangeSendPurchaseRocketService.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/MqSendMsgUtil.java`

## 验证案例

见[生命周期验证矩阵](../verification/lifecycle-cases.md)。本轮为源码审校，未执行矩阵业务测试。

## 异常与补偿

生产者没有统一事务后回调/Outbox；本卡样例的发送工具不承诺与DB提交原子一致。不同调用入口是否处于事务需按调用方单独判断。

普通syncSend吞发送异常/失败状态，生产者true不能确认broker接受。价格批次、渠道与品牌局部catch可能终止本次剩余通知；本卡未找到统一补偿证明，需按变更入口补交付核验。

## 当前代码风险

普通syncSend吞发送异常/失败状态，生产者true不能确认broker接受。价格批次、渠道与品牌局部catch可能终止本次剩余通知；本卡未找到统一补偿证明，需按变更入口补交付核验。

## 来源与冲突

当前源码优先；旧卡的全局顺序/事务/交付推论已纠正，旧审校历史和原声明证据保留。业务人员口径与运行证据未提供。

## 维护信息

- 最后核验：2026-09-19
- 关联规则：见生命周期页
- 关联需求：无
