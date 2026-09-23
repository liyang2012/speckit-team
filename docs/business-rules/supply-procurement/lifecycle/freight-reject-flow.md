# 运费、拒收与采购通知导航

最后核验2026-09-19。仅具名源码范围；运行交付未验证。

## 入口与处理过程

1. 运费strategyType与shopType是两个维度；CC具名计算先聚合，按区域与金额/数量阈值判包邮，再计算首段+向上取整续段费用。
2. CC多表策略改动后广播storeId，前台handler重新查DB并替换本进程ConcurrentMap；没有把所有实例内存刷新纳入同一DB事务，失败可能仅记录。
3. ERP拒收handler委托Consumer本地服务，CC另有同类API。具体生产来源和外围重投未验证，不按仓库名称硬分流通/电商两条交付关系。
4. 拒收主/明细入库后匹配或补充item_supply_stock_detail，再对入库、订单明细、订单增量累计；需真实唯一键与重投场景确认幂等。
5. 采购价格、渠道、品牌通知分别由具名入口发出，普通syncSend吞发送失败，品牌只在已读itemStoreId分支尝试；发送true不是采购中心已处理。
6. 运费、拒收和采购通知是独立链路。本页并列展示，不声称它们构成同一条先后旅程。

## 关联规则

- [SP-FREIGHT-001](../rules/SP-FREIGHT-001.md)
- [SP-REJECT-001](../rules/SP-REJECT-001.md)
- [SP-NOTIFY-001](../rules/SP-NOTIFY-001.md)

## 代码证据

以关联规则已声明证据为当前事实入口。以下保留旧证据导航，不自动提升为已证明连接。


- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/freight/service/ItemStoreFreightStrategyApiImpl.java`：运费核心实现
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/config/enums/FreightPayWayEnum.java`：收费方式枚举
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/supplyplanmanage/service/SupplyRejectApiImpl.java`：拒收处理


## 完成条件与失败边界

按对应规则分别核对本地写入、事务异常、消息确认、消费者状态及外围投影。仅任务正常返回或API返回成功不足以证明业务完成。
