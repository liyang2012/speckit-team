# SS-SHELF-002 渠道独立状态及主表聚合优先级

## 状态

有效；2026-09-19 完成当前源码审校，运行效果未验证。

## 规则

渠道记录在 item_store_info_channel_status 按商品和 distributionChannel 维护。`batchUpdateUpOrDownStoreInfo` 是独立聚合方法：读取商品全部渠道行，对请求渠道在内存中应用目标状态，再计算主表字段。

- 只要任一渠道 PUT_ON(3)，主表为3。
- 没有3但任一渠道 TAKE_DOWN(2)，主表为2。
- 其余从 WAIT_PUT_ON(1) 起算并保持1；不是“混合=0”，也不把渠道审核中4聚合为主表4。
- distributionChannel/text 只拼接已上架渠道；channelShelfStatus 拼接各渠道名称:状态；stopReason 拼接非上架渠道原因，待上架使用初始化原因。

聚合方法与渠道写入是分开的调用；updateShelfStatus 本身不调用此聚合方法。不能保证它们在同一事务或每个入口都同步更新。OnOffShelfRule 当前只组装 B2B 操作人和时间，ZYT分支已注释。

## 适用范围

渠道实体/枚举、状态写入和独立聚合算法；前台全链和各调用方是否及时触发聚合另验。

## 必要结果

聚合被实际调用后，主表字段应与此算法相符；无渠道记录的商品会跳过。运行一致性未验证。

## 代码证据

- `item2/jzt-item-cc/jzt-item-infra/src/main/java/com/jzt/zhcai/item/store/entity/ItemStoreInfoChannelStatusDO.java`
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/store/enums/DistributionChannelEnum.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/third/store/service/ItemOperationThirdStoreInfoApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/v2/assembly/rule/OnOffShelfRule.java`

## 验证案例

覆盖3+2→3、2+1→2、4+1→1、全部3、没有渠道记录、B2B操作人与ZYT分支不组装；待运行。

## 异常与补偿

聚合没有独立事务注解，500条分批更新后调用采购消息；不承诺与渠道表写入原子一致或自动补偿。

## 当前代码风险

调用顺序和后置消息失败可能造成渠道/主表短时或持续不一致，需对账；未从源码证明所有入口最终汇聚。

## 来源与冲突

- 以当前源码为现状依据；未提供独立业务口径。
- 历史文档与实现不符处已纠正，原文保存在 v3.7.0 基线。源码风险保留，不据文档治理认定业务验收通过。

## 维护信息

- 最后核验：2026-09-19（源码及文档治理；业务运行未验证）
- 关联规则：`SS-SHELF-001`（统一入口）、`SS-SHELF-006`（智药通默认状态）
- 关联需求：无
