# SS-SHELF-004 不可上架原因的消息维护与入口差异

## 状态

有效；2026-09-19 完成当前源码审校，运行效果未验证。

## 规则

CC producer 按每个 itemStoreId 向 ITEM_CAN_NOT_PUT_ON_REASON_TOPIC_V2 发送有序消息，以商品ID作为顺序键。Consumer `ItemCannotPutonReasonListener` 将原品与活动品ID扩展，INSERT按200条写原因，其他非空操作按该原因删除，再查询全部剩余原因回写 Redis；无原因则删除键。

CC `ItemStoreCannotPutOnReasonApiImpl` 直接 multiGet Redis 并按逗号解析，未实现本次查询回源DB或自动修复。V2按显式原因与经营模式/渠道分支过滤，合营对证照注销/过期的该类历史原因有例外；V3 B2B汇总原因并跳过指定人员开票原因（另做实时检查）。因此“任何原因在所有入口都阻止上架”不成立。核心证照实时门禁另见SS007。

### 门禁决策表

| 场景 | 当前处理 | 边界 |
|---|---|---|
| INSERT有效原因 | 写DB后刷新原品/活动品Redis | 不证明DB与Redis原子一致 |
| 非INSERT有效操作 | 删除指定原因，再刷新剩余原因 | 不清除其他仍有效原因 |
| V2证照原因2/9且合营 | 该历史原因分支豁免 | 核心证照实时注销仍另行阻断 |
| V3原因12 | Redis原因汇总跳过 | 改由指定人员开票实时查询判断 |
| 售价低于成本 | 不属于下列原因枚举 | V2提示/V3阻断见SS008，不写虚构PRICE_LOWER_COST |

源码原因枚举为 1批文注销、2证照注销、3范围外、4不可经营范围、5剂型、6存储类别、7功能疗效、8管理类别、9证照过期、10质管、11特管、12指定开票、13ERP码修改待确认、15平台风险、16店铺特管、17处罚；没有历史表的NO_LICENSE/PRICE_LOWER_COST/SPECIAL_DRUG_NO_AUTH枚举。

配置边界：该Consumer Redis写入为set/del，未在此声明商品详情TTL；不将通用证照版本/详情缓存配置视为此路径已证实依赖。

## 适用范围

消息维护、Redis读取和已核实的CC V2/V3消费差异；各触发源以及所有第三方入口完整原因集合另验。

## 必要结果

需核对源消息、原品/活动品原因DB和Redis、目标校验入口；源码治理未验证投递及缓存序列化实际效果。

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/common/rocketmq/producer/ItemCannotPutonReasonRocketService.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/ItemCannotPutonReasonListener.java`
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/config/enums/ItemStoreCannotPutonReasonEnum.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemStoreCannotPutOnReasonApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemStoreInfoApiImpl.java`

## 验证案例

覆盖INSERT/删除后剩余原因、活动品扩展、重复消息、Redis失败、V2合营原因例外、V3原因12实时判断。待运行。

## 异常与补偿

Consumer未声明DB/Redis事务；异常时reconsumeTimes等于16记录后结束，其余抛异常。没有“重试必然最终一致”或查询自动修复保证。

## 当前代码风险

DB写成功后Redis失败、消息达阈值结束，以及写入JSON字符串与读取逗号转换的兼容性须运行核验；未擅自修改业务代码。

## 来源与冲突

- 以当前源码为现状依据；未提供独立业务口径。
- 历史文档与实现不符处已纠正，原文保存在 v3.7.0 基线。源码风险保留，不据文档治理认定业务验收通过。

## 维护信息

- 最后核验：2026-09-19（源码及文档治理；业务运行未验证）
- 关联规则：`SS-SHELF-001`（统一入口）、`SS-SHELF-008`（核算成本价门禁）
- 关联需求：无
