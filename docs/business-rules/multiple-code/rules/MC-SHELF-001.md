# MC-SHELF-001 三方及特价活动品继承原品上架校验结果

## 状态

有效，2026-09-11 定向复核创建阶段、调用入口和异常边界。

## 规则

以下普通活动品门禁适用于 `isDuplicate != 2`；type2 在 `autoOnShelf` 开头优先返回，初始投影差异见文末。

三方活动品创建（`businessModel == 3`）以及特价活动品创建（`activeType == 10`，如自营特价一品多码）时，均对原品执行上架校验，而不是盲目克隆原品上下架状态：

1. 特价活动品（`activeType == 10`）在 `createDBStoreInfo` 时特殊处理：清空渠道（`distributionChannel = ""`、`distributionChannelText = ""`），初始置为待上架（`shelfStatus = WAIT_PUT_ON (1)`，`channelShelfStatus = "B2B:待上架"`）。
2. 事务链中的 `ItemOnOffShelfInfoHandler#create` 调用 `createDBItemOnOffShelfInfo`，仅复制原品上下架记录，不执行上架门禁；原品无上下架记录时返回成功。事务链完成后，非事务链第 16 位（末尾）的 `ItemAutoOnShelftHandler#create` 调用 `autoOnShelf`，在 `businessModel == 3 || activeType == 10` 时执行以下校验和更新：
   - 组装 `ItemPutOnCheckPO`，指定渠道为 B2B（`BTWOB`），传入 `storeId`、`ioids`、`storeCompanyName` 以及商户过期证照校验结果 `ItemSaleStoreValidateResultDTO`；
   - 若为三方商品（`businessModel == 3`），调用 `itemCheckThirdStoreInfoApi.thirdPutOnCheckV2(qry)` 校验门禁，并通过 `itemOperationThirdStoreInfoApi.updateShelfStatus` 执行更新；
   - 若为特价活动品（`activeType == 10` 且非三方，如自营特价），调用 `itemStoreInfoApi.putOnCheckV2(qry)` 校验门禁，并通过 `itemStoreInfoApi.updateShelfStatus` 执行更新；
   - 校验通过（`validIds` 非空）：将活动品执行上架（`PUT_ON (3)`），渠道设为 B2B（`btwob`），变更类型为 `NON_NEW_ARRIVALS_CHANGE`；
   - 校验不通过（`validIds` 为空）：将活动品执行下架（`TAKE_DOWN (2)`），停售原因设为 `MANUAL_OTHER_STOP (51)`（手动其他停售），前置状态设为 `WAIT_PUT_ON (1)`。
3. 原品命中店铺关店、核心证照缺失或核心证照注销等门禁时，活动品保持下架/待上架；活动关系及后续 DB、Redis、ES、MQ 投影仍按既有责任链继续，不能因上架失败提前中断。
4. 店铺状态查询已将商户接口异常、失败或空数据转换为门禁失败结果时，判定为获取异常（提示“店铺信息获取异常”），校验不通过（阻断上架）。动态店铺状态不写入活动品不可上架原因 DB/Redis。

5. `autoOnShelf` 查询响应为空、校验或上下架更新抛异常时，`ItemAutoOnShelftHandler#create` 捕获并记录 error，后续 Redis、ES 阶段仍可继续；不能把这些异常等同于已经执行下架。`autoOnShelf` 返回的 boolean 也未被 Handler 检查。已完成的事务链不会因该 Handler 内捕获的异常回滚，最终状态必须单独核验。
6. 此 Handler 仅 `NEW` 有逻辑，`UPDATE/DELETE/RECOVER/PHYSICAL_DEL` 为空实现。当前传入的校验对象只有原品 ID，但上架分支实际仅判断 `validIds` 是否非空，没有额外执行 ID 包含判断。

非三方的特价活动也会进入 `putOnCheckV2`；其中合营原品对“核心证照缺失”有单独豁免，关店、信息获取异常和核心证照注销仍按代码门禁处理，不能将自营缺证结论套用于合营。

7. 自营 `ItemStoreInfoApiImpl.updateShelfStatus` 当前为废弃转发入口，实际也委托给 `ItemOperationThirdStoreInfoApiImpl.updateShelfStatus`。`autoOnShelf` 没有检查更新接口的响应或更新条数；调用返回仍需核验实际渠道状态。创建主表时三方品也会清空渠道并置为待上架，不只特价品有此初始化。

### 门禁决策表

表中动作表示当前代码发起的更新请求。autoOnShelf未检查更新响应/条数，最终上下架状态需回查；校验响应或更新异常由Handler捕获，不能等同校验返回空validIds。

| 经营模式 | 活动类型 | 校验入口/结果 | 本地动作 | 返回与后续 |
|---|---|---|---|---|
| 3 | 任意 | thirdPutOnCheckV2，validIds非空 | 活动品请求PUT_ON=3/B2B | 不核验更新结果；后续阶段可继续 |
| 3 | 任意 | thirdPutOnCheckV2，validIds为空 | 请求TAKE_DOWN=2/原因51/前态1 | 不核验更新结果；后续阶段可继续 |
| 非3（含1自营、2合营） | 10 | putOnCheckV2，validIds非空 | 请求PUT_ON=3/B2B | 不核验更新结果；后续阶段可继续 |
| 非3（含1自营、2合营） | 10 | putOnCheckV2，validIds为空 | 请求TAKE_DOWN=2/原因51/前态1 | 合营核心缺证豁免，不能套自营全部门禁 |
| 非3 | 非10 | 不进入autoOnShelf门禁分支 | 沿用创建复制结果 | 不发本方法的上下架更新 |
| 3或活动类型10 | 任意 | 校验响应/数据为空，或查询/更新抛异常 | 可能未发请求或局部执行 | Handler捕获，不回滚事务，不保证已上/下架 |

## 适用范围

- 包含：Consumer 三方活动品（`businessModel == 3`）及特价活动品（`activeType == 10`，含自营特价）创建时对原品执行上架门禁校验与上下架更新。
- 排除：其他普通自营活动品创建（直接复制原品上下架信息）、历史在架活动品扫描、活动关系及其他投影规则变更。

## 必要投影

- 门禁通过：活动品上架（`PUT_ON`，渠道 B2B）。
- 门禁不通过：活动品下架/待上架（`TAKE_DOWN`，原因 `MANUAL_OTHER_STOP`），但活动关系和其他必要投影继续完成。
- 历史在架活动品不因本规则扫描或下架。

## 代码证据

- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/config/enums/ShelfStatusEnum.java`：上下架数值合同
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/handle/tran/ItemStoreChannelStatusAndStopSaleLogHandler.java`：渠道克隆入口

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/service/impl/ItemStoreInfoActiveMinApiImpl.java`：`createDBStoreInfo`、`createDBItemOnOffShelfInfo`、`autoOnShelf`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/third/store/service/ItemCheckThirdStoreInfoApiImpl.java`：`thirdPutOnCheckV2`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/store/service/ItemStoreInfoApiImpl.java`：`putOnCheckV2`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/third/remote/SaleApiClient.java`：`verifyStoreOpenAndCoreLicenseMissing`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/store/util/StoreOpenAndCoreLicenseValidator.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/third/store/service/ItemOperationThirdStoreInfoApiImpl.java`：`updateShelfStatus`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/store/api/ItemStoreInfoApi.java`：`updateShelfStatus`

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/handle/tran/ItemOnOffShelfInfoHandler.java#ItemOnOffShelfInfoHandler#create`：事务内复制入口
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/handle/notran/ItemAutoOnShelftHandler.java#ItemAutoOnShelftHandler#create`：事务外自动上架与异常捕获
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/handle/ConcreteHandlerConfig.java#ConcreteHandlerConfig#initHandlers`：非事务链末尾执行顺序

## 验证案例

- **Given** 三方原品所在店铺证照正常。**When** 创建活动品。**Then** 活动品按既有条件上架，其他投影完成。
- **Given** 三方原品命中关店、缺失或注销。**When** 创建活动品。**Then** 活动品保持下架/待上架，其他投影仍继续。
- **Given** 自营原品创建特价活动品（`activeType=10`），原品上架门禁校验通过。**When** 消费自营新增活动消息。**Then** 活动品通过自营 `putOnCheckV2` 校验并执行 `updateShelfStatus` 上架为 B2B 渠道已上架状态。
- **Given** 自营原品创建特价活动品（`activeType=10`），原品上架门禁校验未通过。**When** 消费自营新增活动消息。**Then** 活动品通过自营 `updateShelfStatus` 执行下架（`TAKE_DOWN`，原因 `MANUAL_OTHER_STOP`），活动关系与其余必要投影仍正常完成。

- **Given** 事务链成功，自动上架校验或更新抛异常。**When** 非事务链末尾执行 `ItemAutoOnShelftHandler#create`。**Then** error 被记录，已提交的活动关系不回滚，后续 Redis/ES 可继续；不能据此判定活动品已上架或已下架。

## 异常与补偿

门禁只决定活动品上架状态，不改变一品多码补偿责任。其他投影失败仍按 `MC-CONS-001` 的最终一致性口径处理。

## 来源与冲突

- 2026-09-11 根据 GitNexus context 与当前源码定向复核：提交 `ea02efece`（2026-09-09）已将门禁移到非事务链 `autoOnShelf`。旧正文未同步，现已纠正；未重新确认外部商户运行结果或历史需求全文。
- 2026-09-21：type2 初始投影与原文预期不一致，已按用户确认记录当前源码及 CONF-002 待办。

## 维护信息

- 最后核验：2026-09-21（Codex增量源码审校；具体范围见本轮报告；未执行业务/运行验收）
- 关联规则：`MC-THIRD-001`、`MC-SELF-001`、`MC-SYNC-002`、`MC-CONS-001`、`SS-SHELF-007`

## 商品裂变初始状态与后续联动（2026-09-21，当前源码）

新增 type2 在 `createDBStoreInfo` 清空主表渠道并置为 WAIT_PUT_ON=1，`autoOnShelf` 在方法开头直接返回，不调用上架校验/更新。枚举为 WAIT_PUT_ON=1、PUT_ON=3、TAKE_DOWN=2；上文旧数字已按枚举纠正。

渠道修复后，各投影的边界如下；不能把局部单测视为所有投影已通过运行验收：

- 主表克隆保留原品 `stopReason`，没有显式清空。
- `createDBItemStoreChannelStatusAndStopSaleLog` 按每个目标商品主表的 `isDuplicate` 判断：type2 将全部复制渠道设为 WAIT_PUT_ON=1，渠道 `stopReason=0`、`stopReasonText=""`；其他类型保持原渠道状态及原因。逐个目标查询一次主表，随后复制各渠道。原品没有渠道记录仍直接成功返回，不补建；目标主表未查到时沿用原复制行为。
- `createESItemStoreSearch` 调用 `optionEsItemStoreSearch(..., true)`；生成请求时移除 `shelf_status`、`distribution_channel`、`stop_reason`、`channel_shelf_status`，没有显式设置 type2 待上架。删除字段与发出清空字段不是同一行为，实际 ES 状态需核验其他写入来源。

2026-09-21 后续用户明确授权修复渠道初始化：type2 渠道待上架及渠道原因清理已实现，普通活动品不变。主表初始停售原因仍保留，创建 ES 请求仍不直接携带上下架字段；渠道变更通过 DataX 汇总主表，再由主表字段变更触发 Kafka 同步 ES，实际异步结果未验。CONF-002 保留剩余边界；验证见 `MC-V-067` 与[渠道修复记录](../verification/fission-channel-waiting-2026-09-21.md)。

两条主表原品扩散方法仍保留目标独立上下架字段，不调用裂变专属下架联动；原品上架不会通过这两条方法使裂变品自动上架。此前已撤回的风险下架/成本联动不计入当前实现覆盖。

### 裂变渠道初始化决策表

| 目标主表类型 | 原品渠道 | 创建渠道结果 | 失败边界 |
|---|---|---|---|
| isDuplicate=2 | 任意原状态、有历史原因 | 每个渠道WAIT_PUT_ON=1，原因0、说明空串；不修改原品记录 | 查询或插入异常传播到创建事务；插入数量不符由Handler抛错 |
| isDuplicate=1或null | 任意原状态 | 保留复制状态和原因 | 原返回/异常边界不变 |
| 目标主表不存在 | 有渠道 | 保留历史复制行为，不声称识别为type2 | 正常创建依赖前置主表写入成功 |
| 任意 | 无渠道 | 不写渠道，返回true | 本轮不新增渠道补建行为 |
