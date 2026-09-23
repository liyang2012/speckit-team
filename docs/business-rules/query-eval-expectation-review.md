# 查询评测预期与业务边界复核

本记录区分检索排序修复和业务问题本身缺少条件。评测案例不参与查询打分；不能把当前输出直接抄成期望值。

## 三个保留原预期的路由问题

| 案例 | 保留的主能力 / 规则 | 判定依据 |
|---|---|---|
| `variant-tx-mq` | `integration-consistency` / `IC-TXMQ-001` | 问题询问通用事务提交后消息机制；标品编辑发送多种消息是一个具体使用场景。 |
| `pa-status-lock` | `product-admission` / `PA-APPLY-009` | 问题明确限定申码；不能用商品变更审核的待审记录规则代替申码状态枚举。 |
| `sr-channel-split` | `sales-restriction` / `SR-LIMIT-005` | 问题明确限定限销；渠道上下架状态独立维护不等于限销范围独立配置。 |

三个案例增加首条规则断言，原主能力和规则预期不变。范围词从 `aliases.md` 的已维护导航读取，不按案例 ID 或整句配置排序例外。

## 成本倒挂的触发时点

原问题 `variant-below-cost` 是“商品卖价定得比成本还低会怎么样？”。它没有说明成本变更事件、商品在架状态、申请上架或恢复上架，不能仅据价格比较结果断言自动下架。

2026-09-19 使用 GitNexus 定位后读取当前源码：

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/CostAccountingPriceRealChangeListener.java#CostAccountingPriceRealChangeListener#onMessage`：成本价变更 Topic 消费后调用成本比较，结果非空时执行下架及通知。`updateItemShelfStatus` 明确传入 B2B、原状态 PUT_ON、目标状态 TAKE_DOWN。对应 `PRICE-011`。
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemStoreInfoApiImpl.java#ItemStoreInfoApiImpl#putOnCheckV3`、`getSelfOperatedSalePriceBelowCostAccountingMap`：上架校验读取比较结果，自营商品进入成本门禁，不符合者移出有效集合并返回成本拦截说明。`putOnCheckCommon` 汇总上架校验结果。对应 `SS-SHELF-008`。

因此保留原问题及案例 ID，把预期改为 `ambiguous`，要求同时保留这两组候选并要求源码复核。另新增“核算成本价变更后”和“申请上架时”两个条件明确的独立案例，分别要求 `PRICE-011`、`SS-SHELF-008` 首位。该调整来源于触发条件差异，不是接受当前排序来提高分数。

业务歧义配置放在 `query-disambiguation.json`。它只识别已经召回的两个场景，不注入规则或提高打分；配置保留源码引用。未获取运行配置、消息、数据库或实际请求证据，本记录不证明任何运行实例已下架或已被拦截。

## 医保比较问题的知识边界（2026-09-20）

保留 `cross-med-vs-normal-shelf` 原问题“医保商品和普通商品的上下架规则有什么不一样？”。原预期为能力 `medical-insurance` / `shelf-status` 任一命中，以及规则 `SS-SHELF-001` / `MED-006` 任一命中。这个断言只能检查相关入口，不能证明提问所要求的差异。

复核当前规则及源代码后，`MED-006` 实际是医保区域字段到 Kafka 的投影，不是医保上下架规则：

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/ItemMedicalAreaListener.java#getItemMedicalAreaMessage`、`setYiBaoArea`、`sendKafkaMessage` 只组装区域字段并发送消息，没有执行上下架写入。
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemStoreInfoApiImpl.java#checkAndUpdateShelfStatus` 按渠道及上架目标状态进入校验，再委托状态写入；这段实现没有建立医保与普通商品的两套流程。
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/store/service/impl/ItemStoreInfoMergeServerImpl.java#fillMedicalInsurancePrice` 是 `MED-007` 的缓存读取与价格展示依据，不能替代上下架差异证据。

因此该题仍应召回 `SS-SHELF-001` 作为通用上下架证据入口，预期 `matched` 且必须继续源码核验，删除无关的 `MED-006` 命中选项。当前已维护语料不足以证明比较所问的专门差异；相关入口命中不等于已回答差异，也不计作完整跨能力覆盖。该审定没有证明全系统不存在医保特殊门禁；若以后找到实际分支及证据，应补规则并重新审定预期。

审定过程中曾将其暂列为 `not_found`；独立复查纠正了这一处理：查询器负责证据入口导航，不能因为尚无差异结论就排除相关的通用规则。保留这段审定过程，不以当前召回结果决定业务预期。

另增加两个有明确语义依据的正向案例，分别用简短问法与明确入口问法询问医保价展示和上下架入口，要求 `MED-007`、`SS-SHELF-001` 两组都命中，且同时覆盖两个能力。简短问法即使失败也保留，不用长问句替换来掩盖召回不足。

## 原问题中的错误前提

线程池“三类统一约定”、字典“同时内存和 Redis 两份”、限购审核“先锁定配置”和详情“两级缓存”等问法含有旧文档前提。相关规则正是纠正这些前提的证据入口，所以保留原题及其正确规则预期，不批量改为拒答。回答须使用现卡已核验的边界：线程池样例而非统一规范，字典可选缓存，待审计数检查而非加锁，Redis 组合读取与 ES 缺失兜底。标识符 `getItemDetailFromEs` 当前仍存在，不能因规则卡漏写方法名就把正确检索预期改掉。

全链路日志、健康检查和补偿任务问题也只评测入口导航；命中不证明所有服务均接入、线上端点已暴露或补偿已经完成。各问题的事实审定和源码依据另列在本版验收附件中。

## 三方同步的有效入口

`cross-third-sync` 原问保持“三方商品创建之后，库存和价格数据是怎么同步进来的？”。原候选规则为 `IC-DATAX-001`、`PRICE-013`、`PRICE-001`，原候选主能力为 `product-admission`、`integration-consistency`、`price`。当前源码审定只保留 `price` / `PRICE-013` 作为直接证据入口，并要求源码复核：`ThirdPriceSyncListener` 处理三方 ERP 入站、已申码商品及同步标识／托管过滤。

`IC-DATAX-001` 当前维护的是 FDG 库存双通道和药九九价格 Redis 样例；`PRICE-001` 维护托管结束或同步请求标识，都不能据此证明三方商品创建完成后的完整同步链。因此不再将这些广义关联视为该题的正确命中。`INV-STOCK-001` 是 AMS 库存入口，不能为接受当前输出而补入正确预期。三方库存部分缺少专门规则，继续保留覆盖边界，不因价格入口命中就宣称两部分均回答。

## 统计口径

2026-09-20 补充的术语导航使用原有能力映射：前台详情页／前台价格展示／毛利率指向已维护 FQ 入口，字典与线程池补足原有复合别名的基础名称，下架属于上下架能力。受能力范围限制的 `线程池 → ThreadPool`、`运费 → Freight` 是当前源码中的中英文命名对应，分别见 `ES-THREADPOOL-001`、`SP-FREIGHT-001`；医保范围的 `缓存 → cache` 对应 `MED-005` 的缓存前缀及 API 名称。不可见／可见不可买在 `SR-LIMIT-003` 与 `RC-SPECIAL-001` 都有含义，能力映射保留为共享词，不能独占指向限销。扩展仅参与词法／BM25，不作为原问题的精确标识符，也不包含评测原句或规则 ID。跨能力时没有唯一范围就不启用这些限定扩展。“一品多码 → 活动品”沿用已维护的一品多码术语，是单向词法扩展；不反向假设所有活动商品都属于该实现。

全量复测又确认并修复了主题导航缺口：`追溯码`（QC-TRACK-001）、`采购中心`（SP-NOTIFY-001）以及完整复合词`医保价格`（MED-007）。后者避免把一个医保价格主题拆成普通价格和医保两个独立能力。重新阅读具名源码后，IC-COMPEN-001 补全 XXL-Job／定时任务称谓，MED-009 补全一品多码医保配置的对象名；未改业务预期，未承诺任务全集或消息完成。

撤销先前的 `下架 → takeDown`：上下架包含“下架”，不能把一般状态问题窄化为某个下架方法。也撤销 `库存和价格 → 价格库存同步`：两个独立主题的合取不应被强行合为一个事实入口。这些调整和基础排序修复均保留失败前的真实评测附件，不用弱候选补算主命中。

- `rule_hit_at_k` 统计“至少一个可接受入口命中”。旧字段 `rule_recall_at_k` 保留为同值兼容别名，不能称为完整链路召回率。
- `expected_rule_groups` 声明必要规则组，每组内可以有等价入口；分别报告规则组命中比例和全部组均命中的问题比例。没有该类案例时返回未评测，不输出 100%。
- `dimensions` 单独报告状态、主能力、任一规则、首位、全部必要规则组、能力覆盖和源码复核边界。`categories` 区分原始问题、口语变体、跨能力入口、场景条件、运行态、源码及负面问题。
- 现有 `cross-*` 案例的 `expected_rule_any` 仍只验入口，不据此宣称旅程完整。运行态与源码问题必须保留相应状态；这些状态维度进入评测门槛。
- `weak_candidates` 不计入主规则命中或完整组覆盖；旅程推荐单独返回，不改变规则状态和可信度。

新增域外负例包含“按天/按周/按月”，验证同义词的能力范围边界；“量子引力”等完全不相关负例不能单独证明该边界有效。
