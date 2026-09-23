# IC-DZSY-001 电子首营按入口分流与双向回传边界

## 状态

有效（当前源码/配置范围）。最后核验：2026-09-19。运行行为未验证。

## 规则

ItemSalesApplyApiImpl.saleApplyToDZSY组装申请证照：authType=0/1走ApplyLicenseToSYRocketService，authType=2调用同步服务并返回其成功数据或失败，其他值可直接返回成功。它与SalesApplyToSYListener是不同入口，不能把两个不同topic消费者串成同一顺序。后者取token后sendBaseNoToSY，返回false仅记录，不触发其异常重试。

DzsyFacade按supplierId/storeId在Redis查询token，未命中再取凭证/调用获取token，非空token写30分钟TTL；这不是后台定时刷新。按storeId入口捕获异常返回null，supplierId入口没有相同catch。

ItemLicenseToSYListener查远端商品、保留已有非空基础属性、更新证照，再按返回值取签章/证照并设置本地证照状态；finally仍执行本地更新，正常消费不代表完整证照都成功。UpdateLicenseToDzsyListener在token非空时查/建/更新产品，authType=0调用老签章，其余走腾讯签章，满足ID条件再更新关联及发送效期任务；无token可不进入处理体。

回传分入口：JzzcLicenseValidityListener解析后委托效期服务（MAX=4，ORDERLY）；SalesApplyRejectedFromDzsyListener委托驳回服务（MAX=16）；RegistrationFromSYHandler空事件ACCEPT，正常委托注册证消费，RuntimeException返回RETRY。旧InspectReportHandler的@Component与旧工厂均已注释，不能当作当前盖章消费者。现有core ItemLicenseFilePathTXListener（MAX=4）解析报告、校验requestKey/首个文件，再按requestSourceKey路由证照/检验报告；无指定来源时直接更新报告签章字段。

## 适用范围

只声明本地入口、调用和返回分支；外围电子首营系统收妥、签章完成、所有本地投影一致需另取证。

## 必要结果

按本卡入口、条件、顺序与异常路径处理；声明发送、配置、任务入口与外围交付分别验证。

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/salesapply/service/ItemSalesApplyApiImpl.java`
- `item-front/item-front-web/src/main/java/com/jzt/zhcai/item/front/facade/DzsyFacade.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/JzzcLicenseValidityListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/core/SalesApplyRejectedFromDzsyListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/ItemLicenseToSYListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/mq/handler/InspectReportHandler.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/mq/handler/RegistrationFromSYHandler.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/SalesApplyToSYListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/UpdateLicenseToDzsyListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/core/ItemLicenseFilePathTXListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/mq/config/RabbitmqConfiguration.java`

## 验证案例

见 [生命周期验证矩阵](../verification/lifecycle-cases.md)。本轮源码/配置审校，未执行业务测试或中间件操作。

## 异常与补偿

SalesApplyToSY MAX=3，UpdateLicenseToDzsy与ItemLicenseToSY MAX=16；异常达到精确阈值告警并返回，其余重抛。false、空token、空回传可正常返回，无全局重试/补偿保证。

## 当前代码风险

SalesApplyToSY MAX=3，UpdateLicenseToDzsy与ItemLicenseToSY MAX=16；异常达到精确阈值告警并返回，其余重抛。false、空token、空回传可正常返回，无全局重试/补偿保证。

## 来源与冲突

GitNexus导航与当前源码/配置；历史全局一致性与运行承诺已纠正。保留原证据和审校历史，未提供外围运行/业务人员口径。

## 维护信息

- 最后核验：2026-09-19
- 关联规则：无
- 关联需求：无
