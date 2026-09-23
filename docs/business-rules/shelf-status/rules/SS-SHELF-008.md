# SS-SHELF-008 V2成本提示、V3自动上架拦截及失败日志边界

## 状态

有效；2026-09-19 完成当前源码审校，运行效果未验证。

## 规则

CC成本比较入口按店铺分组自营商品，每批500调用getMergeCompareOwnOrSupsCostAccountingWithSalePriceMap(false,true)。合并结果先本级、未命中再上级，并将活动品映射原品计算后映射回去。

### 门禁决策表

| 入口 | 自营B2B低于本级或上级成本 | 结果 |
|---|---|---|
| CC putOnCheckV2 / checkAndUpdateShelfStatus | 收集风险ID并加checkExplain | validProcessor已注释，仅提示，不因该项移除valid |
| CC putOnCheckV3 | 收集风险ID后validProcessor | 从valid移除，自动校验阻断 |
| putOnCheckCommon | 按storeId/supplierId组织调用V3 | 聚合通过IDs；它构造PO时未复制传入渠道，V3缺渠道会默认全部渠道 |
| Consumer putOnCheckV2 | 成本比较块已注释 | 不由该块提供成本拦截 |
| AssignpersonAutoShelfStatusListener | 开启自动恢复且有候选 | 先按成本结果移除，再调用checkAndUpdateShelfStatus |

`ItemStopSaleApiImpl.updateStatusByStopReason` 对恢复候选先执行完整putOnCheckCommon；指定开票恢复再读开关，失败日志只保留实际尝试IDs。缺货2/16及指定开票3会从固定checkExplain文本解析成本失败原因，生成AUTO_PUT_ON(19)、系统0、btwob日志事件。

**日志去向纠正**：CC insertAutoPutOnFailureChangeLog 和 Consumer recordAutoPutOnFailureLog 当前都只构造日志对象并按500调用 putChangeLogToES，没有在该路径调用 item_change_log Mapper。CC putChangeLogToES发送Kafka日志事件；因此不能声明已写 item_change_log DB，或存在独立日志事务。

## 适用范围

已核实的CC V2/V3、公共自动校验、缺货恢复及指定人员开票Listener；低于成本比较本身不等于店铺证照完整校验。

## 必要结果

按具体入口核对是否移出valid、是否调用状态写入，以及失败Kafka/ES日志；DB失败日志不是该源码已提供的必要结果。

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemStoreInfoApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemStopSaleApiImpl.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/AssignpersonAutoShelfStatusListener.java`
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/pricestrategy/api/ItemPriceCostaccountingRealApi.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/pricestrategy/service/ItemPriceCostaccountingRealService.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/pricestrategy/service/impl/ItemPriceCostaccountingRealServiceImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/change/service/ItemChangeLogApiImpl.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/store/service/ItemStoreInfoApiImpl.java`

## 验证案例

分别验证V2提示仍有效、V3本/上级拦截、关闭指定开票自动恢复、活动品映射、价格调用抛错、实际尝试IDs交集、Kafka失败及文案变化。均未运行。

## 异常与补偿

CC成本调用没有在helper内catch降级；异常向上中断。自动恢复入口@Transactional也已注释。失败日志发送不等于落ES且不提供DB事务，消息重试结果未验证。

## 当前代码风险

V2/V3语义不同；失败ID解析依赖固定文案；putOnCheckCommon未传入渠道且空data分支构造对象不return，null仍可能后续stream异常。保留源码风险与运行缺口。

## 来源与冲突

- 以当前源码为现状依据；未提供独立业务口径。
- 历史文档与实现不符处已纠正，原文保存在 v3.7.0 基线。源码风险保留，不据文档治理认定业务验收通过。

## 维护信息

- 最后核验：2026-09-19（源码及文档治理；业务运行未验证）
- 关联规则：`SS-SHELF-001`、`SS-SHELF-004`、`SS-SHELF-005`、`SS-SHELF-007`
- 关联需求：1059781

## 商品裂变职责纠正（2026-09-21）

裂变自动下架及成本独立判定不在本人改动范围。此前新增的独立下架服务、专项测试和所有调用已撤回，既有成本服务保持原样；不能将此前本地实验记录视为当前已交付的裂变联动能力。
