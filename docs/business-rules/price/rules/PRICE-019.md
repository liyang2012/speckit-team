# PRICE-019 价格类型配置管理

## 状态

有效。最后核验：2026-09-19（Codex 当前源码审校；未执行业务运行验收）。

## 规则

实际表为 `item_erp_price_type_config`（ERP映射）和 `item_sale_store_price_type_config`（全层级），不是旧卡中的item_price_type/item_sale_store_price_type。savePriceType先比较source/level/erpPriceCode/erpCustPriceCode；ERP表无记录且请求店铺维护价也视为无变化并拒绝。

source=1物理删除ERP配置并upsert全层级typeLevel=3；其他来源受自主定价门禁，level=1直接用erpPriceCode，否则替换X为erpCustPriceCode，然后写ERP表与全层级表。比较价配置非空时注册afterCommit调用comparisonPriceInit发送初始化事件。

checkStorePriceTypeConfig遍历自营店铺与priceType字典，只补全层级表缺项；若ERP配置已有level则沿用，仅无ERP配置时默认3，不重置已有全层级记录。

ERP客户价格类型接收接口支持 BRANCHID为空或不区分大小写ZDA时，展开默认仓库Mapper返回的所有branch，按缓存映射店铺；其他branch要求STORE_ID，否则跳过。每200条upsert item_erp_cust_price_type，DELETEFLAG写is_delete；删除接口按erp_pk集合逻辑删除，不限定branch/store。本文核验Java接收端；DataX运行投递、物理唯一约束未验证。

## 适用范围

当前列明入口与当前源码；数据库、缓存、消息和下游投影的运行结果未验证。

## 必要结果

| 表面 | 必须成立的结果 |
|---|---|
| DB | 两配置表按source/level分支写入，真实提交未验证 |
| 比价通知 | 有比较价配置时afterCommit调用发送入口 |
| 完整性补齐 | 沿用ERP已有层级，否则3，仅补缺项 |
| 接收同步 | 空/ZDA展开；单分支无STORE_ID跳过；200条批次 |

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/pricestrategy/service/PriceTypeApiImpl.java`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/pricestrategy/PriceTypeMapper.xml`
- `item2/jzt-item-cc/jzt-item-infra/src/main/java/com/jzt/zhcai/item/pricestrategy/entity/PriceTypeDO.java`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/pricestrategy/ItemErpCustPriceTypeMapper.xml`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/store/ItemDefaultWarehouseMapper.xml`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemStorePriceApiImpl.java#ItemStorePriceApiImpl#comparisonPriceInit`
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/common/schedule/controller/ScheduleController.java#ScheduleController#syncErpCustPriceType`
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/common/schedule/controller/ScheduleController.java#ScheduleController#syncDeleteErpCustPriceType`
- `item2/jzt-item-web/jzt-item-app/src/main/java/com/jzt/zhcai/item/pricestrategy/service/PriceTypeService.java`
- `item2/jzt-item-web/jzt-item-infras/src/main/java/com/jzt/zhcai/item/pricestrategy/remote/PriceTypeDubboApiClient.java`

## 验证案例

上述必要结果是源码推导的验证预期；验证矩阵见 `../verification/lifecycle-cases.md`，未执行。

## 异常与补偿

写入异常转失败可能部分提交；Web不检查失败Response；未证实调度或补偿保证。

## 当前代码风险

savePriceType的写入catch返回失败而不重新抛出/标记rollback，可能提交部分修改；DataX接收分批无整体事务，删除只按erp_pk影响多个展开分支。Web丢弃下游Response再返回成功，不能将HTTP成功等同写入完整。

## 来源与冲突

- 当前代码为本轮事实来源；业务人员口径未提供，不将未经确认的业务意图写成已满足要求。
- 文档旧描述不符处按当前实现修正；运行行为未验证。

## 维护信息

- 审校者：Codex；核验日期：2026-09-19；依据：当前源码。
- 责任 Owner / Reviewer：待指定；本轮审校者不替代维护责任人。
