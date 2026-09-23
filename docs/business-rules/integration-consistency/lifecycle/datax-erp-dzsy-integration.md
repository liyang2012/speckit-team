# datax-erp-dzsy-integration：已验证阶段与边界

本页是具名入口导航，阶段可能属于独立链路。事实以规则卡及当前源码为准；最后核验2026-09-19，运行交付未验证。

## 入口与处理过程

1. FDG库存的Hermes/JDBC配置回查Oracle，通过Repo条件upsert写item_warehouse_storage；查询时SCN仅保护SQL列出的三个更新字段。
2. 药九九商品级价格是单独Service样例：node导入schema，schema选择Service数据源，HTTP路径指向ScheduleController；不是FDG的下一阶段。
3. 电子首营申请按authType分MQ/同步调用，SalesApplyToSY与证照消费者各有独立入口，不把名称相似或调用成功串成已交付链路。
4. 回传按效期、驳回、注册证、腾讯盖章各入口分流。旧InspectReportHandler未启用，当前core盖章消费者见规则证据。
5. 原AMS/EcERP/其他DataX表范围保留在下面的证据导航，本轮未逐一核实其连接与最终投影，不作为上述阶段的已证明后续。

## 关联规则

- [IC-DATAX-001](../rules/IC-DATAX-001.md)
- [IC-DZSY-001](../rules/IC-DZSY-001.md)
- [IC-RETRY-001](../rules/IC-RETRY-001.md)

## 代码证据


- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/erpcenterwebapi/ErpCenterWebApiImp.java` -- ERP HTTP集成调用
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/config/Topics.java` -- 785行RocketMQ Topic定义
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/mq/config/RabbitmqConfiguration.java` -- 1183行RabbitMQ配置
- `datax-item-erp/product/jzzc-prod-ali/realtime/DataSource-public-product.yml` -- DataX数据源配置
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/common/schedule/controller/ScheduleController.java` -- DataX Service HTTP入口
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/common/schedule/controller/OutApiController.java` -- ERP AMS回调入口
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/salesapply/service/ItemSalesApplyApiImpl.java` -- DZSY申码入口
- `item-front/item-front-web/src/main/java/com/jzt/zhcai/item/front/facade/DzsyFacade.java` -- DZSY Token缓存


## 验证边界

原证据指针保留供继续溯源。跨仓调用必须核对具体提供/消费接口；配置存在、回调注册、消息发送及任务返回都不能替代实际投影核验。

## 必要结果

具名本地入口的分支、调用与返回按关联规则逐项核对；整体交付需对账消息、目标字段和时间。当前仅完成源码审校，未验证线上一致性。

## 异常与补偿

按具体入口区分吞错、重抛、任务失败及空操作；补偿需另证调度启用、参数正确、目标覆盖和恢复结果，不能由任务名称推定。
