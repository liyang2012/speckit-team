# 限购生命周期

2026-09-19当前源码审校。以下为实际顺序和未验证观察点；历史9月9日至14日的阶段说明保留在治理基线，不能覆盖当前源代码。规则依据PR-QUOTA-001、PR-STEP-001、PR-CHANNEL-001、PR-SYNC-001、PR-CUST-001、PR-THIRD-001、PR-AUDIT-001。

## 入口与处理过程

普通/add仅接受三方，前置待审查询后进入addExamine；当前该方法直接发日志Kafka、写旧步长并填充/写新明细，没有审核配置分流。普通和三方/addItemRestrict分别经自己的Web服务/Client连接同一CC updateRestrict，在此才按配置待审或旧addItemRestrict。审核通过回调仍执行旧写入，不自动迁移至新明细。完整审核边界见purchase-restriction-audit.md。

新明细batchAdd事务内删旧插新并构造日志，非自营还删除普通维度type1/3历史明细；额度与范围全空只记清空日志。afterCommit按ES日志→活动品→HasRestricted→runtime发送，没有DB日志一起持久化的保证。逻辑删除无同样方法事务，先DB删除，再日志→runtime→活动品→Has。任一后置失败都可能留下DB与投影差异。

旧单笔关系删旧写新，差集只依据before与新列表；before缺失会漏记删除。旧批量关系不删未传客户，500条MQ分批REPLACE不能清除缺席成员。ES客户范围改读新明细type1，未过滤日期/维度；500阈值按行而非去重客户数。活动品常规同步先删关系，三方随后返回，不能说三方完全不受影响。

## ERP与导单系数

Web普通ERP入口接LS001/LS003正数量，role001客户/002区域类型/003类型；未知role跳过，注释005不代表实现。CC先删除匹配主键旧普通明细，再验证自营商品，orderCount除正系数向下取整。初始化标志只减少新增ID的runtime通知，删除ID及Has/活动品仍有消息。总量写入对日周月及时间段初次换算；旧事件严格小于才忽略，空/相等事件可覆盖，没有并发锁证明。

本地ratio批量入口先事务写系数/minUnit/startNum，之后日志与多系统消息；变化才触发Consumer重算ERP单笔/时间段数量。当前不重算日周月，先删后插无整体事务，周期漂移保持风险。三方Controller则调用外部open.itemratio，按外部返回更价库存，最后本地updateItemRatio仅写包装/起购和日志；不得将两条同名链汇聚。

## 客户查询与步长

CC直接V2，front走runtime或DB。客户普通明细与满足开关、关联的双空日期总量逐项七字段MIN（0有效）。有任一日期的总量进入specialTotalRestrictList；当前检查已有边界，单侧日期可能放行，反向完整区间/未来开始/过期结束排除。历史双日期必填要求不符合当前源码，保留意图确认项。

仅特殊命中也返回兼容DTO，计算视图可无普通记录；startNum/minUnit取旧表。包装算法大不可拆优先、中不可拆其次，再可拆单位；front最终加步长等于减步长，CC非空minUnit分支存在提前返回差异。CC商品先拷贝包装避免旧计算值污染，再查询及调用V3，失败/空结果保留原出参。front findStepInfo对非null DTO的null特殊列表直接new ArrayList仍可能异常。

购物中心旧CC合同已经删除，Web调用与解引用仍在，部署可用性待验证。批量采购名称/自定义模板路径进入getCustCartNum，编码/订单号路径绕过；开关2仅日/月数量且>=拒绝，订单异常返回空/默认统计可放过限制。不把标准查询当渠道验收。

## 投影与补偿

HasRestricted按DB当天过滤timeRangeCount非空且已到结束的明细，不检查开始日、客户、开关、关联；八项MIN后写旧表，发送订单六字段+timeRangeCountList、Kafka标记及限购ES重推。SyncRestrictToEs查不到旧表直接返回，不清ES旧字段。投影与客户实时查询不是同一门禁。

runtime全量2000/页且计数硬上限，过滤结束已过期明细，保留未来开始。公平构建锁和共享读写锁保护单一State发布。增量500ID回查当前态，移除缺失/无效，跳过已存在有效ID；旧bitmap残留由查询跳过及全量清理。未初始化抛错，应用前开关变更丢弃；广播漏实例不等于完成。

| 补偿入口 | 能做什么 | 限制 |
|---|---|---|
| 按商品ES重发 | 逐请求商品发消息 | 无记录不清旧ES，须回查 |
| 全量ES重发 | 异步500游标扫描 | 历史循环无固定页上限，异常吞掉 |
| CC initHasRestricted | 旧七项额度记录置1 | 不清0、不覆盖仅timeRangeCount |
| Consumer两has修复 | 最多1000×1000、重发Kafka | 不修DB、不发订单 |
| runtime全量/按商品增量Job | 广播重建/关联ID含已删回查 | 每实例验证，同ID更新需全量 |
| 旧表初始化明细 | 当前服务和XXL入口已注释 | 不可用 |
| 已删明细物理清理 | 500游标/计数页、更新时间条件 | 保留期待确认，失败只日志 |
| 总量到期 | 维度2、时间段非null、end<DB当天后逻辑删并通知 | 未限定ERP来源，后置消息无整体事务 |

矩阵中的DB/订单Redis/ES/实例结果均为待验证观察点。本轮只做源码与文档治理，不运行这些有外部副作用的操作。

## 完成条件

文档治理要求规则与当前源码、四维审校、Gap及验证矩阵一致；运行完成需按入口回查DB/日志/订单Redis/ES和必要活动品与各runtime实例，本轮未执行。

## 失败与补偿

本地事务失败、afterCommit发送中断、异步异常、广播漏实例和外部响应失败分别记录，按对应商品/消息/实例补偿；接口成功不足以确认收敛。具体边界见PR-SYNC-001。

## 关联规则

- [PR-QUOTA-001](../rules/PR-QUOTA-001.md)
- [PR-STEP-001](../rules/PR-STEP-001.md)
- [PR-CHANNEL-001](../rules/PR-CHANNEL-001.md)
- [PR-SYNC-001](../rules/PR-SYNC-001.md)
- [PR-CUST-001](../rules/PR-CUST-001.md)
- [PR-THIRD-001](../rules/PR-THIRD-001.md)
- [PR-AUDIT-001](../rules/PR-AUDIT-001.md)

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictApiImpl.java#ItemRestrictApiImpl#findRestrictByItemStoreIds`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictV2ApiService.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/restrict/RestrictRuleQueryResult.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/restrict/ItemRestrictRecordAggregator.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/restrict/ItemRestrictRecordMatcher.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/config/nacos/NacosConfig.java`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/store/ItemRestrictRecordMapper.xml`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/restrict/service/impl/ItemRestrictServiceImpl.java`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/restrict/service/impl/ItemRestrictServiceV2Impl.java`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/restrict/service/impl/ItemRestrictRecordRuntimeQueryServiceImpl.java`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/restrict/runtime/RestrictRuleQueryResult.java`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/restrict/runtime/ItemRestrictRecordMatcher.java`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/config/nacos/NacosConfig.java`
- `item-front/item-front-server/item-front-service/src/main/resources/mapper/restrict/ItemRestrictRecordMapper.xml`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/core/HasRestrictedListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/store/service/ItemRestrictApiImpl.java`
- `jzt-item-consumer/src/main/resources/mapper/store/ItemRestrictRecordMapper.xml`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictApiImpl.java#ItemRestrictApiImpl#findStepInfoV3`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemStoreInfoEsApiImpl.java#ItemStoreInfoEsApiImpl#initRestrictInfo`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/store/ItemRestrictMapper.xml`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/restrict/dubbo/ItemRestrictDubboImpl.java#ItemRestrictDubboImpl#findStepInfo`
- `item2/jzt-item-web/jzt-item-app/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictService.java#ItemRestrictService#checkMinUnitFailReason`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/SyncRestrictToEsListener.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictApiImpl.java`
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/store/api/ItemRestrictApi.java`
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemRestrictController.java#ItemRestrictController#findItemRestrict4ShoppingMall`
- `item2/jzt-item-web/jzt-item-app/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictService.java#ItemRestrictService#findItemRestrict4ShoppingMall`
- `item2/jzt-item-web/jzt-item-infras/src/main/java/com/jzt/zhcai/item/store/remote/ItemRestrictDubboApiClient.java#ItemRestrictDubboApiClient#findItemRestrict4ShoppingMall`
- `item-front/item-front-web/src/main/java/com/jzt/zhcai/item/front/store/service/impl/BullProurementServiceImpl.java`
- `item-front/item-front-web/src/main/java/com/jzt/zhcai/item/front/facade/OrderFacade.java#OrderFacade#queryItemLimitV2`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictRecordApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemStoreInfoApiImpl.java#ItemStoreInfoApiImpl#syncRestrictIdToEs`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemStoreInfoApiImpl.java#ItemStoreInfoApiImpl#syncRestrictIdToEsByItemStoreId`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/SyncTaskApiImpl.java#SyncTaskApiImpl#syncRestrictToEs`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictApiImpl.java#ItemRestrictApiImpl#initHasRestricted`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/ratio/service/ItemRatioApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/ratio/service/ItemRatioService.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/ItemRatioSyncErpRestrictRecordListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/store/service/ItemRestrictRecordRuntimeRefreshService.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/producer/ItemRestrictRecordRuntimeRefreshRocketService.java`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/restrict/runtime/RestrictRecordRuntime.java`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/restrict/runtime/RestrictRecordRuntimeBuilder.java`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/common/rocketmq/consumer/ItemRestrictRecordRuntimeRefreshListener.java`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/common/rocketmq/consumer/ItemRestrictRecordRuntimeIncrementRefreshListener.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictCustApiImpl.java`
- `item2/jzt-item-cc/jzt-item-infra/src/main/java/com/jzt/zhcai/item/store/entity/ItemRestrictCustDO.java`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/store/ItemRestrictCustMapper.xml`
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemRestrictController.java#ItemRestrictController#batchUpdateItemRestrictAll`
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/base/constant/RedisKeyConstants.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictRecordApiImpl.java#ItemRestrictRecordApiImpl#batchAddRestrictRecord`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/SaveItemRestrictCustRelationListener.java`
- `jzt-item-consumer/src/main/resources/mapper/store/ItemRestrictCustMapper.xml`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/service/impl/ItemStoreInfoActiveMinApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/restrict/ItemRestrictRecordMatcher.java#ItemRestrictRecordMatcher#matchesTotalRelation`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/restrict/runtime/ItemRestrictRecordMatcher.java#ItemRestrictRecordMatcher#matchesTotalRelation`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/store/service/impl/ItemStoreInfoServiceImpl.java#ItemStoreInfoServiceImpl#initRestrictInfo`
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/third/store/controller/ItemThirdRestrictController.java`
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemRestrictController.java#ItemRestrictController#addItemRestrict`
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/vo/ItemThirdLimitNumberExcelRes.java`
- `item2/jzt-item-web/jzt-item-app/src/main/java/com/jzt/zhcai/item/third/store/service/ItemThirdRestrictService.java`
- `item2/jzt-item-web/jzt-item-app/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictRecordService.java#ItemRestrictRecordService#dataXBatchAddRestrict`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictApiImpl.java#ItemRestrictApiImpl#updateItemRatio`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictRecordApiImpl.java#ItemRestrictRecordApiImpl#erpBatchAddRestrictRecord`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictRecordApiImpl.java#ItemRestrictRecordApiImpl#erpBatchAddTotalRestrictRecord`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictRecordApiImpl.java#ItemRestrictRecordApiImpl#getThirdRecordInfoByItemStoreId`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/change/service/ItemChangeAuditApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/change/service/ItemChangeAuditCfgApiImpl.java#ItemChangeAuditCfgApiImpl#isExamine`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/change/service/ItemChangeLogApiImpl.java#ItemChangeLogApiImpl#putChangeLogToES`
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/config/enums/ChangeAuditCfgEnum.java`
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemRestrictController.java`
- `item2/jzt-item-web/jzt-item-app/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictService.java#ItemRestrictService#addExamine`
- `item2/jzt-item-web/jzt-item-app/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictService.java#ItemRestrictService#updateRestrict`
- `item2/jzt-item-web/jzt-item-app/src/main/java/com/jzt/zhcai/item/third/store/service/ItemThirdRestrictService.java#ItemThirdRestrictService#updateRestrict`
- `item2/jzt-item-web/jzt-item-infras/src/main/java/com/jzt/zhcai/item/store/remote/ItemRestrictDubboApiClient.java#ItemRestrictDubboApiClient#addExamine`
- `item2/jzt-item-web/jzt-item-infras/src/main/java/com/jzt/zhcai/item/store/remote/ItemRestrictDubboApiClient.java#ItemRestrictDubboApiClient#updateRestrict`
- `item2/jzt-item-web/jzt-item-infras/src/main/java/com/jzt/zhcai/item/third/store/remote/ItemThirdRestrictDubboApiClient.java#ItemThirdRestrictDubboApiClient#updateRestrict`
- `item2/jzt-item-web/jzt-item-infras/src/main/java/com/jzt/zhcai/item/third/change/remote/ItemThirdChangeAuditDubboApiClient.java#ItemThirdChangeAuditDubboApiClient#isUnderReview`
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemRestrictRecordController.java`
- `item2/jzt-item-web/jzt-item-app/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictRecordService.java#ItemRestrictRecordService#batchAddRestrictRecord`
