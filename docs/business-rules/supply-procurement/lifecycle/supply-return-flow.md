# 供应与退库阶段导航

最后核验2026-09-19。仅具名源码范围；运行交付未验证。

## 入口与处理过程

1. 供应Web调用具体校验组合：仓库开关/供应商与标品黑名单属于两个校验器，HashSet没有固定相对顺序，缺参数可能跳过。
2. 提交计划时，CC按商品级及简码层级找审核人，再分组写计划审核主明细与删购物车；未配置审核人分组不是员工1，也不是在此已生成ERP订单。
3. 后续供货订单、ERP、入库与虚拟供货为导航边界，不能从计划提交成功直接推断完成。
4. 退库按单独auditorType=2分组；待商户1与待运营2不是固定先后两级，具名人工入口允许当前1/2处理成3。
5. 超时任务先筛status1、无指定审核人、未删、早于一天的计划，Web补资料后交CC批审；批审不重查原条件，正常返回不证明所有退库单建成。
6. 可退量依入口和ERP来源组合明细值、已退量与批次可用库存；出库/签收/外围补偿需另行核验。

## 关联规则

- [SP-SUPPLY-001](../rules/SP-SUPPLY-001.md)
- [SP-SUPPLY-002](../rules/SP-SUPPLY-002.md)
- [SP-RETURN-001](../rules/SP-RETURN-001.md)

## 代码证据

以关联规则已声明证据为当前事实入口。以下保留旧证据导航，不自动提升为已证明连接。


- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/supplyplanmanage/service/SupplyAuditorApiImpl.java`：审核人拆单
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/supplyplanmanage/enums/SupplyOrderStatusEnum.java`：订单状态
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/config/enums/ItemReturnPlanAuditEnum.java`：退库审核状态


## 完成条件与失败边界

按对应规则分别核对本地写入、事务异常、消息确认、消费者状态及外围投影。仅任务正常返回或API返回成功不足以证明业务完成。
