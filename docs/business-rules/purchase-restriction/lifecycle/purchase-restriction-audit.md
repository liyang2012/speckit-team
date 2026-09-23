# 限购审核流程

2026-09-19源码核验，配置实际值和运行未验证。依据PR-AUDIT-001、PR-CUST-001、PR-SYNC-001、PR-THIRD-001。

## 入口与处理过程

| 入口 | 前置检查 | 实际审核分流 | 后续 |
|---|---|---|---|
| 普通/add，仅三方 | isUnderReview | addExamine当前不查配置、不建待审 | 日志Kafka→步长→新明细 |
| 普通/addItemRestrict | 独立Web链待审查询 | CC updateRestrict查类型3/isNeedAudit/application_scope | 命中待审，否则旧addItemRestrict |
| 三方/addItemRestrict | 独立三方Web链待审查询 | 同一CC updateRestrict | 不是另一套CC审核状态机 |
| 新明细/item/restrictRecord | 输入/商品/数量/重复校验 | 无审核和待审分支 | DB提交后有ES日志和各投影消息 |

isUnderReview为count查询，没有锁；不能保证并发互斥。审核通过先改审核状态，再由controlSalesChange读本次qo.afterInfo调用旧addItemRestrict。审核拒绝不调用该旧写入；审核成功也不保证新明细模型已同步。

声明事务覆盖相应本地DB；代理生效及失败回滚需独立运行验证。addExamine组装日志时可能先改三方包装，日志Kafka又早于DB完成，发送不等待结果；后续数据库失败不能撤回已经发出的日志。fill/batchAdd业务失败Response亦未完整检查，不能等同抛异常回滚。

旧单笔客户关系差集依赖before输入，批量保留旧集合风险及活动品三方先删关系问题见PR-CUST-001。新明细afterCommit日志不在DB日志表事务内；外部结果和消息投影完成见PR-SYNC-001。

配置表item_change_audit_cfg的实际内容未读，Owner/Reviewer待指定。当前入口差异先按事实记录；是否统一审核控制属于业务意图，须负责人确认，不改业务源码。

## 完成条件

文档治理要求规则与当前源码、四维审校、Gap及验证矩阵一致；运行完成需按入口回查DB/日志/订单Redis/ES和必要活动品与各runtime实例，本轮未执行。

## 失败与补偿

本地事务失败、afterCommit发送中断、异步异常、广播漏实例和外部响应失败分别记录，按对应商品/消息/实例补偿；接口成功不足以确认收敛。具体边界见PR-SYNC-001。

## 关联规则

- [PR-AUDIT-001](../rules/PR-AUDIT-001.md)
- [PR-CUST-001](../rules/PR-CUST-001.md)
- [PR-SYNC-001](../rules/PR-SYNC-001.md)
- [PR-THIRD-001](../rules/PR-THIRD-001.md)

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/change/service/ItemChangeAuditApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/change/service/ItemChangeAuditCfgApiImpl.java#ItemChangeAuditCfgApiImpl#isExamine`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/change/service/ItemChangeLogApiImpl.java#ItemChangeLogApiImpl#putChangeLogToES`
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/config/enums/ChangeAuditCfgEnum.java`
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemRestrictController.java`
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/third/store/controller/ItemThirdRestrictController.java`
- `item2/jzt-item-web/jzt-item-app/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictService.java#ItemRestrictService#addExamine`
- `item2/jzt-item-web/jzt-item-app/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictService.java#ItemRestrictService#updateRestrict`
- `item2/jzt-item-web/jzt-item-app/src/main/java/com/jzt/zhcai/item/third/store/service/ItemThirdRestrictService.java#ItemThirdRestrictService#updateRestrict`
- `item2/jzt-item-web/jzt-item-infras/src/main/java/com/jzt/zhcai/item/store/remote/ItemRestrictDubboApiClient.java#ItemRestrictDubboApiClient#addExamine`
- `item2/jzt-item-web/jzt-item-infras/src/main/java/com/jzt/zhcai/item/store/remote/ItemRestrictDubboApiClient.java#ItemRestrictDubboApiClient#updateRestrict`
- `item2/jzt-item-web/jzt-item-infras/src/main/java/com/jzt/zhcai/item/third/store/remote/ItemThirdRestrictDubboApiClient.java#ItemThirdRestrictDubboApiClient#updateRestrict`
- `item2/jzt-item-web/jzt-item-infras/src/main/java/com/jzt/zhcai/item/third/change/remote/ItemThirdChangeAuditDubboApiClient.java#ItemThirdChangeAuditDubboApiClient#isUnderReview`
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemRestrictRecordController.java`
- `item2/jzt-item-web/jzt-item-app/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictRecordService.java#ItemRestrictRecordService#batchAddRestrictRecord`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictRecordApiImpl.java#ItemRestrictRecordApiImpl#batchAddRestrictRecord`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictCustApiImpl.java`
- `item2/jzt-item-cc/jzt-item-infra/src/main/java/com/jzt/zhcai/item/store/entity/ItemRestrictCustDO.java`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/store/ItemRestrictCustMapper.xml`
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemRestrictController.java#ItemRestrictController#batchUpdateItemRestrictAll`
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/base/constant/RedisKeyConstants.java`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/store/ItemRestrictRecordMapper.xml`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/SyncRestrictToEsListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/SaveItemRestrictCustRelationListener.java`
- `jzt-item-consumer/src/main/resources/mapper/store/ItemRestrictRecordMapper.xml`
- `jzt-item-consumer/src/main/resources/mapper/store/ItemRestrictCustMapper.xml`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/service/impl/ItemStoreInfoActiveMinApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/restrict/ItemRestrictRecordMatcher.java#ItemRestrictRecordMatcher#matchesTotalRelation`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/restrict/runtime/ItemRestrictRecordMatcher.java#ItemRestrictRecordMatcher#matchesTotalRelation`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/store/service/impl/ItemStoreInfoServiceImpl.java#ItemStoreInfoServiceImpl#initRestrictInfo`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictRecordApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemStoreInfoApiImpl.java#ItemStoreInfoApiImpl#syncRestrictIdToEs`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemStoreInfoApiImpl.java#ItemStoreInfoApiImpl#syncRestrictIdToEsByItemStoreId`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/SyncTaskApiImpl.java#SyncTaskApiImpl#syncRestrictToEs`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictApiImpl.java#ItemRestrictApiImpl#initHasRestricted`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/store/ItemRestrictMapper.xml`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/ratio/service/ItemRatioApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/ratio/service/ItemRatioService.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/core/HasRestrictedListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/ItemRatioSyncErpRestrictRecordListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/store/service/ItemRestrictApiImpl.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/store/service/ItemRestrictRecordRuntimeRefreshService.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/producer/ItemRestrictRecordRuntimeRefreshRocketService.java`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/restrict/runtime/RestrictRecordRuntime.java`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/restrict/runtime/RestrictRecordRuntimeBuilder.java`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/common/rocketmq/consumer/ItemRestrictRecordRuntimeRefreshListener.java`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/common/rocketmq/consumer/ItemRestrictRecordRuntimeIncrementRefreshListener.java`
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemRestrictController.java#ItemRestrictController#addItemRestrict`
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/vo/ItemThirdLimitNumberExcelRes.java`
- `item2/jzt-item-web/jzt-item-app/src/main/java/com/jzt/zhcai/item/third/store/service/ItemThirdRestrictService.java`
- `item2/jzt-item-web/jzt-item-app/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictRecordService.java#ItemRestrictRecordService#dataXBatchAddRestrict`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictApiImpl.java#ItemRestrictApiImpl#updateItemRatio`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictRecordApiImpl.java#ItemRestrictRecordApiImpl#erpBatchAddRestrictRecord`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictRecordApiImpl.java#ItemRestrictRecordApiImpl#erpBatchAddTotalRestrictRecord`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictRecordApiImpl.java#ItemRestrictRecordApiImpl#getThirdRecordInfoByItemStoreId`
