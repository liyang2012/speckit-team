# PR-CHANNEL-001 限购各消费渠道与遗留合同边界

## 状态

有效。最后核验：2026-09-19（Codex 当前源码审校；未执行业务运行验收）。

## 规则

标准CC/front查询都已委派新明细逻辑，front可用runtime及DB回退；当前统一ItemRestrictDTO携带specialTotalRestrictList，没有旧CC版本路由或完整混合列表API。不同渠道并未统一消费所有额度。

购物中心Web旧findItemRestrict4ShoppingMall仍标Deprecated、校验商品ID/custId，Service→Dubbo client还调用旧合同并解引用rsp.getData；当前CC ItemRestrictApi接口和实现已找不到该方法。此为跨仓源码合同缺口，不能继续把历史“CC直接返回null”写成当前行为，也未验证部署依赖版本或实际错误。

批量采购matchingProducts将商品编码/订单号导入路由到importItemByItemStoreId，名称/自定义导入到importItemByName；后者且purchaseLimitLtQty=2时调用getCustCartNum。只有设置采购数量的商品参与，会员信息为空或限购响应不成功时直接返回不标失败。

getCustCartNum用客户类型、地区、ID和标签查限购，再查询当日/当月已购量；只比较dayCount/monthCount，已购数量非空且加本次数量>=上限则失败，不比较周、次数、单笔或特殊总量列表。订单查询异常返回null，调用方创建默认购买统计继续；不能将空响应解释为真实零购买或已完整限购。

## 适用范围

当前列明入口与当前源码；数据库、缓存、消息和下游投影的运行结果未验证。

## 必要结果

| 渠道/条件 | 当前结果 |
|---|---|
| 标准查询 | 返回适用聚合额度及特殊列表，非订单剩余额度 |
| 名称/自定义导入且开关2 | 校验日/月数量，等于上限也拒绝 |
| 编码/订单导入 | 未调用这段getCustCartNum |
| 会员缺失/限购失败 | 提前返回，未在此标限购失败 |
| 购物中心遗留端点 | 本地Web调用与CC当前合同不一致，部署行为未验证 |

## 代码证据

- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/restrict/service/impl/ItemRestrictServiceImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictApiImpl.java`
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/store/api/ItemRestrictApi.java`
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemRestrictController.java#ItemRestrictController#findItemRestrict4ShoppingMall`
- `item2/jzt-item-web/jzt-item-app/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictService.java#ItemRestrictService#findItemRestrict4ShoppingMall`
- `item2/jzt-item-web/jzt-item-infras/src/main/java/com/jzt/zhcai/item/store/remote/ItemRestrictDubboApiClient.java#ItemRestrictDubboApiClient#findItemRestrict4ShoppingMall`
- `item-front/item-front-web/src/main/java/com/jzt/zhcai/item/front/store/service/impl/BullProurementServiceImpl.java`
- `item-front/item-front-web/src/main/java/com/jzt/zhcai/item/front/facade/OrderFacade.java#OrderFacade#queryItemLimitV2`

## 验证案例

上述必要结果是源码推导的验证预期；验证矩阵见 `../verification/lifecycle-cases.md`，未执行。

## 异常与补偿

会员缺失/失败Response提前return；OrderFacade异常null触发默认统计，非安全拒绝；遗留合同实际失败类型待部署验证。

## 当前代码风险

采购只检查两数量且特殊总量未消费；会员/限购/订单依赖失败可能放行。Web空响应日志和getData可空指针。旧购物中心跨仓合同需核对依赖版本，不能从本轮静态审查宣称编译或部署已成功。

## 来源与冲突

- 当前代码为本轮事实来源；业务人员口径未提供，不将未经确认的业务意图写成已满足要求。
- 文档旧描述不符处按当前实现修正；运行行为未验证。

## 维护信息

- 审校者：Codex；核验日期：2026-09-19；依据：当前源码。
- 责任 Owner / Reviewer：待指定；本轮审校者不替代维护责任人。
