# FQ-ACTIVE-001 活动标签填充、条件售罄与通知边界

## 状态

有效（当前源码范围）。最后核验：2026-09-19。运行行为未验证。

## 规则

StoreServiceImpl.fillActiveInfoDetailList 构造客户/商品/库存条件并设置 paramSource。MarketFacade 的统一详情方法对6路由诊所、7路由网店，其他值走详情接口；失败或空结果返回空/已累积的映射。独立 itemActivityLabel 每批60个商品，重复ID取后值。

售罄处理仅适用于 isDuplicate=1、activeType非空且当前effectiveStatus=ACTIVE：未返回活动、活动类型不匹配，或第一个匹配活动的最小购买量大于库存时，将库存置0、状态STORAGE_OVER、storageStrategy清空并continue。不能推广为普通品都售罄；continue分支不执行尾部活动价毛利率重算。移除库存不足活动标签的过滤调用已注释，不能声明标签必被移除。

ScheduleController.attentionPriceNotify 是HTTP调度入口。它分页按客户查询关注记录、价格与商品信息，降价时尝试发送通知后更新发送标记。sendNotify 捕获异常，因此标记更新不证明短信已送达。

## 适用范围

只覆盖声明方法的本地组装与发送尝试；营销数据、短信交付和调度重试未验证。

## 必要结果

| 表面 | 必须成立的结果 |
|---|---|
| 当前入口 | 按本卡分支条件组装/返回，不将局部成功或配置存在当作全链路保证 |

## 代码证据

- `item-front/item-front-web/src/main/java/com/jzt/zhcai/item/front/store/service/impl/StoreServiceImpl.java`
- `item-front/item-front-web/src/main/java/com/jzt/zhcai/item/front/facade/MarketFacade.java`
- `item-front/item-front-web/src/main/java/com/jzt/zhcai/item/front/common/schedule/controller/ScheduleController.java`

## 验证案例

按本卡的正常分支、空值、条件临界值、远程异常与并发重入分别观察返回值和状态；明确区分空结果与异常。本轮只做源码审校，未执行业务测试。

## 异常与补偿

活动入口和Facade捕获异常，返回可能已经部分修改的数据；空活动映射会使符合条件活动品售罄。通知发送吞错，不能承诺下次自动补偿。

## 当前代码风险

活动入口和Facade捕获异常，返回可能已经部分修改的数据；空活动映射会使符合条件活动品售罄。通知发送吞错，不能承诺下次自动补偿。

## 来源与冲突

GitNexus定位（接口分派为lower-bound时继续读源码）与上述当前源码；历史外推已纠正，原审校历史保留。业务口径与需求未提供。

## 维护信息

- 最后核验：2026-09-19
- 关联规则：无
- 关联需求：无
