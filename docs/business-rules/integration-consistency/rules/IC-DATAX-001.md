# IC-DATAX-001 FDG库存双通道配置、SCN字段保护与Service样例

## 状态

有效（当前源码/配置范围）。最后核验：2026-09-19。运行行为未验证。

## 规则

ERP realtime的FDG库存主schema配置7个Hermes来源与JDBC cron=1 */8 * * * * *，均通过Repo回查数据后JDBC写入；另一个新增商品schema监听OPENDB.JZZC_STORE_ITEM的INSERT/UPDATE、忽略DELETE，以ITEM_STORE_ID和ITEM_RATIO为care字段。此结论限该配置，不泛化全部仓库或initdata。

merchandiseStorageRepo的增量/全量查询将负预分配量按0处理，从invbalqty扣预分配、不可用量、预占、保留量；ITEM_RATIO>0时除比例并floor到5位，否则不换算。SCN取查询时v$database.current_scn。MySQL ON DUPLICATE KEY UPDATE只在现有scn_version<=入站SCN时更新storage_number/update_time/scn_version；同SCN允许覆盖，旧SCN保留这三项，不是抛异常拒绝整条消息。目标唯一键、null SCN和真实并发行为需实际表结构/运行验证。

药九九node-item-product导入商品级价格Redis schema；该schema配置JDBC定时+Hermes，并以Service加载。对应DataSource映射到/job/jzt/item/merchandiseLevel/toRedis，ScheduleController委托PriceSyncToRedisService，根据布尔值返回成功/失败。这是另一条HTTP链路，FDG库存样例直接写DB，不经过此HTTP。节点imports和enable只表明配置意图，不能证明线上已加载或在8分钟内收敛。

## 适用范围

只读生产目录中的两个样例及其Repo/数据源/节点入口；未连接数据库、MQ或服务，未验证生产投递、延迟、SCN物理键或任何回滚。

## 必要结果

按本卡入口、条件、顺序与异常路径处理；声明发送、配置、任务入口与外围交付分别验证。

## 代码证据

- `datax-item-erp/product/jzzc-prod-ali/realtime/DataSource-public-product.yml`
- `datax-item-erp/product/jzzc-prod-ali/realtime/item/storage/merchandiseStorageWarehouseSchemaFDG.yml`
- `datax-item-yjj/product/jzzc-prod-ali/realtime/item/node-item-product.yml`
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/common/schedule/controller/ScheduleController.java`
- `datax-item-erp/product/jzzc-prod-ali/realtime/item/storage/merchandiseStorageRepo.yml`
- `datax-item-yjj/product/jzzc-prod-ali/realtime/item/price/merchandiseLevelPrice/SyncMerchandiseLevelPriceToRedisSchema.yml`
- `datax-item-yjj/product/jzzc-prod-ali/realtime/DataSource-public-product.yml`

## 验证案例

见 [生命周期验证矩阵](../verification/lifecycle-cases.md)。本轮源码/配置审校，未执行业务测试或中间件操作。

## 异常与补偿

cron间隔不是执行完成时限，Hermes延迟不保证8分钟兜底；样例无20000页约束证据。HTTP失败后的框架重试、配置pause_other字符串含义和实际清队列行为需引擎/运行核验。

## 当前代码风险

cron间隔不是执行完成时限，Hermes延迟不保证8分钟兜底；样例无20000页约束证据。HTTP失败后的框架重试、配置pause_other字符串含义和实际清队列行为需引擎/运行核验。

## 来源与冲突

GitNexus导航与当前源码/配置；历史全局一致性与运行承诺已纠正。保留原证据和审校历史，未提供外围运行/业务人员口径。

## 维护信息

- 最后核验：2026-09-19
- 关联规则：无
- 关联需求：无
