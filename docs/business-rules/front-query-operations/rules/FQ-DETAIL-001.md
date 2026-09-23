# FQ-DETAIL-001 详情聚合的同步前置、三路并行与失败传播

## 状态

有效（当前源码范围）。最后核验：2026-09-19。运行行为未验证。

## 规则

ItemStoreInfoMergeServerImpl.loadItemInfo先校验/装配参数、读取基础详情、获取客户店铺黑名单和迎检开关、初始化商品状态，之后建立三路 CompletableFuture.runAsync(RunnableWrapper.of(...))。黑名单命中把effectiveStatus设13并写effectiveMap，仍加入结果集合，不是过滤删除。

一路按开关加载库存与限购、处理库存不足、加载效期；二路按开关加载价格；三路加载图片并按开关补截单、在线支付、标签、分类、证照等。allOf(...).join()等待后返回，此处没有显式executor、orTimeout或get超时参数。价格是择一分支：saleType=2且有效priceType，随后saleType=3，随后openPlatformCode非空，最后标准路径，不能解释为失败逐级降价。

StoreServiceImpl.pcDetailInfo先查购物车/关注，再Dubbo详情，设置冷链提示和活动。虽然有匿名/默认公司设置状态11的判断，但前面已经解引用用户和response数据，不能保证null用户/空响应一定顺利到该分支。catch返回失败响应。

## 适用范围

本卡确认loadItemInfo和PC BFF方法；APP其他入口、下游方法内部超时和完整身份策略另验。

## 必要结果

| 表面 | 必须成立的结果 |
|---|---|
| 当前入口 | 按本卡分支条件组装/返回，不将局部成功或配置存在当作全链路保证 |

## 代码证据

- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/store/service/impl/ItemStoreInfoMergeServerImpl.java`
- `item-front/item-front-web/src/main/java/com/jzt/zhcai/item/front/store/service/impl/StoreServiceImpl.java`

## 验证案例

按本卡的正常分支、空值、条件临界值、远程异常与并发重入分别观察返回值和状态；明确区分空结果与异常。本轮只做源码审校，未执行业务测试。

## 异常与补偿

聚合catch包装为ItemException；价格特定路径捕获后重抛，不会自动切B2B。黑名单外调没有此方法内的默认放行catch，Future等待没有本地超时保证。

## 当前代码风险

聚合catch包装为ItemException；价格特定路径捕获后重抛，不会自动切B2B。黑名单外调没有此方法内的默认放行catch，Future等待没有本地超时保证。

## 来源与冲突

GitNexus定位（接口分派为lower-bound时继续读源码）与上述当前源码；历史外推已纠正，原审校历史保留。业务口径与需求未提供。

## 维护信息

- 最后核验：2026-09-19
- 关联规则：无
- 关联需求：无
