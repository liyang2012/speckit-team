# PR-QUOTA-001 购买额度、客户范围与特殊总量

## 状态

有效。最后核验：2026-09-20（Codex 局部补核额度字段与新旧表边界；复用源码未变的 2026-09-19 完整审校；未执行业务运行验收）。

## 规则

当前 CC ItemRestrictApiImpl.findRestrictByItemStoreIds 直接委派V2，front稳定委派V2/runtime；旧版本路由开关和完整混合列表API不再是当前实现。按商品去null/重，DB候选由restrict_type 2/3及指定cust_id两个查询组合。类型1客户资格由SQL选择；类型2按区域与客户类型同时匹配（空分别归全国01/ALL）；类型3按标签交集。DB全范围字段为空可放行；runtime按类型索引召回，空标签等异常记录不必与DB回退完全一致。

普通dimension=null/1及已允许的双空日期总量dimension2共同按七字段逐项非null MIN：日/周/月数量与次数、单笔数量；0参与，全null普通行也产生DTO。总量另要求开关允许、recordId非空，以及isRelationValid=1或请求relationId不属于1/2；未知非空dimension不输出。

七字段从新明细 `item_restrict_record` 映射到 `ItemRestrictRecordDO`，由 `ItemRestrictRecordAggregator` 按商品聚合并写入 `ItemRestrictDTO` 的同名字段。`Count` 表示数量，`Times` 表示次数，具体对应如下：

| 周期 / 限额 | 数量字段（BigDecimal） | 次数字段（Integer） | 明细 SQL 列 |
|---|---|---|---|
| 每日累计最大值 | `dayCount` | `dayTimes` | `day_count` / `day_times` |
| 每周累计最大值 | `weekCount` | `weekTimes` | `week_count` / `week_times` |
| 每月累计最大值 | `monthCount` | `monthTimes` | `month_count` / `month_times` |
| 每笔订单最大数量 | `orderCount` | 无对应单笔次数字段 | `order_count` |

聚合首条直接复制这七字段，后续对每个字段独立取非 null 最小值：一侧为 null 则取另一侧，两侧均为 null 则仍为 null，0 不被过滤。它既不将多条额度相加，也不扣减已购数量或次数；周期字段没有 dayNum/weekNum/monthNum 命名。

只要总量任一日期非空就走specialTotalRestrictList，按北京时间当前日比较已有边界。当前源码只拒绝反向完整区间、未来开始、已过结束，**缺一侧日期仍可能返回**；不符合旧9月14日“双侧必填”描述。双空总量参与普通MIN，不进特殊列表。特殊DTO含recordId、erpPk、source、beginDate、endDate、timeRangeCount；只有特殊命中也返回含商品ID的兼容DTO，计算视图与包装计算分开。起购量/最小单位仍从旧item_restrict补入。

旧主表 `item_restrict` 的 `ItemRestrictDO` 也保留相同的 Count/Times 字段，但当前 CC V2 客户额度查询不以旧主表的周期额度覆盖新明细聚合值。`fillStartNumAndMinUnit` 调用 `findRestrictByItemStoreIdsWithStartNum`，只读取未删除旧记录的商品 ID、`start_num`、`min_unit`，补入 `startNum`（起订数量）与 `minUnit`（最小可售单位）；这两个字段不参与七字段 MIN。旧表周期额度另由下述 HasRestricted 投影维护，不能当作本次客户匹配结果。

CC/front itemRestrict.totalEnabled默认false。DB每次捕获开关；front runtime只在构建/增量应用时捕获，查询不再次看配置。runtime异常/未初始化回退本地DB，DB也失败返回空查询视图；CC查询异常向外传播。

HasRestrictedListener是另一套投影：SQL取未删除且time_range_count为空或end_date>=数据库CURRENT_DATE的明细，不按客户、开始日、总量开关/关联资格筛选。八字段（七周期+timeRangeCount）任一非null标记1，逐字段MIN写旧主表，范围取查询第一条记录非空值。然后发送日周月六字段及timeRangeCountList到订单消息（不含orderCount）、Kafka标记、限购ES重推。不能把投影聚合等同当前客户查询结果。

## 适用范围

当前列明入口与当前源码；数据库、缓存、消息和下游投影的运行结果未验证。

## 必要结果

| 条件 | 当前源码结果 |
|---|---|
| 普通多条 / 双空日期总量 | 七字段独立MIN，0有效 |
| 仅有日期总量 | 兼容DTO非null，特殊列表逐条；不计算剩余额度 |
| 单侧日期 | 存在边界有效可返回；历史双必填要求未实现于当前代码 |
| 总量关联无效且relationId=1/2 | 排除 |
| runtime已初始化 | 查内存当前已应用版本；配置切换需刷新 |
| timeRangeCount有值但未来开始 | HasRestricted投影可提前标记，查询仍按开始日过滤 |

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictApiImpl.java#ItemRestrictApiImpl#findRestrictByItemStoreIds`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictV2ApiService.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/restrict/RestrictRuleQueryResult.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/restrict/ItemRestrictRecordAggregator.java`
- `item2/jzt-item-cc/jzt-item-infra/src/main/java/com/jzt/zhcai/item/store/entity/ItemRestrictRecordDO.java`
- `item2/jzt-item-cc/jzt-item-infra/src/main/java/com/jzt/zhcai/item/store/entity/ItemRestrictDO.java`
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/store/dto/ItemRestrictDTO.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/restrict/ItemRestrictRecordMatcher.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/config/nacos/NacosConfig.java`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/store/ItemRestrictRecordMapper.xml`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/store/ItemRestrictMapper.xml`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/restrict/service/impl/ItemRestrictServiceImpl.java`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/restrict/service/impl/ItemRestrictServiceV2Impl.java`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/restrict/service/impl/ItemRestrictRecordRuntimeQueryServiceImpl.java`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/restrict/runtime/RestrictRuleQueryResult.java`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/restrict/runtime/ItemRestrictRecordMatcher.java`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/config/nacos/NacosConfig.java`
- `item-front/item-front-server/item-front-service/src/main/resources/mapper/restrict/ItemRestrictRecordMapper.xml`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/core/HasRestrictedListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/store/service/ItemRestrictApiImpl.java`
- `jzt-item-consumer/src/main/resources/mapper/store/ItemRestrictRecordMapper.xml`

## 验证案例

上述必要结果是源码推导的验证预期；验证矩阵见 `../verification/lifecycle-cases.md`，未执行。

## 异常与补偿

front runtime失败回退DB，双失败空视图；HasRestricted恰3次异常停止抛出，未证明重放或订单Redis落地；日期要求差异保持开放。

## 当前代码风险

历史双日期要求与当前单侧放行不一致，保持待确认业务意图/源码风险。HasRestricted用数据库日期，查询用北京日期；投影第一条范围无ORDER BY，不能保证稳定选择。runtime/DB失败空视图可能被消费者当无限购，跨渠道见PR-CHANNEL-001。

## 来源与冲突

- 当前代码为本轮事实来源；业务人员口径未提供，不将未经确认的业务意图写成已满足要求。
- 文档旧描述不符处按当前实现修正；运行行为未验证。

## 维护信息

- 审校者：Codex；核验日期：2026-09-20；依据：当前源码字段、聚合器与旧表补充查询局部复核。原 17 份源码整文件指纹与 2026-09-19 完整审校一致，复用其其余分支、事务、顺序和异常结论；历史审校保留。
- 责任 Owner / Reviewer：待指定；本轮审校者不替代维护责任人。

## 配置依赖

| 配置 Key | 源码默认值 | 生效条件 | 影响 | 证据引用 |
|---|---|---|---|---|
| itemRestrict.totalEnabled（CC） | false | DB候选查询 | 是否查询总量维度 | `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/config/nacos/NacosConfig.java` |
| itemRestrict.totalEnabled（front） | false | DB回退或runtime构建/增量 | 总量入选；runtime查询读已应用状态 | `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/config/nacos/NacosConfig.java` |

以上仅为源码默认值，实际环境配置未验证。
