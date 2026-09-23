# MC-ENTRY-001 写入、查询和补偿入口按仓库职责分层

## 状态

有效。2026-07-12 按 `jzt-item-cc`、`jzt-item-consumer` 和 `item-front-server` 当前代码核验。

## 规则

一品多码不是单一 MQ 消费链。入口必须按职责区分：

- 营销活动写入：自营 `ACTIVE_CREATE`、三方 `THIRD_ACTIVE_CREATE`。
- 自营商品裂变：`/item/store/fission/create` 经 Web 准入后按店铺与原品发送独立 Topic `core_item-web_product-fission-create`，由 `ProductFissionCreateMQListener` 调用 `ProductFissionCreateService#create`；不进入旧 `Self.handActive`。查询、改价规则和删除则经 `ProductFissionDubboApiClient` 调用 CC `ProductFissionDubboService`，不能与营销入口混用。
- 原品变更投影：`MultiPleCodeSyncApi.syncXxx` 组装投影类型，再发送 `ITEM_AGG_MULTIPLE_CODE_TOPIC`。
- 关系查询：`jzt-item-cc` 的 `ItemStoreInfoActiveMinApi` 和 `ItemStoreInfoActiveCommonApi` 查询原品、活动品和删除态关系；`item-front-server` 的 `ItemStoreInfoActiveCommonService` 直接读取同一活动品到原品 Redis Key，提供前台本地单个和批量只读查询。
- 补偿与清理：Dubbo 修复入口和 XXL-Job 重放、重建或删除。

同名类不能脱离仓库判断职责。`jzt-item-cc` 的 `ItemStoreCreateApiImpl` 已废弃且 `aggMultiPleCodeHandle` 为空，不是聚合消息的实际消费者；实际反射调度在 `jzt-item-consumer`。

## 适用范围

### 自营商品裂变 Web 鉴权边界（2026-09-21）

按用户确认，商品裂变四个 Web 接口的登录及用户店铺权限由网关统一拦截，业务服务不重复鉴权。`ProductFissionService#create/update/delete` 直接从 `AuthTokenContext` 取操作人用于审计，`query` 不读取操作人上下文且仅接收 `activeItemStoreId`，CC 从裂变品记录取得店铺 ID 并核验规则及原品归属一致；不再保留 `ProductFissionOperatorContext` 或员工店铺与请求店铺相等校验。商品实际归属、类型、状态和规则参数等业务校验继续由原业务链执行。此边界只适用于本次自营商品裂变接口，不外推其他入口；网关实际配置与运行拦截未在本地单测中验证。

源码：`item2/jzt-item-web/jzt-item-app/src/main/java/com/jzt/zhcai/item/fission/service/ProductFissionService.java`；本地测试：同仓 `ProductFissionServiceTest`。

一品多码入口定位、调用链分析、故障补偿、影响面分析和代码修改。

术语导航：本能力的“活动品”也称“裂变品”“复制品”，均指活动门店商品投影（`activeItemStoreId`）。营销创建结果消息中的 `newItemStoreId` 承载该活动品 ID。别名仅限一品多码语境；源码映射见 [活动品业务别名](../../aliases.md#一品多码活动品)，术语定义见 [能力 README](../README.md#术语与对象)。

## 必要投影

### 商品列表复制按钮（2026-09-22）

`/api/item/store/list` 上架 Tab 新增 `showCopyButton`，默认 false。Web `ProductFissionCopyButtonService` 按实际店铺及每批200个ID查询；创建与按钮共用 `ProductFissionDubboApiClient` 准入判断。CC `batchQueryCreationContext` 返回原品DB状态、有效规则及本级可售库存，原ES B2B上架查询和新维护价V2批量查询保持使用。该字段仅控制入口展示，不替代提交校验或锁，不发消息、不写数据。

### 门禁决策表

| 条件 | 列表行为 | 创建行为 |
|---|---|---|
| 非上架Tab、功能关闭或空列表 | 按钮false，跳过准入查询 | 功能关闭仍拒绝创建；Tab不属于创建参数 |
| ES未返回未删且B2B已上架原品，或店铺/经营模式不符 | false | 拒绝 |
| DB原品缺失、跨店、非自营、非type0、已删除或非上架3 | false | 拒绝 |
| 存在status=1且isDelete=0规则，或规则状态未知 | false | 拒绝 |
| 本级可售库存为空、零或负数 | false | 拒绝 |
| 存在有效新维护价 | false | 拒绝 |
| 准入事实完整且均通过 | true | 创建准入通过，后续按原流程发送MQ |
| 任一批查询失败 | 该批false、记录日志、其他批继续，列表正常返回 | 查询失败不得发送创建消息 |

代码证据：Web `ProductFissionCopyButtonService`、`ProductFissionDubboApiClient`、`ItemStoreInfoController#findItemStoreList`；CC `ProductFissionCreationQueryService`、`ProductFissionDubboServiceImpl#batchQueryCreationContext`、`ItemStoreListCO`。隔离验证及真实环境边界见 [实施记录](../../../../specs/021-product-fission-zy/verification/copy-button.md)。

此处“有效新维护价”以当前 V2 查询为准：`is_delete=0`、`erp_status=1`、`act_end_time > now()`、`erp_new_price > 0`；该 SQL 不检查 `act_begin_time`，不能自行补充“必须已经到开始时间”的判断。本级库存取 `selectItemStorageNewV2` 的 `saleInventoryAvailable`，不以 `supsSaleInventoryAvailable` 或 `supupsSaleInventoryAvailable` 代替；库存组织配置和实际数值仍需运行核验。按钮为展示时的准入结果，点击创建时仍重新校验，不作为后续创建成功的保证。

新增 `ItemStoreInfoActiveCommonApi#batchGetOriginalItemStoreIdDB` 是按 `activeType` 查询活动品到原品关系的只读 DB 入口。空列表、原始列表超过 5000 条或类型为空时返回空 Map；合法列表先过滤 null、去重且不修改调用方集合。SQL 只按活动品 ID 和活动类型查询，不过滤 `is_delete`、`active_state` 或有效期，因此结果不能作为“有效活动品集合”。它与旧 Redis 单值查询的过滤口径不同。

本规则不新增数据投影。它要求任务先定位真实执行入口，再按被调用规则核验 DB、Redis、ES、MQ 和外围投影。

## 代码证据

- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemStoreInfoController.java#ItemStoreInfoController#findItemStoreList`：列表返回前填充按钮
- `item2/jzt-item-web/jzt-item-app/src/main/java/com/jzt/zhcai/item/fission/service/ProductFissionCopyButtonService.java`：按实际店铺及200个ID分批、失败批次隐藏按钮
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/fission/service/ProductFissionDubboService.java`：批量准入事实接口
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/fission/dto/ProductFissionCreationContextDTO.java`：DB、规则与本级库存事实字段
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/store/co/ItemStoreListCO.java`：`showCopyButton` 默认 false
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/fission/service/ProductFissionCreationQueryService.java`：只读批量事实及库存组织分组
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/pricestrategy/service/ErpNewPriceApiImpl.java#ErpNewPriceApiImpl#getEnabledErpNewPriceItemStoreIdListV2`：V2批量查询校验和委托
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/pricestrategy/ErpNewPriceMapper.xml`：V2有效新维护价SQL
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/store/ItemStoreInfoMapper.xml`：`selectItemStorageNewV2` 本级与上级库存字段分离

- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/fission/controller/ProductFissionController.java`：四个 HTTP 入口
- `item2/jzt-item-web/jzt-item-app/src/main/java/com/jzt/zhcai/item/fission/service/ProductFissionService.java`：操作人、开关和创建提交
- `item2/jzt-item-web/jzt-item-infras/src/main/java/com/jzt/zhcai/item/fission/remote/ProductFissionDubboApiClient.java`：逐方法调用 CC 合同
- `item2/jzt-item-web/jzt-item-app/src/main/java/com/jzt/zhcai/item/fission/service/ProductFissionCreateRocketService.java`：创建消息路由
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/fission/service/ProductFissionDubboServiceImpl.java`：原品和规则业务校验、查询/更新/删除实现
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/multiplecode/ItemStoreInfoActiveMapper.xml`：`selectOriginalRelationByActiveItemStoreIds`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/core/ProductFissionCreateMQListener.java`：独立消费入口
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/config/Topics.java#Topics`：裂变 Topic 常量

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/multiplecode/MultipleCodeSyncApiImpl.java`：`@DubboService` 原品变更入口
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/multiplecode/ItemStoreInfoActiveMinApiImpl.java`：`@DubboService` 关系查询入口
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/multiplecode/ItemStoreInfoActiveCommonApiImpl.java`：`@DubboService` 公共关系查询入口
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/multiplecode/ItemStoreCreateApiImpl.java`：`@Deprecated(since = "20260209")` 空实现
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/service/impl/ItemStoreCreateApiImpl.java`：`aggMultiPleCodeHandle` 实际反射调度
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/xxljob/handle/XxlJobHandler.java`：修复和清理 Job
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/store/service/ItemStoreInfoActiveCommonService.java`：前台活动品到原品只读查询合同
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/store/service/impl/ItemStoreInfoActiveCommonServiceImpl.java`：直接读取 `ITEM_ACTIVE_ORIGINAL_RELATION`；批量超过 5000 条时返回空结果并告警

## 验证案例

- **Given** 需要追踪 `syncActiveRestictInfo` 的执行链。
- **When** 从 `jzt-item-cc` 的 Dubbo 实现进入并跟踪聚合 Topic。
- **Then** 最终定位到 `jzt-item-consumer` 的 `ItemStoreCreateApiImpl.aggMultiPleCodeHandle`，不得以 cc 的空实现作为终点。

- **Given** 需要查询活动品对应原品。
- **When** 调用 `ItemStoreInfoActiveCommonApi.getOriginalItemStoreId`。
- **Then** 使用活动品到原品 Redis 关系返回结果，不触发写入或补偿链。

- **Given** 前台需要批量把活动品映射回原品。
- **When** 调用 `ItemStoreInfoActiveCommonService.batchGetOriginalItemStoreId`。
- **Then** 通过 Redis pipeline 返回存在的映射，不触发 Dubbo、写入或补偿；入参超过 5000 条时返回空结果并记录告警。

## 异常与补偿

入口定位错误会导致误判“代码未执行”或在空实现上修改。补偿前必须确认调用的是公开 Dubbo 入口、本地执行实现还是 XXL-Job。

## 来源与冲突

- 代码行为：Dubbo 注解、废弃空实现和 consumer 反射调度已核验。
- 业务人员口径：本轮未提供新增入口口径。
- 需求文档：未发现冲突。
- 冲突：未发现已知冲突。

## 维护信息

- 最后核验：2026-09-22（Codex发布前增量源码审校；复核记录见 [发布收敛记录](../../../experiments/multiple-code-understanding/release-closure/README.md)；未执行真实中间件验收）
- 关联规则：`MC-SYNC-001`、`MC-COMP-001`、`MC-CONS-001`
- 关键仓库：`jzt-item-cc`、`jzt-item-consumer`、`item-front-server`
- 术语补充：2026-09-10 仅核对活动品、裂变品、复制品称呼与字段映射，未重新核验本规则全部调用链。
