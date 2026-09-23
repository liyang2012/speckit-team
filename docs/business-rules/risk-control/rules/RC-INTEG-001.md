# RC-INTEG-001 风控在上架、前台查询与投影中的不同入口

## 状态

有效；2026-09-19 按当前源码修正文档。运行结果未验证。

## 规则

风控有多个接入点，不能表示为全业务通用的“四层固定顺序门禁”。

| 入口 | 已核验行为 | 边界 |
|---|---|---|
| putOnCheckV2 | 店铺证照/企业匹配→若含B2B检查所列不可上架原因→B2B组织/指定开票/质管/NOT_SEE/风险原因→后续价格和禁售等 | 各分支从valid集合剔除，合营证照分支有例外；低于成本提示处剔除调用已注释 |
| putOnCheckV3 | 先处理缓存不可上架原因，跳过原因12，再成本和其他检查 | 低于成本分支实际剔除，不能套用V2提示语义 |
| ItemStoreInfoEsServerImpl.joinSearchEs | 添加is_delete=false、is_sale=true、is_erp_sale=true | 只有调用该helper的查询有这些条件；同类其他查询不自动继承 |
| initSpecialControlDrug | DB商品资料→本地硬编码checkIsSpecialControl→命中设置isSpecialControl=true | 不调用三源策略；异常捕获后返回原列表，不清除未命中对象既有true值 |
| 不可上架原因初始化 | 特管/质管记录扫描→INSERT消息 | 见RC-FORBID-001，不是启动已执行或Redis完成证明 |

前台硬编码匹配包括ERP标记、通用名精确列表/包含/前缀、经营简码列表以及批文前缀与血液制品/疫苗名称组合，来源与动态三源策略不同。不能把展示标记等同于禁售或购买资质判定。

活动品特管限销根据任一源为2发送添加，否则删除；聚合结果1不必然走删除（混合1+2仍添加），见RC-SPECIAL-001。不可上架原因、前台ES字段、硬编码展示标记是独立观察面。

## 适用范围

- 包含：本卡列明的方法、条件与源码声明的副作用。
- 排除：未连接的运行环境、外部系统真实生效和相邻能力的完整业务规则；引用相邻卡仅用于导航。

## 必要结果

源码检查须满足上列分支和执行顺序。涉及DB、Redis、ES、MQ时，应分别观察记录和投影；方法返回或消息发送不能代替端到端完成证明。本次只核验源码与文档，不报告这些运行结果已成立。

## 代码证据

- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/store/service/impl/ItemStoreInfoEsServerImpl.java`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/store/service/impl/ItemStoreInfoServiceImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemStoreInfoApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/base/service/ItemStoreForbidApiImpl.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/core/SpecialControlProcessListener.java`

## 验证案例

见 [生命周期验证矩阵](../verification/lifecycle-cases.md) 中 `RC-INTEG-001` 的正常、边界和失败场景。矩阵是待执行案例，不是测试已通过的记录。

## 异常与补偿

上架预检同步读取的依赖失败与返回集合依入口而异；前台填充失败被捕获。ES过滤只判断已有文档值，消息发送/任务声明不足以证明最新风控投影完成。

## 当前代码风险

V2/V3门禁差异和动态策略/硬编码展示差异保留，不伪造统一规则。责任待确认；复核需明确HTTP/Dubbo入口、渠道、商品、缓存/ES版本与异步消息结果。

## 来源与冲突

- 代码行为：以上源码逐段核验，GitNexus用于入口定位，当前文件确定事实。
- 业务人员口径：未提供；实际Owner/Reviewer仍待确认。
- 需求或设计：不覆盖当前实现事实。
- 修订：撤回旧文档中无源码支持的统一顺序、即时生效或重试保证。原正文和审校记录保存在v3.7.0基线及review历史；业务意图是否要求更强保证仍待确认。

## 维护信息

- 最后核验：2026-09-19
- 关联规则：`RC-RISK-001`, `RC-SPECIAL-001`, `RC-BLACK-001`, `RC-OUTBOUND-001`, `RC-FORBID-001`
- 关联需求：无
