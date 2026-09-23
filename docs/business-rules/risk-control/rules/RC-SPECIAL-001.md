# RC-SPECIAL-001 特管药品三源顺序匹配与活动品独立分支

## 状态

有效；2026-09-19 按当前源码修正文档。运行结果未验证。

## 规则

消费入口读取商品后顺序调用ERP、平台YJJ、质管三源；调用本身可能变更禁售/限销，不能描述成三个无副作用的并行判断。ERP依据商品isSpecialControl，返回0或1；平台与质管可返回0/1/2。0非特药，1不可见不可买，2可见不可买；本入口不根据客户采购资质返回“可见可买”。

平台匹配按返回的策略明细顺序取首个命中：经营简码精确匹配；名称维度匹配通用名或商品名；批文+名称要求批文左匹配且任一名称满足所配匹配方式；单独批文按所配方式匹配。传入规则集合为空时会读取全部策略。匹配方式1模糊、2精确、3左匹配。不能把药品类别名称直接映射为固定结果。

### 门禁决策表

| 三源结果 | 聚合specialShowRule | 活动品(isDuplicate=1)事件 |
|---|---|---|
| 任一为1，另有2 | 1 | 添加限销（独立判断任一源2） |
| 任一为1，无2 | 1 | 删除限销 |
| 无1，任一为2 | 2 | 添加限销 |
| 全0 | 0 | 删除限销 |

活动品事件先发送，再调用specialSyncDbAndEs：更新DB specialShowRule、发送Kafka扩展投影；清除态在消息中将specialShowRule写为空字符串。每个YJJ/质管源的specialPro按0删除限销和禁售、1删除限销并加禁售、2加限销并删禁售处理；这与最终聚合是不同层次。

上架NOT_SEE校验与新标品入库checkSpecialStrategy是独立入口；后者匹配到明确特管时抛ItemException，疑似特管返回人工复核提示。前台硬编码特药展示检测另见RC-INTEG-001，不能当作三源策略已一致的证据。

### 配置依赖

| 配置 Key | 源码默认值 | 生效条件 | 影响 | 证据引用 |
|---|---|---|---|---|
| `es.itemStoreSearch.index` | 无内联默认值 | Consumer特管处理服务ES相关读取 | 定位商品索引，不是三源判定缓存TTL | `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/special/api/impl/SpecialControlProcessApiImpl.java` |
| `rocketmq.core.name-server` | 空字符串 | SpecialControlProcessListener绑定核心MQ | 决定监听连接声明，实际连接未验证 | `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/core/SpecialControlProcessListener.java` |

配置实际生效值、连接与投影状态均未验证。原缓存TTL声明在本链路无证据，已撤回。

## 适用范围

- 包含：本卡列明的方法、条件与源码声明的副作用。
- 排除：未连接的运行环境、外部系统真实生效和相邻能力的完整业务规则；引用相邻卡仅用于导航。

## 必要结果

源码检查须满足上列分支和执行顺序。涉及DB、Redis、ES、MQ时，应分别观察记录和投影；方法返回或消息发送不能代替端到端完成证明。本次只核验源码与文档，不报告这些运行结果已成立。

## 代码证据

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/core/SpecialControlProcessListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/special/api/impl/SpecialControlProcessApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/specialcontrolleddrugstrategy/service/SpecialControlledDrugStrategyApiImpl.java`

## 验证案例

见 [生命周期验证矩阵](../verification/lifecycle-cases.md) 中 `RC-SPECIAL-001` 的正常、边界和失败场景。矩阵是待执行案例，不是测试已通过的记录。

## 异常与补偿

入口无整体事务，前一源的副作用可先于后一源失败。重消费次数恰为16时记录并返回，其余抛异常。Kafka发送未等待消费或ES落地，不能承诺最终一致或可见性已生效。

## 当前代码风险

混合1+2时聚合不可见但活动限销分支仍添加，必须按各投影观察；三源部分执行、重复消息及终止重试需要运行核验。责任待确认。

## 来源与冲突

- 代码行为：以上源码逐段核验，GitNexus用于入口定位，当前文件确定事实。
- 业务人员口径：未提供；实际Owner/Reviewer仍待确认。
- 需求或设计：不覆盖当前实现事实。
- 修订：撤回旧文档中无源码支持的统一顺序、即时生效或重试保证。原正文和审校记录保存在v3.7.0基线及review历史；业务意图是否要求更强保证仍待确认。

## 维护信息

- 最后核验：2026-09-19
- 关联规则：`RC-RISK-001`, `RC-BLACK-001`, `RC-OUTBOUND-001`, `RC-FORBID-001`, `RC-INTEG-001`
- 关联需求：无
