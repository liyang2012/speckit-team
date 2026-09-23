# PRICE-014 价格区间聚合与删除同步

## 状态

有效。最后核验：2026-09-20（Codex 复核区间计算、事务与发送链；未执行业务运行验收，保留此前审校历史）。

## 规则

`calculusPrice` 实际委托 `EsCommonOptionServiceImpl.getItemDailyPriceRangeDTO` 计算区间，而非同类中同名方法。实现包含非自营 COMMON-PRICE 区间，并非排除合营/三方；自营按分公司自主定价开关分两路。

普通自营将客户与商品客户策略的类型映射到 level 0 店铺价、level 1 商品级 ERP 的 MP_001..009 字段、level 2 客户级 ERP 的 codeKey 1/2/3 字段，再合并未删除且在有效期或长期有效的固定策略价，以及在活动期、启用未删除的 ERP 新价。当前调用拆分后的查询，再由 Java `selectRangePrice` 仅保留 `Conv.NDec(price)>0` 的值，按商品计算最低价和最高价；不调用 Mapper 中旧的 `selectRangePrice` 聚合 SQL，也不计算均价。level 0 查询仅按商品 ID 取价，没有按传入价格类型或 `is_delete` 筛选。

非自营查询 `COMMON-PRICE`，Java 仅排除 null，零价和负价都可参与最低/最高价计算。自主定价自营取配置中的诊所、连锁、药店三类价格，SQL 直接计算 MIN/MAX；这两路查询都未加正价或 `is_delete` 条件，不能套用普通自营的正价过滤。

结果与已有未删除区间比较：新有旧无或数值变化写 price_type=1 最低、2 最高；旧有新无则软删除旧区间；相同则不写。`calculusPrice` 声明 Spring `@Transactional`，先写新增/变更区间并逐商品调用多码同步，再软删除缺失区间并逐商品调用多码同步；这些调用在方法返回前发生，没有提交后回调。表名含 daily 不代表按日期保留每日历史。

多码同步只组装 `UPDATE_DB_ITEM_DAILY_PRICE_RANGE` 事件。发送器查询不到活动品时直接返回，不发 MQ；存在活动品时调用 `MqSendMsgUtil.syncSend`。该工具捕获发送阶段的异常、对非 SEND_OK 结果记日志，不向调用方返回失败状态；消息构造和活动品查询位于这个 catch 之外，其异常仍可传播。本地事务声明不保证 DB 与 MQ 原子提交，方法成功也不证明活动品区间投影已完成。

当前普通自营为空、但自主定价自营与非自营混合存在时，`getPriceRangeDTOList` 因普通自营 ID 为空提前返回，遗漏前面已计算的非自营结果；后续 calculusPrice 可因此删除非自营旧区间。

## 适用范围

当前列明入口与当前源码；数据库、缓存、消息和下游投影的运行结果未验证。

### 动态开关与配置依赖

| 配置 Key | 源码默认值 | 生效条件 | 影响 | 证据引用 |
|---|---|---|---|---|
| `store.pricetype.zzdj.zzdjzsj` | 字段未初始化，Java 默认 null | 自营分公司自主定价开启 | 作为诊所价类型参与自主区间 SQL | `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/prop/StorePriceTypeZzdjProperties.java` |
| `store.pricetype.zzdj.zzdjlsj` | 字段未初始化，Java 默认 null | 自营分公司自主定价开启 | 作为连锁价类型参与自主区间 SQL | `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/prop/StorePriceTypeZzdjProperties.java` |
| `store.pricetype.zzdj.zzdjydj` | 字段未初始化，Java 默认 null | 自营分公司自主定价开启 | 作为药店价类型参与自主区间 SQL | `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/prop/StorePriceTypeZzdjProperties.java` |

分公司开关由 `CommonCacheApiImpl.getIsIndependentPricing` 读取分公司内存配置；该方法在 branchId 空或缓存对象缺失时返回 false，但区间入口对 branchId 空的自营商品先跳过。源码默认值、缓存回退和环境实际配置值分开；本轮未读取运行配置，实际生效值未验证。

## 必要结果

| 场景 | 当前结果 |
|---|---|
| 普通自营类型价+有效固定价+有效ERP新价 | Java 仅聚合正价的 min/max；零价、负价不参与 |
| 非自营单独请求 | COMMON-PRICE 非 null 值可形成区间，包含零价和负价 |
| 自主定价自营 | 诊所/连锁/药店配置类型的 SQL MIN/MAX；未限制正价或未删除记录 |
| 仅自主定价自营+非自营混合 | 当前分支可能漏非自营区间 |
| 旧有区间而新计算无结果 | 删除旧区间并发多码同步调用 |
| 新旧数值相同 | 不执行区间写入 |
| 无对应活动品 | 原品区间照常按比较结果写入，发送器跳过 MQ |
| 发送阶段异常或非 SEND_OK | 发送工具只记日志，不能据此认定本地事务回滚或已完成补偿 |

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemStorePriceApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/es/service/impl/EsCommonOptionServiceImpl.java`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/store/ItemStorePriceMapper.xml`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/base/ItemDailyPriceRangeMapper.xml`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/pricestrategy/CustPriceStrategyMapper.xml`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/pricestrategy/ItemCustProdPriceStrategyMapper.xml`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/commonCache/service/CommonCacheApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/prop/StorePriceTypeZzdjProperties.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/multiplecode/MultipleCodeSyncApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/common/rocketmq/producer/AggMultiPleCodeRocketService.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/common/rocketmq/MqSendMsgUtil.java`

## 验证案例

上述必要结果是源码推导的验证预期；验证矩阵见 `../verification/lifecycle-cases.md`，未执行。

## 异常与补偿

计算缺失可能触发旧区间软删除，混合批次风险已记录。入口未统一捕获异常；发送阶段吞错与 catch 外异常传播的边界不同，未见本入口失败后的统一补偿保证。未做 DB/MQ/多码运行验收。

## 当前代码风险

混合自主定价/非自营批次遗漏结果会被删除分支放大。普通自营 level 0 未按价格类型/删除状态筛选，非自营及自主分支允许零价/负价且未过滤删除状态；这些当前实现是否符合业务意图待确认。事务内先发 MQ 后返回，可能存在消息先于提交可见、DB 回滚后消息已发出或发送吞错后 DB 提交等不一致窗口；发生情况、补偿效果、批量 SQL 大小和环境配置均待运行验证，不宣称已运行定时任务。

## 来源与冲突

- 当前代码为本轮事实来源；业务人员口径未提供，不将未经确认的业务意图写成已满足要求。
- 2026-09-20 纠正旧文档与 2026-09-19 审校报告中的“无事务”和普通自营“price!=0 允许负数”结论，补齐辅助查询、配置和发送链证据；旧报告及审校历史保留，不能作为现行事实。
- 文档误写已按当前实现修正；筛选策略业务意图及运行行为仍未验证。

## 维护信息

- 审校者：Codex；核验日期：2026-09-20；依据：当前源码；本次范围为区间计算、配置声明、事务与发送边界。
- 责任 Owner / Reviewer：待指定；本轮审校者不替代维护责任人。
