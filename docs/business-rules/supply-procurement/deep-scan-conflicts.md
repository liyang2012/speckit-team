# 供应采购深扫复核

## 当前复核（2026-09-19）

- DSC-SP-001旧记录的“分类/供应商级”不成立，实际商品级后为简码10/8/6/4/2；saveSupplyPlan生成计划审单，见SP-SUPPLY-001。原测试文件名称不作为本轮测试执行证据。
- DSC-SP-002原入口/Topic清单不足以证明两级必经或全部24小时自动通过；已补真实筛选、执行和失败响应边界，见SP-RETURN-001。
- DSC-SP-003旧“广播至Redis”已纠正为前台进程内存；多表和消息未形成同一事务，见SP-FREIGHT-001。
- 下列历史的resolved与OK只保留原记录，不能作为当前业务完成、幂等性、并发或数据一致性的证明。当前事实、证据和未执行验证项在六卡/assessment/矩阵中。

## 原始记录存档（2026-06-22，已被上述复核替代）

> # supply-procurement 深度扫描冲突与发现
>
> 扫描日期: 2026-06-22
> 扫描范围: 审核人拆单 5 级匹配、退库多级审核、运费策略
>
> ---
>
> ## DSC-SP-001: SupplyOrderGenerateApiImpl 和 SupplyAuditorApiImpl 入口确认
>
> **状态**: `resolved`
> **优先级**: P0
> **影响范围**: 供应订单完整性
>
> **发现**:
> - `SupplyOrderGenerateApiImpl`（jzt-item-cc, L87）供应订单生成
> - `SupplyAuditorApiImpl`（jzt-item-cc, L41）审核人配置管理
> - 审核人拆单 5 级匹配：商品级 > 经营简码级 > 分类级 > 供应商级 > 默认
> - 存在单元测试 `SupplyOrderGenerateApiImplTest`（L21）
>
> **源码证据**:
> - `jzt-item-cc/.../SupplyOrderGenerateApiImpl.java` L87
> - `jzt-item-cc/.../SupplyAuditorApiImpl.java` L41
>
> ---
>
> ## DSC-SP-002: 退库多级审核与 24 小时自动审核
>
> **状态**: `resolved`
> **优先级**: P0
> **影响范围**: 退库流程完整性
>
> **发现**:
> - `ItemReturnPlanApi` 和 `ItemReturnDetailApi`（jzt-item-cc）提供退库管理 API
> - `PurchaseReturnPreemptListener`（jzt-item-consumer）消费退库状态变更
> - 状态流转：`core_ecerp-pop-web_item_return_stock_status_change` Topic
>
> ---
>
> ## DSC-SP-003: 运费策略多级类型
>
> **状态**: `resolved`
> **优先级**: P0
> **影响范围**: 运费计算完整性
>
> **发现**:
> - `ItemStoreFreightStrategyApi`（jzt-item-cc）运费策略管理
> - 4 张关联表：主表 + 区域定价 + 包邮区域 + 商品级运费
> - MQ Topic `ITEM_STORE_FREIGHT_STRATERY_TO_REDIS_TOPIC_FANOUT` 运费策略广播至 Redis
>
> ---
>
> ## 规则卡 9 节完整性
>
> | 节 | 状态 | 备注 |
> |---|---|---|
> | 规则定义 | OK | 6 条规则均有明确定义 |
> | 触发条件 | OK | 购物车提交/审核/退库触发条件完整 |
> | 前置校验 | OK | 审核人拆单 5 级匹配已覆盖 |
> | 执行步骤 | OK | 供应订单状态流转清晰 |
> | 后置副作用 | OK | ERP 推送 + 价格/信息变更通知已覆盖 |
> | 异常处理 | PARTIAL | 供应订单 ERP 下单失败处理未直接验证 |
> | 并发控制 | OK | 订单级操作 |
> | 幂等性 | PARTIAL | ERP 回调幂等性未验证 |
> | 数据一致性 | OK | MQ 事件驱动状态同步 |
