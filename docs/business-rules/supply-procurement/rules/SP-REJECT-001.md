# SP-REJECT-001 拒收入库数据与增量级联更新

## 状态

有效（具名源码范围）。最后核验2026-09-19；运行交付未验证。

## 规则

CC SupplyRejectApiImpl和Consumer本地同名实现均有putSupplyRejectInfoFromEcErp：写拒收主记录，非空明细批量写入，再关联/补充入库明细，最后增量累计入库明细、供应订单明细及供应订单拒收量。实际表为item_supply_stock_detail，不是item_supply_put_storage_detail；不能依据所在服务就把CC分支命名为流通ERP。

按订单号、商品、批次查最早入库明细；未找到时将批次置noBatchNo再查，仍缺失构造stockNo=noStockNo、erpSource=2的补充记录。先累加已存在记录再保存补充记录。服务按plan/order/item归组，但已读订单明细更新SQL按orderNo+itemId，订单更新按orderNo，不可把分组维度当SQL幂等键。

Consumer SupplyRejectFromEcErpHandler解析载荷、转换并调用本地服务，data=true返回ACCEPT，false/null或异常返回RETRY。此处未证明具体重试次数、最终交付、唯一约束及重复回调幂等。

## 适用范围

上述两个本地DB实现及Consumer Rabbit处理器；生产者来源、真实表约束和ERP重投策略未验证。

## 必要结果

拒收主/明细→匹配已有入库或构造补充→累计已有入库拒收量并插补充→订单明细→订单汇总；handler根据方法结果决定ACCEPT/RETRY。

本地写入、消息发送、任务返回及外围投影分别取证；此卡不以正常返回替代业务完成。

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/supplyplanmanage/service/SupplyRejectApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/supplyplanmanage/vo/PurchaseRkRejectBillMessage.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/supplyplanmanage/service/SupplyRejectApiImpl.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/mq/handler/SupplyRejectFromEcErpHandler.java`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/supplyplanmanage/SupplyStockDetailMapper.xml`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/supplyplanmanage/SupplyOrderMapper.xml`

## 验证案例

见[生命周期验证矩阵](../verification/lifecycle-cases.md)。本轮为源码审校，未执行矩阵业务测试。

## 异常与补偿

两个实现声明@Transactional；异常传播可触发本地事务回滚，但多个mapper更新返回值未全部检验，返回false与“抛异常失败”不同。MQ确认和ERP重投不在DB事务里。

增量SQL为ifnull(reject_quantity,0)+本次量，方法未先做业务事件去重；若数据库允许重复写入，重投可能重复累计。需真实唯一键及重复消息测试后判断，不宣称必然重试安全。多明细关联最早一条批次记录的适用性需业务确认。

## 当前代码风险

增量SQL为ifnull(reject_quantity,0)+本次量，方法未先做业务事件去重；若数据库允许重复写入，重投可能重复累计。需真实唯一键及重复消息测试后判断，不宣称必然重试安全。多明细关联最早一条批次记录的适用性需业务确认。

## 来源与冲突

当前源码优先；旧卡的全局顺序/事务/交付推论已纠正，旧审校历史和原声明证据保留。业务人员口径与运行证据未提供。

## 维护信息

- 最后核验：2026-09-19
- 关联规则：见生命周期页
- 关联需求：无
