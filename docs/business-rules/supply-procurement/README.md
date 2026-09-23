# 供应、采购与履约（supply-procurement）

## 能力边界

当前六张规则维护具名源码范围：审核人匹配与供货计划拆分、仓库准入校验、退库审核与部分数量算法、运费计算及前台内存刷新、拒收数量更新、采购事件发送。最后源码核验2026-09-19；没有连接中间件或执行业务用例。

供应购物车→计划审核→供货订单→ERP→入库，以及退库计划→退库单→出库→签收仍是继续调查的阶段导航。各连接必须另有调用/消息与运行证据；本轮不把这些导航当完整链路已审校。虚拟供货、预售到货、批量智能采购等候选保留待扩展。

- 限购见purchase-restriction；库存见inventory。
- 状态枚举只提供可能值，不据此画出每单必经顺序；退库1/2是待审角色类别。
- 本能力Owner与Reviewer尚待实际指派，源码审校不替代业务验收。

## 维护责任


- Owner：待确认
- Reviewer：待确认
- 复核周期：`90` 天
- 升级路径：`出现供应商黑名单失效、退库流程中断或运费计算重大偏差时，升级至商品中心技术负责人与供应链运营负责人`


责任核验（2026-09-19）：原登记团队未找到可核实的指派记录，保留在全库治理原始基线与责任核验清单；不将代理源码审校等同于团队责任确认。实际审校者见 review.json。
## 系统入口（扩展导航）

下面保留历史入口清单供定位；当前已核验的方法与边界以六张规则的声明证据为准，未逐一证明清单全部实现。


| 类型 | 入口 | 位置 |
|---|---|---|
| Dubbo API | `SupplyOrderGenerateApi` | jzt-item-cc server |
| Dubbo API | `SupplyAuditorApi` | jzt-item-cc server |
| Dubbo API | `SupplyWarehouseApi` | jzt-item-cc server |
| Dubbo API | `SupplyRejectApi` | jzt-item-cc server |
| Dubbo API | `ItemStoreFreightStrategyApi` | jzt-item-cc server |
| Dubbo API | `ItemReturnPlanApi` | jzt-item-cc server |
| Dubbo API | `ItemReturnDetailApi` | jzt-item-cc server |
| HTTP Controller | `SupplyOrderController` / `SupplyCartController` | jzt-item-web |
| HTTP Controller | `SupplyWarehouseController` | jzt-item-web |
| HTTP Controller | `ItemStoreFreightStrategyController` | jzt-item-web |
| HTTP Controller | `ItemReturnPlanController` / `ItemReturnOrderController` | jzt-item-web |
| MQ Consumer | `SupplyOrderToErpListener` | jzt-item-consumer |
| MQ Consumer | `SupplyOrderCancelListener` | jzt-item-consumer |
| MQ Consumer | `PurchaseReturnPreemptListener` | jzt-item-consumer |
| MQ Consumer | `SupplyRejectFromEcErpHandler` | jzt-item-consumer |
| MQ Consumer | `SupplyOrderBackFromEcErpHandler` | jzt-item-consumer |

## 已读核心数据边界

拒收更新的入库明细表为`item_supply_stock_detail`。供应审单、退库、运费等表名来自已读实体/SQL，不代表真实数据库DDL、唯一键或运行状态已查验。运费fanout当前消费者刷新前台进程内存，不是Redis缓存。

## 规则索引

| 规则 | 当前范围 |
|---|---|
| [SP-SUPPLY-001](rules/SP-SUPPLY-001.md) | 审核人匹配与供货计划拆分 |
| [SP-SUPPLY-002](rules/SP-SUPPLY-002.md) | 仓库开关、供应商与标品黑名单的独立校验 |
| [SP-RETURN-001](rules/SP-RETURN-001.md) | 退库审核角色、超时筛选与可退数量边界 |
| [SP-FREIGHT-001](rules/SP-FREIGHT-001.md) | 运费维度、阶梯计算与前台内存刷新 |
| [SP-REJECT-001](rules/SP-REJECT-001.md) | 拒收入库数据与增量级联更新 |
| [SP-NOTIFY-001](rules/SP-NOTIFY-001.md) | 采购价格/信息事件类型与发送结果边界 |

## 生命周期

- [供应与退库阶段导航](lifecycle/supply-return-flow.md)
- [运费、拒收与采购通知导航](lifecycle/freight-reject-flow.md)
- [验证矩阵](verification/lifecycle-cases.md)：仅列待执行业务用例，不代表已有测试覆盖。

## 已知验证边界

当前代码存在吞掉失败响应/发送异常、分组共享对象、筛选到执行竞态、增量拒收重复计数等需专项验证的路径，详见各规则及风险清单。没有以注解、MQ发送或任务返回证明DB/ERP/内存等所有投影最终一致。
