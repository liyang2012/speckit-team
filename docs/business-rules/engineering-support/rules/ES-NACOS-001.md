# ES-NACOS-001 Nacos 本地配置声明与刷新使用样例

## 状态

有效（声明源码范围）。最后核验：2026-09-19。运行效果未验证。

## 规则

声明的 Consumer、Web、CC 三份 bootstrap 均配置 Nacos config，shared-configs 包含 infrastructure.yml 和 wotu-framework.yml，并对两项设置 refresh=false。该事实仅说明这三份配置的声明，不证明整个仓库远程配置内容或所有五个服务的实际有效值。

Consumer NacosConfig 标有 @RefreshScope，当前活动 @Value 包括 reloadCustJspLicenseRefVersionFlag:true、initHasRestricted:false、thirdStorageUpgradeFlag:true、hysSaleTopic/hysKafkaServers 与 queryRedisStorePriceVersionFlag:true。CC ItemStoreInfoEsApiImpl 标有 @RefreshScope 与 @DubboService，读取 ES 索引等属性。注解表明使用刷新机制，不能从注解数量推断每个来源都能刷新或实际代理行为无损。

## 适用范围

共享配置的内部内容、客户端缓存/启动容错、网络区域、动态刷新成功和 Dubbo 重建影响均需实际配置或框架/运行证据；不再宣称 Nacos 断连必然启动失败且无缓存。

## 必要结果

| 表面 | 必须成立的结果 |
|---|---|
| 源码声明 | 仅按上文文件/方法确认配置和处理分支；部署有效配置与运行结果独立核验 |

## 代码证据

- `jzt-item-consumer/src/main/resources/bootstrap.yml`
- `item2/jzt-item-web/jzt-item-api/src/main/resources/bootstrap.yml`
- `item2/jzt-item-cc/jzt-item-server/src/main/resources/bootstrap.yml`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/config/nacos/NacosConfig.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemStoreInfoEsApiImpl.java`

## 验证案例

逐项检查上文配置值与分支；对实际环境检查配置来源、成功路径、失败传播和并发边界。本轮只读源码，未启动服务、未压测、未访问外部系统。

## 异常与补偿

本地声明没有建立统一 Nacos 断连处理与补偿协议；保留待验证，不把缺少显式 fallback 视为客户端没有缓存。

## 当前代码风险

共享配置的内部内容、客户端缓存/启动容错、网络区域、动态刷新成功和 Dubbo 重建影响均需实际配置或框架/运行证据；不再宣称 Nacos 断连必然启动失败且无缓存。

## 来源与冲突

GitNexus 定位与当前源码复核；历史全库/运行保证已收窄。业务口径与需求未提供，旧记录保留于 review.json history。

## 维护信息

- 最后核验：2026-09-19
- 关联规则：无
- 关联需求：无
