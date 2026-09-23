# ES-SENTINEL-001 Sentinel 依赖声明与独立访问频控

## 状态

有效（声明源码范围）。最后核验：2026-09-19。运行效果未验证。

## 规则

Consumer 与 Web build.gradle 声明内部 spring-cloud-starter-jzt-sentinel、sentinel-datasource-nacos、sentinel-dubbo-adapter。Consumer bootstrap 引用 Nacos 共享配置，但没有在该文件给出 Sentinel 资源规则、持久化内容或阈值，不能认定所有 Dubbo 调用已受保护。

front-web PcRateLimitServiceImpl 与 AppRateLimitServiceImpl 是独立 Redis/Redisson 频控实现：先读受限标记、再每日计数、再每分钟 RRateLimiter.tryAcquire。分钟频率从 AliCaptchaNacosConfig 读取；未获许可写状态2，日计数 >= 阈值写状态1。两个入口 catch Exception 后记录并返回 null。

## 适用范围

仅依赖选择及上述频控方法；内部 starter 自动配置、Nacos 内容、资源生效和熔断降级未验证。具体前台规则见 FQ-RATE-001。

## 必要结果

| 表面 | 必须成立的结果 |
|---|---|
| 源码声明 | 仅按上文文件/方法确认配置和处理分支；部署有效配置与运行结果独立核验 |

## 代码证据

- `jzt-item-consumer/build.gradle`
- `item2/jzt-item-web/build.gradle`
- `item-front/item-front-web/src/main/java/com/jzt/zhcai/item/front/store/service/impl/PcRateLimitServiceImpl.java`
- `item-front/item-front-web/src/main/java/com/jzt/zhcai/item/front/store/service/impl/AppRateLimitServiceImpl.java`
- `jzt-item-consumer/src/main/resources/bootstrap.yml`

## 验证案例

逐项检查上文配置值与分支；对实际环境检查配置来源、成功路径、失败传播和并发边界。本轮只读源码，未启动服务、未压测、未访问外部系统。

## 异常与补偿

前台检查失败在本方法返回 null；不能写成 Redis 异常总是向外抛或由 Dubbo 自动业务降级。Sentinel 异常路径需实际框架规则。

## 当前代码风险

仅依赖选择及上述频控方法；内部 starter 自动配置、Nacos 内容、资源生效和熔断降级未验证。具体前台规则见 FQ-RATE-001。

## 来源与冲突

GitNexus 定位与当前源码复核；历史全库/运行保证已收窄。业务口径与需求未提供，旧记录保留于 review.json history。

## 维护信息

- 最后核验：2026-09-19
- 关联规则：无
- 关联需求：无
