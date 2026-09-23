# SP-RETURN-001 退库审核角色、超时筛选与可退数量边界

## 状态

有效（具名源码范围）。最后核验2026-09-19；运行交付未验证。

## 规则

ItemReturnPlanAuditEnum的1=待商户审核、2=待运营审核是待审类别，不能推导每单必经1→2。addItemReturnPlan按auditorType=2拆审核人组，配置审核人组设置checkUserId和status=2；未配置组沿用入参状态。checkItemReturnPlan允许当前1或2进入处理，按dto状态更新；dto=3时尝试生成退库单，源码没有强制先后两级。

systemCheckList筛选未删除、status=1、check_user_id IS NULL、create_time早于当前时间减一天的计划。XXL systemBatchCheckJobHandler经Web服务取得列表、补合作方信息后调用CC systemBatchCheck；该批方法按传入ID更新status=3并尝试建退库单，没有再次核对时间、原状态和审核人条件。不能把接口注释的“24小时”当所有计划的时限承诺。

可退量按具名查询入口/ERP来源分支：ItemReturnDetailApiImpl部分流通ERP路径先actualQuantity-returnQuantity，再与可得批次库存取较小值；电商路径和SupplyOrderMapper.getReturnPlanDetailForErpList可使用item_jzzcerp_batch_storage.available_quantity或明细max_return_num。缺远端映射时部分路径保留原值。共享批次多明细会按已申请量扣减；不存在本卡已证的全局单一“入库-已退”公式。

ReturnTypeEnum的1正常/2虚拟/3调账/4不入仓仅为类型定义，不证明四类使用相同库存与外围流程。

## 适用范围

CC计划创建/人工审核/超时批审、两个明细数量样例、Web任务适配；出库、签收及所有ERP投影仍需独立核验。

## 必要结果

先筛选符合超时条件的候选，再Web补信息，再CC批更新并逐计划建单；筛选到执行之间条件可变化。人工1/2均可直接处理成3。

本地写入、消息发送、任务返回及外围投影分别取证；此卡不以正常返回替代业务完成。

## 代码证据

- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/config/enums/ItemReturnPlanAuditEnum.java`
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/config/enums/ReturnTypeEnum.java`
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/returnOrder/api/ItemReturnPlanApi.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/returnOrder/service/ItemReturnPlanApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/returnOrder/service/ItemReturnDetailApiImpl.java`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/supplyplanmanage/SupplyOrderMapper.xml`
- `item2/jzt-item-web/jzt-item-app/src/main/java/com/jzt/zhcai/item/returnOrder/service/ItemReturnPlanService.java`
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/common/xxljob/handler/XxlJobHandler.java`

## 验证案例

见[生命周期验证矩阵](../verification/lifecycle-cases.md)。本轮为源码审校，未执行矩阵业务测试。

## 异常与补偿

add/check/systemBatchCheck声明本地事务，但生成退库单的失败响应未统一转异常；状态更新和“返回失败”不天然整体回滚。远端库存快照不与本地计划锁定为一笔事务。

批审不再校验候选条件，存在筛选后状态变化风险。建单返回失败可被忽略，Web也不检查批审返回值；任务正常返回不能证明全部退库单生成。远端库存、框架调度和退库后续交付未验证。

## 当前代码风险

批审不再校验候选条件，存在筛选后状态变化风险。建单返回失败可被忽略，Web也不检查批审返回值；任务正常返回不能证明全部退库单生成。远端库存、框架调度和退库后续交付未验证。

## 来源与冲突

当前源码优先；旧卡的全局顺序/事务/交付推论已纠正，旧审校历史和原声明证据保留。业务人员口径与运行证据未提供。

## 维护信息

- 最后核验：2026-09-19
- 关联规则：见生命周期页
- 关联需求：无
