# ES-REDISLOCK-001 Redisson 配置与两处锁调用边界

## 状态

有效（声明源码范围）。最后核验：2026-09-19。运行效果未验证。

## 规则

声明的 Consumer、Web、CC、front-server 四份 RedissonConfig 均从 RedisConfigProperties.cluster.nodes 加 redis:// 前缀构建 cluster servers，并设置 lockWatchdogTimeout=30000ms。此证据不包含第五仓配置，不外推全库所有锁。

CC allTakeDown 以员工 ID 构造一键下架锁，调用 tryLock(2,300,SECONDS)；RedisConsumerSave.saveRedis 以商品 ID 构造锁，调用 tryLock(3,3,SECONDS)，持锁后读旧缓存、按存在性创建/合并。后者锁获取失败明确抛 ItemException，不是仅跳过；InterruptedException 记录后重抛，finally 检查 isLocked 与 isHeldByCurrentThread 后解锁。

这些是声明了等待/租期的具体样例；锁存在不证明跨 DB/ES/Redis 原子一致。续期与租期实现要结合部署的 Redisson 版本验证。

## 适用范围

仅上述配置和两个调用样例；不再声明所有调用均 tryLock、所有 finally 都检查持有者、全库 leaseTime 最大为300秒或 Redis 故障统一降级。

## 必要结果

| 表面 | 必须成立的结果 |
|---|---|
| 源码声明 | 仅按上文文件/方法确认配置和处理分支；部署有效配置与运行结果独立核验 |

## 代码证据

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/config/redisson/RedissonConfig.java`
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/common/config/redisson/RedissonConfig.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/config/redisson/RedissonConfig.java`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/config/redisson/RedissonConfig.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemStoreInfoApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/common/kafka/consumer/RedisConsumerSave.java`

## 验证案例

逐项检查上文配置值与分支；对实际环境检查配置来源、成功路径、失败传播和并发边界。本轮只读源码，未启动服务、未压测、未访问外部系统。

## 异常与补偿

RedisConsumerSave 获锁失败抛业务异常，中断重抛；其他入口需各自核对，租期超过处理时间的并发安全需运行测试。

## 当前代码风险

仅上述配置和两个调用样例；不再声明所有调用均 tryLock、所有 finally 都检查持有者、全库 leaseTime 最大为300秒或 Redis 故障统一降级。

## 来源与冲突

GitNexus 定位与当前源码复核；历史全库/运行保证已收窄。业务口径与需求未提供，旧记录保留于 review.json history。

## 维护信息

- 最后核验：2026-09-19
- 关联规则：无
- 关联需求：无
