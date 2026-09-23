# 价格业务规则

本目录记录价格的当前源码规则、生命周期和待验证结果。2026-09-19 由 Codex 完成23卡源码审校；本轮未连接中间件或执行业务运行验收。

## 能力边界

**包含**

- 商品价格、价格策略、独立定价、开放价格、成本核算价、价格同步、价格托管、三方价格同步、价格审核、价格区间、ES 同步、T+1 报表、比价中间表

**不包含**

- 限销与销售控制（独立记录）

## 维护责任

- Owner：待确认
- Reviewer：待确认
- 复核周期：`90` 天
- 升级路径：`出现低于成本价错销、价格计算死锁、环形加价溢出或前后台价格不一致时，升级至商品中心技术负责人与运营负责人`


责任核验（2026-09-19）：原登记团队未找到可核实的指派记录，保留在全库治理原始基线与责任核验清单；不将代理源码审校等同于团队责任确认。实际审校者见 review.json。
## 证据规则

证据优先级：

1. 当前代码行为
2. 已确认的业务人员口径
3. 需求或设计文档

来源冲突时，保留冲突和影响范围，不自行融合。

## 术语与对象

| 术语或对象 | 当前含义 | 适用范围 |
|---|---|---|
| 商品价格 | 门店商品在特定店铺的最终售价 | 门店商品 |
| 独立定价 | 店铺开关与允许价格类型配置；校验本身不决定售价优先级 | 店铺 |
| 价格策略 | 针对客户群或特定商品群设置的加价与折扣体系 | 客户与商品 |
| 维护价 | ERP 维护的底层商品价格 | 基础资料 |
| 核算成本价 | 按模式及共享开关选取；不是缺值无条件三级继承 | 门店商品 |
| 价格托管 | 由比价中心自动管控商品价格的机制 | 门店商品 |
| 挂网价 | 前端展示的最终售价，按优先级从多种策略中计算 | 门店商品 |
| 兜底价 | 自营无正最终价时的成本加成尝试；不是最低价保护 | 自营 |

## 生命周期地图

| 独立链路 | 入口与范围 |
|---|---|
| 查询与计算 | V5策略/兜底/合营加价；V2价格双源读取；开放平台配置顺序 |
| 写入与审核 | 人工改价、三方推价、托管，分别具有校验和事务边界 |
| 策略投影 | Rocket监听后Kafka/Rabbit；ERP新增监听仅改商品旗标 |
| ERP同步 | DataX字段与状态映射，与Java写入链分开 |
| 报表与监控 | T+1窗口推送、近7天成本变动查询 |

这些入口并非一条统一的 DB→Redis→MQ→ES 流水线。

生命周期终点由规则声明的必要结果决定，不能只用方法返回、主记录写入或消息发送成功代替。

## 系统入口与职责

| 入口类型 | 仓库或系统 | 入口 | 当前职责 |
|---|---|---|---|
| Dubbo | jzt-item-cc | `SalePriceDubboApi` | 最终售价、成本价与兜底价查询 |
| Dubbo | jzt-item-cc | `ItemIndependentPricingApi` | 独立定价策略校验与获取 |
| Dubbo | jzt-item-cc | `CustPriceStrategyApi` | 客户价格策略配置及同步 |
| Dubbo | jzt-item-cc | `ProdPriceStrategyApi` | 客户商品级价格策略配置及同步 |
| Dubbo | jzt-item-cc | `ProdPriceStrategyMainApi` | 客户商品价格策略主表查询、删除、结束 |
| Dubbo | jzt-item-cc | `ItemStorePriceApi` | 门店商品价格的查询、修改、三方同步、审核 |
| Dubbo | jzt-item-cc | `ItemStorePriceV2Api` | V2 批量价格查询双源路由 |
| Dubbo | jzt-item-cc | `ItemOpenPriceStrategyApi` | 开放平台价格策略配置 |
| Dubbo | jzt-item-cc | `OpenPlatformPriceApi` | 开放平台价格查询 |
| Dubbo | jzt-item-cc | `ErpNewPriceApi` | ERP 新维护价白名单及独立同步入口 |
| Dubbo | jzt-item-cc | `ItemCostAccountPriceApi` | 核算成本价涨价监控 |
| Dubbo | jzt-item-cc | `InitPriceStrategyApi` | 两类当前策略候选重推（固定字符串校验） |
| MQ | jzt-item-consumer | `ItemPriceTrustListener` | 价格托管 CREATE/UPDATE/END 生命周期 |
| MQ | jzt-item-consumer | `CustPriceStrategyListener` | 客户价格策略 ES 同步 |
| MQ | jzt-item-consumer | `CustProdPriceStrategyListener` | 商品客户价格策略 ES 同步 |
| MQ | jzt-item-consumer | `ErpNewPriceStrategyListener` | 新增/更新仅商品旗标；删除发策略删除与旗标 |
| MQ | jzt-item-consumer | `CostAccountPriceSendListener` | 核算成本价变更记录 |
| MQ | jzt-item-consumer | `CostAccountingPriceRealChangeListener` | 核算成本价变更后自动下架 |
| DataX | datax-item-erp | `NewPriceSchema.yml` | 监听 ERP 更新，将维护价同步入商品中心 |

## 生命周期文档

- [价格同步](lifecycle/price-sync.md)
- [独立定价](lifecycle/independent-pricing.md)
- [价格策略（总览）](lifecycle/price-strategy.md)
- [价格托管](lifecycle/price-hosting.md)
- [客户定价策略管理](lifecycle/cust-price-strategy.md)
- [商品客户定价策略管理](lifecycle/prod-price-strategy.md)
- [ERP 新维护价管理](lifecycle/erp-new-price.md)
- [核算成本价共享](lifecycle/cost-accounting-price.md)
- [三方价格同步](lifecycle/third-price-sync.md)
- [开放平台价格策略](lifecycle/open-platform-price.md)
- [比价中间表管道](lifecycle/comparison-price-pipeline.md)
- [售价计算、审核与价格区间](lifecycle/price-decision.md)
- [价格报表与成本监控](lifecycle/price-reporting.md)

## 规则索引

| 规则 | 含义 | 状态 |
|---|---|---|
| [PRICE-001](rules/PRICE-001.md) | 三方价格同步标识的已确认触发 | 有效 |
| [PRICE-002](rules/PRICE-002.md) | 店铺自主定价允许的价格类型校验 | 有效 |
| [PRICE-003](rules/PRICE-003.md) | ERP 新维护价同步与白名单管理 | 有效 |
| [PRICE-004](rules/PRICE-004.md) | 最终售价查询 V5 的策略选择与活动品还原 | 有效 |
| [PRICE-005](rules/PRICE-005.md) | 自营无正价时的兜底价 | 有效 |
| [PRICE-006](rules/PRICE-006.md) | 合营商品级与店铺级环形加价 | 有效 |
| [PRICE-007](rules/PRICE-007.md) | 价格托管 CREATE / UPDATE / END | 有效 |
| [PRICE-008](rules/PRICE-008.md) | 客户定价策略的区域重叠与自主类型校验 | 有效 |
| [PRICE-009](rules/PRICE-009.md) | 商品客户策略定价方式、有效期与编辑边界 | 有效 |
| [PRICE-010](rules/PRICE-010.md) | 核算成本选取、落库与变更记录 | 有效 |
| [PRICE-011](rules/PRICE-011.md) | 打平成本变更触发的 B2B 倒挂下架 | 有效 |
| [PRICE-012](rules/PRICE-012.md) | 价格变更审核配置与均价、毛利率门槛 | 有效 |
| [PRICE-013](rules/PRICE-013.md) | 三方 ERP 入站价格同步与部分完成边界 | 有效 |
| [PRICE-014](rules/PRICE-014.md) | 价格区间聚合与删除同步 | 有效 |
| [PRICE-015](rules/PRICE-015.md) | 开放平台价格策略 | 有效 |
| [PRICE-016](rules/PRICE-016.md) | 价格策略消息投影与重推边界 | 有效 |
| [PRICE-017](rules/PRICE-017.md) | T+1 价格变动推送报表 | 有效 |
| [PRICE-018](rules/PRICE-018.md) | 合营门槛加价与特殊加价规则 | 有效 |
| [PRICE-019](rules/PRICE-019.md) | 价格类型配置管理 | 有效 |
| [PRICE-020](rules/PRICE-020.md) | V2 批量价格查询双源路由 | 有效 |
| [PRICE-021](rules/PRICE-021.md) | 客户商品价格策略主表管理 | 有效 |
| [PRICE-022](rules/PRICE-022.md) | 核算成本价涨价监控 | 有效 |
| [PRICE-023](rules/PRICE-023.md) | 开放平台价格查询多版本逻辑 | 有效 |

## 完成条件与验证边界

- 文档治理：23卡当前证据、四维审校、生命周期、验证预期与Gap处置一致；源码默认与实际配置分开。
- 业务验收：按具体入口核对DB、Redis、策略索引、商品旗标、Rabbit节点缓存、外围价格回复及报表实收；不能用消息调用成功替代。
- 本轮只完成源码与文档治理。验证矩阵均为未执行预期；配置、并发、投递、补偿和最终一致性仍未验证。
- 每卡的源码风险继续保留；缺维护指派不能由代理审校人代替。升级需明确负责人与后续验证入口。

## 任务理解卡

业务范围覆盖自营、合营、三方及不同查询/写入入口。先定位 PRICE-001～023 的具体规则，再确认适用开关、事务范围和必要副作用。失败重推只是入口，是否补齐取决于当前筛选、时间窗口和实际运行证据。

## 查询建议

- 业务关键词：`价格`, `策略`, `独立定价`, `兜底价`, `核算成本价`, `价格托管`, `三方价格`, `审核`, `ES同步`
- 核心符号：`ItemPriceTrustListener`, `SalePriceDubboApi`, `ItemIndependentPricingApi`, `CustPriceStrategyApiImpl`, `ProdPriceStrategyApiImpl`, `ProdPriceStrategyMainApiImpl`, `ItemStorePriceApiImpl`, `ItemStorePriceV2ApiImpl`, `OpenPlatformPriceImpl`, `ErpNewPriceApiImpl`, `ItemCostAccountPriceApiImpl`, `CostAccountingPriceRealChangeListener`
- 精确数据或合同：`RocketMQ`, `Kafka`, `RabbitMQ`, `ES`, `Redis`, `TB_GOS_BUSI_PRODCUSTSPRICE`

## 当前证据边界

Wiki版本与快照见 [.wiki-state.json](.wiki-state.json)；语义审校日期及四维依据见 [review.json](review.json)，二者不等价。历史Markdown与审校保存在 [v3.7.0原始基线](../governance/v3.7.0/baseline.json)，历史审校也保留在review记录中。

## 持续补充待办

- [ ] 价格区间混合自主/非自营商品遗漏及全入口覆盖（PRICE-014）；源码缺陷推导尚未运行复现。
- [ ] B2B成本倒挂下架只是所审入口范围，不证明其他渠道全系统豁免（PRICE-011）。
- [ ] 客户策略batchReplace空实现、自营托管重新创建旧策略不恢复、普通失败Response可能部分提交（PRICE-007/008/015/019）。
- [ ] 三方推价副作用重试可能被同价过滤、策略Kafka异步失败未被监听重试捕获、ERP新增策略独立投影完整性（PRICE-013/016）。
- [ ] T+1全量缺店铺过滤、增量单次LIMIT；开放平台V1键类型不匹配及V5异常后空指针（PRICE-017/023）。
- [ ] 本轮全部运行案例与实际配置未验证；Owner/Reviewer待指定。具体当前Gap与原始处置见coverage.json、gap-review.json和verification目录。
