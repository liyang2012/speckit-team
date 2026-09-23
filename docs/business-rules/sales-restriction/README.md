# 限销与销售控制业务规则

本目录是限销与销售控制的业务事实入口，记录当前已核验的规则、生命周期、完成条件、风险和验证口径。

## 能力边界

**包含**

- 店铺品种限销（禁销/专销/白名单）：按客户单位、区域、类型、标签、区域+类型五种维度
- 集团内码专销/禁销：按集团编码和客户内码限制
- 好药师集采品限销：按品牌、备案客户、区域等维度
- 活动品禁销：按客户类型大类/小类限制活动品销售
- 不可售商品管理（ItemStoreForbid）
- 出库限制（ItemOutboundLimit）
- 禁退品种（ItemBackLimit）
- ERP 控销订阅（item_erp_control_sell）
- 限购加购（ItemRestrict，仅相邻能力导航，事实归 purchase-restriction）
- 限销 ES 字段构建和同步链路

**不包含**

- 限购（购买额度、次数、起订量等）属于独立能力，事实入口：`purchase-restriction`
- 上下架状态管理（属于 `shelf-status`），但限销触发的禁止库存共享归入本能力
- 特控药品下架（属于 `shelf-status` 的自动下架触发条件），但特控药品写入限销表归入本能力

## 维护责任

- Owner：待确认
- Reviewer：待确认
- 复核周期：`90` 天
- 升级路径：`出现禁销品外溢销售、跨渠道隔离失效或限销范围错乱时，升级至商品中心技术负责人与运营负责人`


责任核验（2026-09-19）：原登记团队未找到可核实的指派记录，保留在全库治理原始基线与责任核验清单；不将代理源码审校等同于团队责任确认。实际审校者见 review.json。
## 证据规则

证据优先级：1. 当前代码行为 > 2. 业务人员口径 > 3. 需求文档

## 术语与对象

| 术语或对象 | 当前含义 | 适用范围 |
|---|---|---|
| 限销类型（LimitTypeEnum） | 1=禁销、2=专销、3=白名单 | 门店商品 |
| 限销规则类型（LimitRuleTypeEnum） | 1=客户单位、2=客户区域、3=客户类型、4=客户标签、5=客户区域+类型 | 门店商品 |
| 限销来源（source） | 1=手动、2=特控、3=ERP同步、4=质管 | 门店商品 |
| 展示控制（is_show） | 0=不可见不可买、1=可见不可买（显示业务员联系方式） | 门店商品 |
| effectiveStatus | 2=不可见不可买、7=可见不可买 | 运行时判定 |
| 集团内码限销（bloc） | 按集团编码和客户内码的禁销/专销 | 门店商品 |
| 好药师限销（HYS） | 好药师集采品品牌的黑白名单限制 | 门店商品 |

## 生命周期地图

```text
限销配置
  -> 手动/ERP/特控/质管触发
  -> batchSaveItemStoreLimitSale() 写入 item_store_limit_sale
  -> RocketMQ: item-cc_limit_sale_to_es
  -> Consumer: ItemLimitSaleListener
  -> 读取 DB 构建 ES 字段（reject_yjj_to/only_yjj_to/white_yjj_to 等）
  -> Kafka: jzzc-item-limit -> ES 索引更新

运行时限销校验
  -> filterLimit 从 Redis/ES 装配字段，initItemInfo 执行前置门禁
  -> 状态正常才进入 ItemLimitSaleEsHandler.checkLimitSale()
  -> 匹配客户信息（custNm/companyId/custAreaList/custLabelList）
  -> 优先级：白名单 > 禁销 > 专销
  -> 设置 isLimitSale + effectiveStatus(2/7) + effectiveMessage

集团内码限销
  -> item_bloc_limit_sale 表（bloc_id + cust_id + prod_no）
  -> ERP 编码映射：LS002=禁销, LS003=专销
  -> ES 字段：reject_bloc / only_bloc

好药师限销
  -> item_hys_pharmacist_limit_sale 表
  -> 按品牌 + 分支 + 限销维度配置
  -> 定时任务拉取外部数据到 DB，清理 7 天前数据
```

## 系统入口与职责

| 入口类型 | 仓库 | 入口 | 职责 |
|---|---|---|---|
| HTTP | jzt-item-web | `POST /item/limitSale/batchSave` | 批量保存限销规则 |
| HTTP | jzt-item-web | `POST /item/limitSale/batchDel` | 批量删除限销规则 |
| HTTP | jzt-item-web | `POST /item/bloc/insertOrUpdate` | 集团内码限销配置 |
| HTTP | jzt-item-web | `POST /item/hys/syncHysLimitSaleToDB` | 好药师限销同步 |
| HTTP | jzt-item-web | `POST /item/active/limit/addOrUpdate` | 活动品禁销配置 |
| Dubbo | jzt-item-cc | `ItemStoreLimitSaleApi#batchSaveItemStoreLimitSale` | 限销写入核心 |
| Dubbo | jzt-item-cc | `ItemLimitSaleEsHandler#checkLimitSale` | 运行时限销校验 |
| MQ Consumer | jzt-item-consumer | `ItemLimitSaleListener` | 限销 ES 字段构建 |
| Schedule | jzt-item-web | `/job/jzt/item/datax/erpExclusiveOrNoSale` | ERP 控销同步定时任务 |

## 生命周期文档

- [限销规则配置与 ES 同步](lifecycle/limit-sale-config-sync.md)
- [运行时限销校验流程](lifecycle/runtime-limit-check.md)

## 规则索引

| 规则 | 含义 | 状态 |
|---|---|---|
| [SR-LIMIT-001](rules/SR-LIMIT-001.md) | 限销校验优先级：白名单 > 禁销 > 专销 | 有效 |
| [SR-LIMIT-002](rules/SR-LIMIT-002.md) | 限销五种规则维度（客户单位/区域/类型/标签/区域+类型） | 有效 |
| [SR-LIMIT-003](rules/SR-LIMIT-003.md) | 展示控制：不可见不可买 vs 可见不可买 | 有效 |
| [SR-LIMIT-004](rules/SR-LIMIT-004.md) | 集团内码限销 ERP 编码映射 | 有效 |
| [SR-LIMIT-005](rules/SR-LIMIT-005.md) | 限销按渠道独立维护（B2B/智药通） | 有效 |
| [SR-LIMIT-006](rules/SR-LIMIT-006.md) | 活动品禁销按客户类型大类/小类限制 | 有效 |

## 完成条件

- 限销配置写入：`item_store_limit_sale` 记录创建/更新，MQ 发送 ES 同步，Consumer 构建 ES 字段成功
- 运行时校验：`checkLimitSale` 根据分支修改 DTO effectiveStatus（可能为1、2、7或保留前置状态）和原因消息
- 一致性：ES 中 reject/only/white 字段与 DB 记录匹配

## 查询建议

- 业务关键词：`限销、禁销、专销、白名单、集团内码、好药师、活动品禁销`
- 核心符号：`ItemStoreLimitSaleApiImpl、ItemLimitSaleEsHandler、ItemBlocLimitSaleApiImpl、ItemHysLimitSaleApiImpl`
- 精确数据：`item_store_limit_sale、item_bloc_limit_sale、item_hys_pharmacist_limit_sale、item_active_limit`

## 当前证据边界

Wiki 版本和仓库 commit 基线见 [.wiki-state.json](.wiki-state.json)。

核验日期：2026-09-19。本轮逐卡核验普通限销、渠道、DTO状态、集团内码与活动品客户类型限制；运行结果未验证。上述好药师、出库限制、禁退、ERP订阅及HTTP入口为相邻导航，不能据此声称完整规则已覆盖。具体执行及异常边界以本轮生命周期与规则卡为准。

## 持续补充待办

### 开放待办

- [ ] **P1** ItemOutBoundLimitApiImpl.batchSave 手动事务管理（非注解）与 MQ 发送不一致：@Transactional 被注释，手动 commit 后发送 MQ，但一品多码同步在事务外，如果 MQ 成功但多码同步失败会产生不一致。
  - 证据：`ItemOutBoundLimitApiImpl.java` L102-174
  - 下一步：与 batchDel 对比，确认是否需要统一事务边界

- [ ] **P2** ItemRestrictApiImpl.findStepInfoV3 存在两份代码（jzt-item-cc 2100 行 / jzt-item-consumer 480 行），步长逻辑重复且可能有差异。
  - 证据：jzt-item-cc `ItemRestrictApiImpl` L1874 + jzt-item-consumer `ItemRestrictApiImpl` L45
  - 下一步：diff 对比两份代码的步长计算差异

- [ ] **P2** ItemBackLimitApiImpl 仅在 jzt-item-consumer 实现，无 Dubbo 服务注册，仅被内部调用。
  - 证据：`ItemBackLimitApiImpl.java`（无 @DubboService 注解）
  - 下一步：确认禁退品种是否仅消费端使用

### 已处置记录

| 原待办 | 状态 | 处置证据 |
|---|---|---|
| 核验限购加购（ItemRestrictApi）完整规则 | **resolved** | `ItemRestrictApiImpl`（jzt-item-cc）完整核验：限购维度（orderCount/monthCount+Times/weekCount+Times/dayCount+Times）；步长逻辑（大包装 > 中包装 > 默认 1，拆零/小数特殊处理）；客户限购（itemRestrictCust）；区域+类型匹配；审核流程 addExamine；MQ 同步 syncRestrictToEsRocketService + multiPleCodeSyncApi |
| 核验出库限制（ItemOutBoundLimitApi）完整逻辑 | **resolved** | `ItemOutBoundLimitApiImpl`（200 行）完整核验：batchSave（差集插入 + 手动事务 + MQ ES 同步 + 多码同步）；batchDel（物理删除 + MQ + 多码）；getItemOutboundLimitByTtemStoreIds（Map 查询，存在=true）；item-front-server 副本用于前端查询 |
| 核验禁退品种（ItemBackLimit）完整规则 | **resolved** | `ItemBackLimitApiImpl`（70 行）完整核验：batchFindBackLimitByItemStoreIdList（支持活动品原品映射）；表 item_back_limit（backLimitId/storeId/itemStoreId/limitType/itemStoreName）；一品多码同步：ItemStoreInfoActiveMinApiImpl.createDBItemBackLimit/updateDBItemBackLimit |
