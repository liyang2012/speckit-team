# FQ-PRICE-001 毛利率格式与价格路由边界

## 状态

有效（当前源码范围）。最后核验：2026-09-19。运行行为未验证。

## 规则

StoreServiceImpl.getGrossProfitInfoDetail先检查retailPrice为空或<=0则返回“-”。activeImmediatePrice只要非null就优先（没有>0门禁），若它>=retailPrice则返回“-”，否则计算；仅活动价为空才使用salePrice，后者为空或>=retailPrice也返回“-”。

计算为(retail-effective)/retail先除到4位HALF_UP，再乘100，stripTrailingZeros后toPlainString加%。100/80显示20%，不是固定20.0000%；活动价为0会显示100%，负值可能显示超过100%。存在活动价时不会先用原salePrice>=retail作否决。

聚合层按saleType、priceType和openPlatformCode择一调用价格服务。CC getSalePriceListV5样例先处理活动品原品映射，汇总查询条件、加载/合并策略、过滤排序、计算策略价、调用底价匹配，再在公司类型和地区具备时合营环形加价，最后恢复活动品映射。本卡不重复价格能力的完整公式与优先级事实。

## 适用范围

展示函数与声明的路由/V5编排；具体价格策略/底价公式见price能力，实时价格与外围接口交付未验证。

## 必要结果

| 表面 | 必须成立的结果 |
|---|---|
| 当前入口 | 按本卡分支条件组装/返回，不将局部成功或配置存在当作全链路保证 |

## 代码证据

- `item-front/item-front-web/src/main/java/com/jzt/zhcai/item/front/store/service/impl/StoreServiceImpl.java`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/store/service/impl/ItemStoreInfoMergeServerImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/pricestrategy/service/SalePriceDubboApiImpl.java`

## 验证案例

按本卡的正常分支、空值、条件临界值、远程异常与并发重入分别观察返回值和状态；明确区分空结果与异常。本轮只做源码审校，未执行业务测试。

## 异常与补偿

聚合价格异常传播而非自动切下一级；V5正常底价匹配不是catch后的异常兜底，不能承诺任何价格故障都返回基础价。

## 当前代码风险

聚合价格异常传播而非自动切下一级；V5正常底价匹配不是catch后的异常兜底，不能承诺任何价格故障都返回基础价。

## 来源与冲突

GitNexus定位（接口分派为lower-bound时继续读源码）与上述当前源码；历史外推已纠正，原审校历史保留。业务口径与需求未提供。

## 维护信息

- 最后核验：2026-09-19
- 关联规则：无
- 关联需求：无
