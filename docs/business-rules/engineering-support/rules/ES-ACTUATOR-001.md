# ES-ACTUATOR-001 Actuator 本地依赖与指标配置边界

## 状态

有效（声明源码范围）。最后核验：2026-09-19。运行效果未验证。

## 规则

Consumer build.gradle 声明 Spring Boot Actuator 2.3.12.RELEASE、Micrometer Prometheus 1.5.14 和内部 wotu-actuator。这说明项目选择了这些依赖，不能证明实际端点已暴露或抓取成功。

CC 与 front-server 的 application-local.yml **确有** wotu.actuator.metrics.dubbo.thread-pool.enabled=true，本地文件不是缺失此项。但实际环境是否加载 local 配置及远程覆盖值需另验。CC bootstrap 中 consul.enabled=false，虽下方声明 health-check-critical-timeout=30s，也不能说健康检查已启用；Consumer 对应 Consul 段落为注释。

## 适用范围

仅声明文件中的依赖/本地配置。端点路径、鉴权、Prometheus 抓取、Dubbo 指标实际注册和线上 Consul 状态均未验证。

## 必要结果

| 表面 | 必须成立的结果 |
|---|---|
| 源码声明 | 仅按上文文件/方法确认配置和处理分支；部署有效配置与运行结果独立核验 |

## 代码证据

- `jzt-item-consumer/build.gradle`
- `item2/jzt-item-cc/jzt-item-server/src/main/resources/application-local.yml`
- `item-front/item-front-server/item-front-service/src/main/resources/application-local.yml`
- `item2/jzt-item-cc/jzt-item-server/src/main/resources/bootstrap.yml`
- `jzt-item-consumer/src/main/resources/bootstrap.yml`

## 验证案例

逐项检查上文配置值与分支；对实际环境检查配置来源、成功路径、失败传播和并发边界。本轮只读源码，未启动服务、未压测、未访问外部系统。

## 异常与补偿

缺依赖/配置与运行失败不是同一结论；不能承诺指标采集故障绝不影响业务或自动恢复。

## 当前代码风险

仅声明文件中的依赖/本地配置。端点路径、鉴权、Prometheus 抓取、Dubbo 指标实际注册和线上 Consul 状态均未验证。

## 来源与冲突

GitNexus 定位与当前源码复核；历史全库/运行保证已收窄。业务口径与需求未提供，旧记录保留于 review.json history。

## 维护信息

- 最后核验：2026-09-19
- 关联规则：无
- 关联需求：无
