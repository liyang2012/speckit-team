# FQ-CLASSIFY-001 销售分类与品牌树的不同查询路径

## 状态

有效（当前源码范围）。最后核验：2026-09-19。运行行为未验证。

## 规则

front ItemSaleClassifyServiceImpl.selectSaleClassifyList 从DB查询：无名称时按classifySort升序，根为parentId为空或父ID不在当前结果集，递归通过已访问集合减少重复；不能把任意脏数据的树完整性视为已保证。

querySaleClassifyList 首先检查ES8开关，开启则走ES8 reader，跳过旧缓存路径。旧ES路径在未指定分类ID时使用平台内存（platFormFlag开启）或Redis；过滤is_show=true/is_delete=false、平台/店铺类型，店铺要求storeId并限制level1/2，按classify_sort升序。店铺查询结果空时保留分类ID转查平台；不是异常后转DB。isStoreClassifyByStoreId旧路径只有true缓存可直接返回，false不在此处写入，仍会查询。

CC SaleClassifyEsApiImpl也分ES7/ES8路径；ES7失败返回failure，与front抛异常不同。BrandApiImpl.queryBrandTree查询启用品牌，buildBrandTree按parentBrandNo将直接子品牌挂到根，并非复用销售分类递归、排序或缓存策略。

## 适用范围

限于声明的分类/品牌方法；平台内存刷新周期在另一个服务，当前证据不证明固定12小时刷新或Redis异常统一降级。

## 必要结果

| 表面 | 必须成立的结果 |
|---|---|
| 当前入口 | 按本卡分支条件组装/返回，不将局部成功或配置存在当作全链路保证 |

## 代码证据

- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/saleclassify/service/impl/ItemSaleClassifyServiceImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/brand/sercive/BrandApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/saleclassify/service/SaleClassifyEsApiImpl.java`

## 验证案例

按本卡的正常分支、空值、条件临界值、远程异常与并发重入分别观察返回值和状态；明确区分空结果与异常。本轮只做源码审校，未执行业务测试。

## 异常与补偿

front ES查询捕获后重抛，CC ES7路径返回失败；ES失败不是店铺结果空，不会因此自动转DB。

## 当前代码风险

front ES查询捕获后重抛，CC ES7路径返回失败；ES失败不是店铺结果空，不会因此自动转DB。

## 来源与冲突

GitNexus定位（接口分派为lower-bound时继续读源码）与上述当前源码；历史外推已纠正，原审校历史保留。业务口径与需求未提供。

## 维护信息

- 最后核验：2026-09-19
- 关联规则：无
- 关联需求：无
