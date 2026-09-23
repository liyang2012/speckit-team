# 风控与特殊商品（risk-control）

## 能力边界

本能力覆盖已维护的商品风险管控、特殊药品控制、黑名单和出库限制的业务规则。包括：

- **风险品策略**：质量投诉/不良反应/公告类风险商品的创建、通知、下架和解除上架限制（不自动上架）
- **特管药品策略**：三源匹配（ERP/平台/质管）的特管药品识别，不可见不可买/可见不可买两种控制模式
- **不可售管理**：平台级和注册证级商品禁售，含Redis初始化、DataX同步、智药通控销，以及全部标品选择 ES V2 只读列表
- **ERP销售黑名单**：按客户维度的商品销售限制，支持按上级/上上级黑名单重算当前商品共享标记
- **出库限制**：门店不直接出库商品管理
- **合营加价黑名单**：合营门槛加价策略中的商品/供应商排除
- **医保店铺黑名单**：医保功能排除的门店管理

### 排除边界

- 限销规则（禁销/专销/白名单）属于 `sales-restriction` 能力
- 注册证不合规检测的触发逻辑属于 `qualification-compliance` 能力（本能力仅涉及检测结果的不可售执行）
- 上下架操作属于 `shelf-status` 能力（本能力涉及风控触发的下架原因和不可上架标记）
- 限购规则属于 `purchase-restriction` 能力

## 维护责任

- Owner：待确认
- Reviewer：待确认
- 复核周期：`90` 天
- 升级路径：`出现特药违规销售、ERP 黑名单拦截失效或风控策略误杀时，升级至商品中心技术负责人与安全风控委员会`


责任核验（2026-09-19）：原登记团队未找到可核实的指派记录，保留在全库治理原始基线与责任核验清单；不将代理源码审校等同于团队责任确认。实际审校者见 review.json。
## 系统入口

| 类型 | 入口 | 位置 |
|---|---|---|
| Dubbo API | `ItemRiskStrategyApi` | jzt-item-cc server |
| Dubbo API | `ItemRiskStrategyBaseGoodsApi` | jzt-item-cc server |
| Dubbo API | `SpecialControlledDrugStrategyApi` | jzt-item-cc server |
| Dubbo API | `ItemStoreForbidApi` | jzt-item-cc server |
| Dubbo API | `ItemGosSaleRestblacklistApi` | jzt-item-cc server |
| HTTP Controller | `ItemRiskStrategyController` | jzt-item-web |
| HTTP Controller | `SpecialControlledDrugStrategyController` | jzt-item-web |
| HTTP Controller | `ItemStoreForbidController` | jzt-item-web |
| MQ Consumer | `ItemRiskStrategyListener` | jzt-item-consumer |
| MQ Consumer | `ItemRiskStrategyGoodsListener` | jzt-item-consumer |
| MQ Consumer | `SpecialControlProcessListener` | jzt-item-consumer |
| MQ Consumer | `SpecialControlStrategyDetailListener` | jzt-item-consumer |
| MQ Consumer | `ItemBlackToNoShareStockListener` | jzt-item-consumer |
| MQ Consumer | `ItemLikeSpecialListener` | jzt-item-consumer |
| Front Service | `ItemStoreInfoServiceImpl.initSpecialControlDrug()` | item-front-server |

`POST /item/storeForbid/listAllV2` 的全部标品选择通过 `ItemStoreForbidApi#getItemStoreForbidListAllV2` 读取 `item-base-info` ES8 索引；该只读查询不参与不可售记录、Redis、前台 ES 或 DataX 的写入完成条件。

## 核心数据表

| 表名 | 用途 |
|---|---|
| `item_risk_strategy` | 风险品策略主表 |
| `item_risk_strategy_base` | 策略-标品绑定 |
| `item_risk_strategy_base_lotno` | 风险批号 |
| `item_risk_strategy_base_goods` | 门店风险商品处理记录 |
| `item_risk_strategy_store_record` | 门店级下架记录 |
| `item_risk_strategy_log` | 策略操作日志 |
| `item_special_controlled_drug_strategy` | 特管药品策略 |
| `item_special_controlled_drug_strategy_detail` | 特管药品策略明细 |
| `item_special_controlled_drug_strategy_log` | 特管药品操作日志 |
| `item_quality_special_goods` | 质管特管商品 |
| `item_like_special_ace_goods` | 疑似特管药品监控列表 |
| `item_store_forbid_record` | 不可售记录 |
| `item_gos_sale_restblacklist` | ERP销售限制黑名单 |
| `item_outbound_limit` | 出库限制 |
| `item_hy_cust_price_strategy_item_blacklist` | 合营加价商品黑名单 |
| `item_hy_cust_price_strategy_supplier_blacklist` | 合营加价供应商黑名单 |
| `item_medical_store_black_setting` | 医保店铺黑名单 |

## 规则索引

| 规则编号 | 标题 | 文件 |
|---|---|---|
| RC-RISK-001 | 风险品策略7阶段生命周期与标品唯一性约束 | [rules/RC-RISK-001.md](rules/RC-RISK-001.md) |
| RC-SPECIAL-001 | 特管药品三源匹配与不可见不可买/可见不可买 | [rules/RC-SPECIAL-001.md](rules/RC-SPECIAL-001.md) |
| RC-FORBID-001 | 不可售管理与Redis初始化 | [rules/RC-FORBID-001.md](rules/RC-FORBID-001.md) |
| RC-BLACK-001 | ERP销售黑名单层级传播与库存共享联动 | [rules/RC-BLACK-001.md](rules/RC-BLACK-001.md) |
| RC-OUTBOUND-001 | 出库限制与合营加价黑名单 | [rules/RC-OUTBOUND-001.md](rules/RC-OUTBOUND-001.md) |
| RC-INTEG-001 | 风控与前台ES/上架/限销的集成规则 | [rules/RC-INTEG-001.md](rules/RC-INTEG-001.md) |

## MQ Topic 清单

| Topic | 方向 | 用途 |
|---|---|---|
| `<ITEM_PREFIX>_item_risk_strategy_topic` | CC -> Consumer | 风险策略通知/下架/恢复 |
| `<ITEM_PREFIX>_item_risk_strategy_goods_topic` | CC -> Consumer | 风险商品增量处理 |
| `<CORE_PREFIX>_special-control-process` | CC -> Consumer | 特管药品三源匹配处理 |
| `<CORE_PREFIX>_special-control-strategy-detail` | CC -> Consumer | 策略明细变更级联 |
| `<ITEM_PREFIX>_item_like_special_topic` | Consumer内部 | 疑似特管药品监控 |
| `<ITEM_PREFIX>_item_black_to_no_share_stock` | Web -> Consumer | 黑名单联动库存共享 |

## 生命周期

| 文档 | 范围 |
|---|---|
| [lifecycle/risk-strategy-special-drug.md](lifecycle/risk-strategy-special-drug.md) | 风险品策略与特管药品 |
| [lifecycle/forbid-blacklist.md](lifecycle/forbid-blacklist.md) | 不可售管理与黑名单 |
| [lifecycle/risk-integration.md](lifecycle/risk-integration.md) | 风控与前台集成 |

2026-09-19范围校正：合营加价及医保黑名单仅保留相邻能力导航；规则事实分别见价格能力与 MED-007/MED-008。本页入口/Topic清单用于定位，不代表每条外部路径已验证交付。
