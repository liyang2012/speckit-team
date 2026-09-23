# 限购生命周期

> 最后核验：2026-08-21

## 1. 入口与审核

主要页面入口：

- `/item/restrictRecord`：自营、合营限购新明细新增、查询和删除（直接写入 `item_restrict_record`，不经过审核）。
- `/item/restrict`：自营、合营限购查询、维护、导入和删除；`/add` 仅保留三方场景，自营/合营新增被拒绝。
- `/item/third/restrict`：三方限购维护、导入、查询和删除。

单商品新增或修改会先检查是否已有待审核记录。进入 `ItemRestrictApiImpl#addExamine` 或 `updateRestrict` 后：

```text
需要审核
  -> 写 ItemChangeAuditDTO
  -> 状态为待审核
  -> 当前限购数据暂不生效

不需要审核
  -> 写商品变更日志并同步日志 ES
  -> addItemRestrict
  -> 当前限购数据直接生效
```

审核配置按 `CONTROL_SALES_CHANGE` 和经营类型判断。接口返回“提交成功”不等于审核场景已经生效。新明细入口 `/item/restrictRecord` 不检查审核配置、不写待审核记录，直接生效。

三方入口存在例外风险：`addExamine` 在审核分流前调用 `itemRestrictBuildLog`，该方法可能直接更新大小包装、拆零和小数属性，并在事务提交后同步三方基础信息和限购 ES。额度和客户范围仍等待审核，但包装变化可能提前影响购买步长。

## 2. 单商品新增与修改

`addItemRestrict` 在一个数据库事务中：

1. 新增或更新 `item_restrict`。
2. 删除旧的指定客户关系。
3. 批量写入新 `item_restrict_cust`。
4. 对新增和删除客户写 `item_restrict_cust_change_record`。
5. 事务提交后（`afterCommit`）发送 ES、活动品投影、active 同步和 `HasRestrictedSyncEvent`。

订单 Redis、`hasRestricted` ES 和商品 ES 的同步已收敛到 `HasRestrictedListener`：它消费 `HasRestrictedSyncEvent` 后从 `item_restrict_record` 聚合 7 维度额度取非空最小值回写旧主表 `has_restricted`，逐商品同步订单 Redis、发送 Kafka `JZZC_ITEM_RESTRICT` 更新 `hasRestricted` ES，并发送 `SyncRestrictToEsQo` 更新商品 ES。事务内不再提前发送订单事件。

## 3. 批量维护

批量入口包括 Excel 导入、`batchUpdateItemRestrict` 和 `batchUpdateItemRestrictAll`。

- 主表按商品分为新增和更新，分批写入。当前写入字段必须按实际调用方法判断：

| cc 方法 | 当前主表写入字段 | 指定客户关系 |
|---|---|---|
| `batchUpdateItemRestrict` | `area`、客户类型、`dayCount` | 不处理 |
| `batchUpdateItemRestrictAndCust` | `area`、客户类型、`dayCount`、`weekCount`、`monthCount` | `custDTOList` 只用于日志，不写关系表 |
| `batchUpdateItemRestrictAll` | `area`、客户类型、客户标签、`dayCount/dayTimes`、`monthCount/monthTimes`、`orderCount` | 提交后异步新增或替换本次传入关系，不删除本次未传入的旧关系 |

- 周次数、起订量和最小可售单位等未在对应方法赋值的字段，不会仅因 DTO 携带而更新。
- 日周月额度更新会同步订单 Redis。
- 变更日志分批写入并同步日志 ES。
- `batchUpdateItemRestrictAll` 在事务提交后，将客户关系按最多 500 条消息分批发送到 `SAVE_ITEM_RESTRICT_CUST_RELATION`。
- 客户关系消费者 `REPLACE` 本次传入关系、写客户变更记录，并再次触发商品限购 ES 同步。
- 主表事务提交后发送 ES、活动品投影和 `hasRestricted` 消息。

批量主表成功不等于客户关系已经保存；必须等待客户关系消息消费和 ES 再同步完成。

`batchUpdateItemRestrictAll` 中批量删除旧客户关系的代码当前被注释。批量减少指定客户时，需要专项检查旧关系是否残留，不能把 `REPLACE` 理解为完整集合替换。

`batchUpdateItemRestrictAndCust` 的方法名也不能作为客户关系已保存的证据。当前 `custDTOList` 只参与日志构建，没有关系表写入和客户关系 MQ。

## 4. 删除

`deleteRestrictByIds` 当前不是物理删除主记录：

1. 删除 `item_restrict_cust`。
2. 将区域、客户类型、客户标签、日周月和单笔额度清空。
3. 将 `has_restricted` 置为 `0`。
4. 保留 `item_restrict` 主记录。
5. 当前 SQL 不清空 `start_num` 和 `min_unit`。
6. 事务提交后删除订单 Redis 限制（经 `HasRestrictedSyncEvent`），并同步 ES、活动品和 `hasRestricted`。

新明细路径的删除由 `batchDeleteRestrictRecord` 逻辑删除 `item_restrict_record`，并发送 `syncRoaringBitmap` 增量刷新、active 同步和 ES 同步。`delItemRestrictRecordJobHandler` 用主键游标（500/页）物理删除 `is_delete=1` 且 `update_time` 早于 N 天的明细。

因此需要区分：

- 删除额度限购和客户范围。
- 删除商品级起订量与最小可售单位。

当前批量删除入口只明确实现前者，不能假设后者同时清除。

## 5. 标准前台客户适用范围查询

标准前台查询由配置选择两条路径。旧路径从 `item_restrict` 和 `item_restrict_cust` 加载规则并执行：

```text
无范围配置
  -> 全客户生效

有范围配置
  -> (区域 AND 客户类型) OR 指定客户 OR 客户标签交集
```

区域或客户类型只配置一个时只校验该项。区域集合中的 `01` 表示全国。

ES 客户关系投影（`SyncRestrictToEsListener`）：

- 来源已切换为 `item_restrict_record`：按 `getRestrictCustInfoByItemStoreId(itemStoreId)` 查询客户单位明细。
- 指定客户少于 500 条：ES 保存客户 ID 字符串和 `isCustRef=true`。
- 指定客户至少 500 条：ES 只保存 `isCustRef=true`，客户 ID 留空。
- 前台旧路径发现 `isCustRef=true` 且客户 ID 为空时，仍按 `restrictId` 回查旧 `item_restrict_cust`；新路径按 `item_restrict_record` 查询。

新路径从 `item_restrict_record` 查询作用域规则，同一商品命中多条时按额度维度取最小值；前台优先使用本机 bitmap runtime，异常或未初始化时回退 DB。增量刷新当前直接修改已发布的共享 Bitmap，与无锁查询线程存在并发读写风险；静默漏命中不会触发即时 DB fallback，依赖后续全量重建收敛。新路径仍从旧 `item_restrict` 补充 `startNum` 和 `minUnit`。CC 与前台分别使用独立开关，实际环境切换状态必须单独确认。

购物中心旧查询不能套用以上任一路径。其 Web 和 cc 实现已于 2026-07-06 标记废弃，cc 当前直接返回 `null`，Web 仍解引用响应，调用存在空指针失败风险。具体渠道边界见 `PR-CHANNEL-001`。

## 6. 渠道消费与额度判定

### 标准前台

客户命中适用范围后，返回日、周、月和单笔额度。

### 购物中心

`findItemRestrict4ShoppingMall` 旧合同仍存在，但 cc 当前直接返回 `null`，不能视为可用查询，也不能继续沿用废弃前的客户关系 SQL 语义。

### 批量采购

`matchingProducts` 将商品编码/订单号导入分流到 `importItemByItemStoreId`，将品名/规格/厂家或自定义模板分流到 `importItemByName`。只有 `importItemByName` 在比价规则 `purchaseLimitLtQty=2` 时调用 `getCustCartNum` 做限购检查；商品编码/订单号导入当前不调用该方法。名称导入的当前实现：

- 使用客户类型、地区、客户 ID 和标签查询适用限购。
- 调用订单中心查询当日和当月已购数量。
- 只比较 `dayCount` 和 `monthCount`。
- 不比较周额度、日/月次数和 `orderCount`。
- 使用“已购数量 + 本次采购数量大于等于上限”判失败，因此恰好达到上限也失败。
- 订单中心异常时返回空结果，调用方按零购买统计继续判断。

商品编码/订单号导入是否也必须执行限购校验，当前没有业务口径；不得把名称导入的限购结果外推到该路径。

标准前台、购物中心和批量采购必须分别留存请求和结果证据，不能相互替代。

## 7. 购买步长

`startNum` 和 `minUnit` 在客户范围匹配前先作为商品级规则返回。购买步长再结合大小包装、拆零和小数属性计算：

- 不可拆零时按包装倍数向上取整。
- 可拆零且配置 `minUnit` 时使用 `minUnit` 作为增减步长。
- 未配置 `minUnit` 时按包装和小数属性生成默认步长。
- 当前加购步长最终与减购步长保持一致。

可售库存大于零但小于有效最小购买数量时，商品置为 `effectiveStatus=8`。

## 8. 下游投影与修复

| 投影 | 触发 | 完成判定 |
|---|---|---|
| 订单 Redis | 单笔保存、批量额度更新、删除（经 `HasRestrictedListener` 统一同步） | 日周月数量和次数与主表一致；无额度时限制已删除 |
| 商品 ES | 保存、批量、删除、客户关系变更 | 额度、范围、客户标记、客户集合和步长一致 |
| `hasRestricted` | 保存、批量、删除（`HasRestrictedListener` 聚合后写 DB + Kafka `JZZC_ITEM_RESTRICT` 写 ES） | DB 与 ES 标记一致，只由数量和次数类字段决定 |
| 活动品限购 | 原品保存、批量、删除、步长变化 | 按 `MC-RESTRICT-001` 核验活动品 DB、ES 和订单 Redis |
| 新限购明细 runtime | `item_restrict_record` 新增、编辑、删除和活动品复制 | DB 有效明细与每个前台实例的 recordMap/bitmap 一致；失败时可回退 DB |
| ERP 限购明细 | DataX ERP 同步（`dataXBatchAddRestrict`）和导单系数变化（`ITEM_RATIO_SYNC_ERP_RESTRICT_RECORD`） | `orderCount = ERP 数量 ÷ 导单系数`（FLOOR），重算后明细与系数一致 |

当前修复入口：

- `/schedule/initRestrictIdToEsByItemStoreId`：只处理请求传入的商品，逐个发送 ES 同步消息。
- `ItemStoreInfoApi#syncRestrictIdToEs` / `SyncTaskApiImpl#syncRestrictToEs`：异步分页扫描并发送全量 ES 同步消息；内部异常只记录日志。
- `initHasRestrictedHandler`：把符合数量或次数额度条件的记录补为 `has_restricted=1` 并发送 ES 更新，不会清理错误的历史 `1`。
- `repairItemHasRestrictedJobHandler`：按 `itemStoreId` 主键游标（1000/页，最多 1000 页）逐商品重发 `HasRestrictedSyncEvent` 修复 `hasRestricted` 投影。
- `syncEsItemHasRestrictedJobHandler`：按 `restrictId` 游标扫描旧主表重发 `hasRestricted` ES 同步。
- `initItemRestrictRecordJobHandler`：旧主表初始化新明细；Redis key `INIT_ITEM_RESTRICT_RECORD_JOB_HANDLER` 防重、主键游标 500/页，按 restrict_type 拆分区域/标签/客户单位记录，空条件生成全客户记录，不发 MQ。
- `delItemRestrictRecordJobHandler`：物理删除 `is_delete=1` 且 `update_time` 早于 N 天的明细，主键游标 500/页。

独立 `ItemRestrictCustApiImpl` 可直接增删改客户关系，但不写客户变更记录，也不触发 ES、
`hasRestricted` 或活动品投影。工作区内未发现调用方，外部使用情况为 `未验证`。

`ItemRestrictRecordApiImpl#batchAddRestrictRecord` 维护新明细：有 `@Transactional` 事务包裹，先删后插（合营/三方额外删除历史客户标签/客户单位明细），事务提交后发送 ES 日志、裂变品、主表 ES 和 runtime 增量刷新；失败响应后必须检查部分完成。`batchDeleteRestrictRecord` 逻辑删除 DB 并发送 `syncRoaringBitmap` 增量刷新（"店铺清除限购规则"），已初始化 runtime 能收到删除事件。

新明细 runtime 有两个明确补偿入口：

- `itemRestrictRecordRuntimeRefreshJobHandler`：从 `jzt-item-consumer` 发送全量广播，前台每个实例执行 `fullBuild()`。
- `itemRestrictRecordRuntimeIncrementRefreshByItemStoreIdsJobHandler`：按商品 ID 查询关联明细 ID，以最多 1000 条一批发送增量广播；查询保留逻辑删除 ID，由前台按 DB 当前状态移除或新增 `recordMap`。

两个前台监听器都使用 `BROADCASTING`，并通过 `rocketmq.core.name-server` 属性显式连接核心 RocketMQ。Topic 常量在生产端和消费端必须一致；Job 成功只证明发送流程未抛错，不证明所有前台实例已刷新。

## 9. 失败与补偿

| 失败点 | 当前表现 | 补偿与完成条件 |
|---|---|---|
| 审核未通过 | 只存在待审核记录 | 审核通过并执行实际保存后才生效 |
| 新明细入口不审核 | 直接写入并生效 | 按 PR-AUDIT-001 边界留证；需要管控时由业务确认补齐 |
| 三方审核前包装更新 | 日志构建可能提前更新包装属性 | 回查包装、步长和 ES；不能以待审核推断全部字段未生效 |
| 订单消息失败 | `HasRestrictedSyncEvent` 最多重试 3 次后记录日志 | 重放消息，回查主表、订单 Redis 和 `hasRestricted` ES |
| 客户关系消息失败 | 最多重试后记录日志 | 重放客户关系消息，核验关系表、变更记录和 ES |
| 批量减少指定客户 | 旧关系删除代码被注释 | 实查并清理残留关系，重新同步 ES |
| ES 查询不到限购数据 | Listener 直接返回，不清旧字段 | 显式清理或重建 ES 后完成 |
| ES 客户数至少 500 | ES 不保存客户 ID | 确认 `isCustRef=true` 且前台能够回查 DB |
| `hasRestricted` 消息失败 | 最多重试 3 次后记录日志 | 重放并核验 DB 与 ES |
| 活动品投影失败 | 原品可能已正确 | 按 `MC-RESTRICT-001` 重放全部必要投影 |
| 购物中心旧接口调用 | cc 返回 `null`，Web 仍解引用响应 | 停止按旧 SQL 推断；确认替代合同并修复调用后重新验证 |
| 批量采购订单查询失败 | 异常被转换为空购买记录 | 回查订单侧真实已购数量，确认未放过超限采购 |
| 商品编码/订单号导入 | 当前不调用 `getCustCartNum` | 记录导入类型与结果；业务确认策略前不得按名称导入规则判定其合规性 |
| 全量 ES 重发中途失败 | 异步任务捕获异常后只记录日志 | 按日志定位失败批次，重发并逐批回查 ES |
| `hasRestricted` 历史错误为 `1` | 初始化任务只正向补 `1` | 使用正常变更或专项修复清零，并核验 DB 与 ES |
| 直连客户关系 API | 绕过变更记录和投影链路 | 补齐变更记录并重发 ES，核验所有受影响商品 |
| 新明细删除 | DB 逻辑删除并发送 `syncRoaringBitmap` 增量刷新 | 重放增量或全量构建，逐实例确认旧 ID 已移除 |
| 新明细编辑中途失败 | 有 `@Transactional`，异常时回滚；afterCommit 消息失败需补偿 | 分别核验旧行、新行、日志以及新旧 ID 消息，按缺失阶段补偿 |
| 导单系数重算失败 | `ItemRatioSyncErpRestrictRecordListener` 最多重试 3 次 | 重放 `ITEM_RATIO_SYNC_ERP_RESTRICT_RECORD`，核验 source=1 明细 `orderCount` 与系数一致 |
| ERP 初始化同步失败 | `erpBatchAddRestrictRecord` 先删后插且 isInit=0 才发咆哮位图 | 核验 ERP 来源明细与 runtime 位图，必要时全量重建 |
| 共享 Bitmap 并发读写 | 增量线程直接 `addLong`，查询线程同时无锁读取 | 异常查询确认已回退 DB；静默漏 ID 依赖全量重建或重启修复，完成前保持风险未关闭 |
| runtime 核心 MQ 路由异常 | 监听器未连接核心 broker、Topic 不一致或部分实例未收到广播 | 修正 `rocketmq.core.name-server` 与 Topic，重放全量或增量消息，并逐实例核验 runtime |

## 10. 生命周期完成条件

限购生命周期结束必须按本次变更涉及的规则确认：

- 审核状态与实际生效状态一致。
- 主表、客户关系和客户变更记录一致。
- 前台对目标客户的适用范围判定正确。
- 起订量、最小可售单位和包装步长正确。
- 订单 Redis、商品 ES 和 `hasRestricted` 正确（统一由 `HasRestrictedListener` 链路完成）。
- 需要继承限购的活动品投影正确。
- ERP 来源明细的 `orderCount` 与当前导单系数一致。
- 购物中心旧入口当前不可用；批量采购等实际消费渠道已按其独立入口核验。
- 新明细路径启用时，CC/前台开关、DB 明细、runtime 版本和 DB fallback 均已留证。
- runtime 修复时，核心 RocketMQ 路由、广播覆盖和每个前台实例的刷新结果均已留证。
- 修复任务的目标批次和失败批次均已回查，不能以任务启动或方法返回代替完成。

## 代码证据

- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemRestrictController.java`
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemRestrictRecordController.java`
- `item2/jzt-item-web/jzt-item-app/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictRecordService.java`
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/third/store/controller/ItemThirdRestrictController.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictRecordApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictCustApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemStoreInfoApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/SyncTaskApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/common/xxljob/handler/XxlJobHandler.java`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/store/ItemRestrictMapper.xml`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/restrict/service/impl/ItemRestrictServiceImpl.java`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/common/rocketmq/config/Topics.java`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/common/rocketmq/consumer/ItemRestrictRecordRuntimeRefreshListener.java`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/common/rocketmq/consumer/ItemRestrictRecordRuntimeIncrementRefreshListener.java`
- `item-front/item-front-web/src/main/java/com/jzt/zhcai/item/front/store/service/impl/BullProurementServiceImpl.java`
- `item-front/item-front-web/src/main/java/com/jzt/zhcai/item/front/facade/OrderFacade.java`
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/common/schedule/controller/ScheduleController.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/SyncRestrictToEsListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/core/HasRestrictedListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/ItemRatioSyncErpRestrictRecordListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/xxljob/handle/XxlJobHandler.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/producer/ItemRestrictRecordRuntimeRefreshRocketService.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/store/service/ItemRestrictRecordRuntimeRefreshService.java`
- `jzt-item-consumer/src/main/resources/mapper/store/ItemRestrictRecordMapper.xml`

## 关联规则

- `PR-QUOTA-001`
- `PR-STEP-001`
- `PR-CHANNEL-001`
- `PR-SYNC-001`
- `MC-RESTRICT-001`
