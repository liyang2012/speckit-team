# PRICE-022 核算成本价涨价监控

## 状态

有效。最后核验：2026-09-19（Codex 当前源码审校；未执行业务运行验收）。

## 规则

queryList每次覆盖请求的sendStartTime/sendEndTime为now往前7天到now，并非只在未传参时设置默认。Mapper按send_time、未删除及可选商品/店铺条件分页，id倒序；仅当请求changeType非空时过滤本级或上级变动类型。1为涨价、2降价、0不变，不能认为方法固定只查涨价。

对本页商品调用selectItemStorageMap，命中时填充本级、上级、上上级库存及文本。策略按storeId、商品集合与“start<=now<=end 或 strategyValidity=1”查询；没有客户身份命中判断。effectNumber是查到的策略记录数（含price为空），minSalePrice是其中非null原始price最小值；价格类型/成本加成策略未在这里计算成实际售价，无非null price时为null。

## 适用范围

当前列明入口与当前源码；数据库、缓存、消息和下游投影的运行结果未验证。

## 必要结果

| 表面 | 必须成立的结果 |
|---|---|
| 记录 | 固定最近7天；changeType请求条件决定涨跌过滤 |
| 库存 | 有返回条目时填充，缺失不伪造0 |
| 策略计数 | 时间/长期条件内记录数，不等于某客户实际命中数 |
| 最低价 | 非null原始price的最小值，不是重算挂网价 |

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/pricestrategy/service/ItemCostAccountPriceApiImpl.java`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/pricestrategy/ItemRealCostAccountPriceRecordMapper.xml`
- `item2/jzt-item-cc/jzt-item-infra/src/main/java/com/jzt/zhcai/item/pricestrategy/entity/ItemRealCostAccountPriceRecordDO.java`
- `item2/jzt-item-cc/jzt-item-infra/src/main/java/com/jzt/zhcai/item/pricestrategy/entity/ItemCustProdPriceStrategyDO.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/storage/service/ItemStorageApiImpl.java#ItemStorageApiImpl#selectItemStorageMap`

## 验证案例

上述必要结果是源码推导的验证预期；验证矩阵见 `../verification/lifecycle-cases.md`，未执行。

## 异常与补偿

无局部catch或空返回降级；依赖异常向外传播；无业务写补偿。

## 当前代码风险

页面字段名minSalePrice可能被误当实际最低挂网价；时间筛选会覆盖用户请求，缺少客户命中条件。外部BaseDO逻辑删除注入与实际SQL未运行验证，不宣称全量“有效策略”已证明。

## 来源与冲突

- 当前代码为本轮事实来源；业务人员口径未提供，不将未经确认的业务意图写成已满足要求。
- 文档旧描述不符处按当前实现修正；运行行为未验证。

## 维护信息

- 审校者：Codex；核验日期：2026-09-19；依据：当前源码。
- 责任 Owner / Reviewer：待指定；本轮审校者不替代维护责任人。
