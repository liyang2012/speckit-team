# SP-SUPPLY-001 审核人匹配与供货计划拆分

## 状态

有效（具名源码范围）。最后核验2026-09-19；运行交付未验证。

## 规则

splitCheckUser按auditorType=1查询未删除配置，商品itemStoreId精确匹配优先，再按经营简码10/8/6/4/2位逐级匹配。10位仅在原码长度等于10时参与，其余层级要求长度足够；不是分类、供应商等另外五类维度。查询包含storeId，Java匹配仅比较configType/configCode，跨店混合输入的隔离不能仅靠后续匹配推断。未匹配放入key=1L的“未配置审核人”组，它不是已确认的员工ID。

saveSupplyPlan使用匹配结果分组生成供货计划审核主明细，再删除购物车；不是此处直接生成最终供货订单。配置组写checkUserId；未配置组仅在addSource=2或店铺自动审核条件下进入noCheckList，否则进checkList并发送通知。返回checkPlanNoListStr/noCheckPlanNoListStr。后续saveSupplyOrder是独立阶段。

### 门禁决策表

| 优先级/条件 | 源码动作 | 边界 |
|---|---|---|
| 商品级配置匹配 | 归对应审核人 | SQL按店铺查询，Java匹配未再次比较storeId |
| 商品级未匹配，简码符合长度 | 依次尝试10/8/6/4/2 | 命中即停止该商品后续匹配 |
| 所有配置未匹配 | 归key=1L组 | 表示无配置，不宣称员工1 |
| key=1且addSource=2或storeAutoAudit | 加入noCheckList | 是计划审单分类，不证明后续ERP交付 |
| 其他组 | 加入checkList并尝试通知 | 通知及跨系统结果另验 |

## 适用范围

仅供货审核配置与saveSupplyPlan；采退使用auditorType=2另见SP-RETURN-001，ERP订单交付不在本卡已证范围。

## 必要结果

先读取购物车/商品并校验，匹配分组后逐组写计划及明细、删除购物车、区分checkList/noCheckList；最终供货订单另建。

本地写入、消息发送、任务返回及外围投影分别取证；此卡不以正常返回替代业务完成。

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/supplyplanmanage/service/SupplyAuditorApiImpl.java`
- `item2/jzt-item-cc/jzt-item-infra/src/main/java/com/jzt/zhcai/item/supplyplanmanage/entity/SupplyAuditorDO.java`
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/supplyplanmanage/api/SupplyOrderGenerateApi.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/supplyplanmanage/service/SupplyOrderGenerateApiImpl.java`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/supplyplanmanage/SupplyAuditorMapper.xml`

## 验证案例

见[生命周期验证矩阵](../verification/lifecycle-cases.md)。本轮为源码审校，未执行矩阵业务测试。

## 异常与补偿

saveSupplyPlan声明@Transactional(rollbackFor=Exception.class)，但主体catch后返回失败，未重新抛出或显式setRollbackOnly；不能从注解推断每次失败均整体回滚。splitCheckUser自身无事务。

主体吞掉Exception并返回失败，先前写入是否回滚取决于实际事务/下层异常标记；方法前段try外异常另行传播。qry跨组复用，仅配置组setCheckUserId，未配置组没有清空该值，存在继承上组审核人风险；需混合分组测试，运行结果未验证。

## 当前代码风险

主体吞掉Exception并返回失败，先前写入是否回滚取决于实际事务/下层异常标记；方法前段try外异常另行传播。qry跨组复用，仅配置组setCheckUserId，未配置组没有清空该值，存在继承上组审核人风险；需混合分组测试，运行结果未验证。

## 来源与冲突

当前源码优先；旧卡的全局顺序/事务/交付推论已纠正，旧审校历史和原声明证据保留。业务人员口径与运行证据未提供。

## 维护信息

- 最后核验：2026-09-19
- 关联规则：见生命周期页
- 关联需求：无
