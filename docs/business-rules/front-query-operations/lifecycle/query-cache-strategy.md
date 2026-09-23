# 前台查询处理导航：query-cache-strategy

## 范围与入口

本页汇总当前六张规则的源码边界，PC BFF、聚合服务、缓存、分类、价格、活动与频控属于不同入口；不能串成统一成功保证。

## 处理阶段

1. PC BFF先加载购物车/关注、调用详情，再处理展示与活动；匿名对象/空响应不保证都能走到状态11分支。
2. loadItemInfo同步加载基础数据、黑名单和状态。黑名单命中设13仍留在集合；然后三路并行、join等待，无本地Future超时。
3. Redis读取受开关控制，基础键即可视为命中；剩余ID再查ES/带删除标记的备份；读取异常没有统一fallback。回写失败局部捕获。
4. 价格按渠道择一；展示毛利率先选非空活动价，除法到4位后乘100并去尾零。活动售罄仅适用当前可用且类型已知的活动品。
5. 分类查询先分ES8/旧路径；店铺空结果可查平台，异常不是转DB；品牌树为独立两层挂载。
6. PC/APP频控先标记、日计数再分钟许可；重置非原子，验证码服务异常后仍解锁的源码风险见FQ-RATE-001。

## 必要结果与失败边界

按规则逐入口观察数据与失败传播，不宣称全链路性能、跨系统一致、统一降级或任务最终交付。本輪未执行业务测试或连接中间件。

## 关联规则

`FQ-DETAIL-001`、`FQ-CACHE-001`、`FQ-PRICE-001`、`FQ-ACTIVE-001`、`FQ-CLASSIFY-001`、`FQ-RATE-001`

## 代码证据

- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/store/service/impl/ItemLimitSaleEsHandler.java`：V1/V2 路由入口
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/store/service/impl/ItemLimitSaleEsV2Handler.java`：Redis 两级缓存、主索引 `ids.values` 查询、备份索引兜底与回写
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/common/utils/EsFactory.java`：Jest 全局及单 route 连接池上限
- `item-front/item-front-web/src/main/java/com/jzt/zhcai/item/front/store/service/impl/PcRateLimitServiceImpl.java`：PC限流入口（65行）、滑块解锁（181行）
- `item-front/item-front-web/src/main/java/com/jzt/zhcai/item/front/store/service/impl/AppRateLimitServiceImpl.java`：APP限流实现
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/application/mq/config/RabbitmqConfiguration.java`：Fanout配置
