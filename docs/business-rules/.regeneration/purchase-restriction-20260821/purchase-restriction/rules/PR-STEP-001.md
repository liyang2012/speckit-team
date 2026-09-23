# PR-STEP-001 起订量、最小可售单位与包装步长

## 状态

有效。2026-08-21 按当前代码全量核验。

## 规则

购买步长由以下数据共同决定：

- `startNum`：起订数量。
- `minUnit`：最小可售单位。
- 大包装数量及是否可拆零。
- 中包装数量及是否可拆零。
- 商品是否允许小数。

当前计算顺序：

1. 大包装存在且不可拆零时，以大包装作为默认起订、加购、减购和最小可售数量。
2. 否则，中包装存在且不可拆零时，以中包装作为默认值。
3. 大中包装均可拆零时，以中包装初始化，减购步长默认为 `1`，允许小数时最小可售数量可为 `0.01`。
4. 配置 `startNum` 后，不可拆零商品必须按对应包装倍数向上取整。
5. 未配置 `startNum` 但配置 `minUnit` 时，以 `minUnit` 作为起始数量；不可拆零时仍按中包装倍数向上取整。
6. 可拆零且配置 `minUnit` 时，加购、减购和最小可售数量使用 `minUnit`。
7. 当前实现最后将加购步长重置为减购步长。

`startNum` 和 `minUnit` 是商品级规则。前台查询会先返回这两个字段，再按客户范围决定是否覆盖为完整额度规则，因此即使当前客户不命中额度适用范围，购买步长仍生效。

新限购明细开关开启后，额度从 `item_restrict_record` 聚合，但 `ItemRestrictV2ApiService` 和 `ItemRestrictServiceV2Impl` 仍通过 `findRestrictByItemStoreIdsWithStartNum` 从旧 `item_restrict` 补充 `startNum`、`minUnit`。因此新表切读不等于步长来源切换，新旧表必须分别验证。

可售库存大于 `0` 但小于有效起订量或最小可售单位时，前台将 `effectiveStatus` 置为 `8`，提示当前库存小于最小可售数量，暂无法购买。

## 输入约束

当前 Web 校验可确认：

- 只有大包装和中包装都可拆零时才能配置 `minUnit`。
- 允许小数的商品，`minUnit` 必须大于 `0` 且小于等于 `1`，最多两位小数。
- 不允许小数的商品，`minUnit` 必须是大于等于 `1` 的整数。

新明细入口（`ItemRestrictRecordService#checkRestrictCount`）对额度数量另有校验：

- 月累计最大数量必须是非零正数；不允许小数的商品不能是小数；配置起购数量时不能小于起购数量。
- 商品设置了中包装/大包装且不可拆零时，月累计最大数量必须是中/大包装数量的整数倍。
- 月累计最大次数必须是非零正整数。
- 每周累计最大数量：三方与非三方分支都要求非零正数、不可小数（不允许小数商品）、不小于起购数量、中大包装不可拆零时必须是整数倍；三方分支对不可小数用 `remainder` 判整，非三方用小数位判断。

## 适用范围

- 商品列表、详情、购物车或加购场景的有效购买步长。
- 自营、合营和三方商品的起订量。
- 商品限购 ES 中的 `marketStartNum` 和 `marketMinUnit`。
- 活动品继承原品限购时的步长字段。

日、周、月、单笔额度和客户范围由 `PR-QUOTA-001` 定义。

## 必要投影

- MySQL：`item_restrict.start_num`、`item_restrict.min_unit`。
- ES：计算后的市场起订数量和市场最小可售单位。
- 前台返回：`startNum`、`minUnit`、`addNum`、`subtractNum`、`canSaleNum`。
- 一品多码：需要继承限购的活动品 DB 和 ES 步长字段。

起订量和最小可售单位不参与当前订单 Redis 日周月额度消息，也不单独决定 `hasRestricted`。

## 代码证据

- `item2/jzt-item-web/jzt-item-app/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictService.java`
  - `checkMinUnitFailReason`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictApiImpl.java`
  - `updateItemRestrictV2`
  - `batchQueryItemStartNum`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictV2ApiService.java`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/restrict/service/impl/ItemRestrictServiceImpl.java`
  - `findRestrictByItemStoreIds`
  - `findStepInfoV2`
  - `findStepInfoV3`
  - `initUnderstockItem`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/restrict/service/impl/ItemRestrictServiceV2Impl.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/SyncRestrictToEsListener.java`

## 验证案例

- **Given** 大包装为 `10` 且不可拆零，配置 `startNum=12`。
- **When** 计算购买步长。
- **Then** 有效起订量向上取整为 `20`，加减购使用不可拆零包装步长。

- **Given** 大中包装均可拆零，商品允许小数，配置 `minUnit=0.25` 且未配置 `startNum`。
- **When** 计算购买步长。
- **Then** 起订、加购、减购和最小可售数量使用 `0.25`。

- **Given** 客户不命中额度限购范围，但商品配置 `startNum`。
- **When** 前台查询该商品。
- **Then** 仍返回并执行商品级起订数量，不返回该客户不适用的额度字段。

- **Given** 有效最小购买数量为 `5`，可售库存为 `3`。
- **When** 初始化库存不足状态。
- **Then** 商品 `effectiveStatus=8`，提示库存小于最小可售数量。

- **Given** 商品中包装 `10` 不可拆零，新明细接口提交月累计最大数量 `15`。
- **When** `checkRestrictCount` 校验。
- **Then** 拒绝提交，提示“每月累计最大数量必须是中包装数量的整数倍”。

## 异常与补偿

- ES 步长由 `SyncRestrictToEsListener` 调用 `findStepInfoV3` 后写入；消息失败需重放并回查 `marketStartNum`、`marketMinUnit`。
- `updateItemRestrictV2` 在事务提交后同步 ES 和活动品限购，但不发送订单 Redis 或 `hasRestricted`，符合当前字段职责；补偿时不能误要求无关投影。
- 一品多码活动品步长不一致时按 `MC-RESTRICT-001` 重放 DB 和 ES 投影。

## 已知风险

1. 删除限购时 `updateNullByRestrictIds` 不清空 `start_num` 和 `min_unit`，因此“删除额度限购”后商品级起订和最小可售规则仍可能保留。
2. 多套 `findStepInfo` 版本并存，调用方切换版本时必须重新核验默认值、包装取整和小数规则。
3. 当前实现最终令加购步长等于减购步长，早期计算出的中包装加购值可能被覆盖。
4. 三方 `addExamine` 在判断是否需要审核前调用 `itemRestrictBuildLog`；该方法可能直接更新大小包装、拆零和小数属性并发送 ES 消息，因此“待审核时所有步长相关数据都不生效”并不成立。
5. 新额度明细启用后步长仍依赖旧 `item_restrict`；若只维护新表而旧步长记录缺失或滞后，额度与步长可能来自不同版本状态。
6. `updateItemRatio`（仅三方）会更新大/中包装、拆零、小数、startNum 和导单系数并同步 ES；它与旧入口的步长维护并存，三方商品步长字段可能存在多个写入来源，修改后必须按当前入口复核最终值。

## 来源与冲突

- 代码行为：输入校验、查询优先级、包装计算、ES 和库存不足判定已核验。
- 业务人员口径：限购与限销完全独立。
- 需求文档：本轮未发现统一描述全部历史步长分支的文档。
- 冲突：未发现明确来源冲突；删除后保留步长属于待确认语义。

## 维护信息

- 最后核验：2026-08-21
- 关联规则：`PR-QUOTA-001`、`PR-CHANNEL-001`、`PR-SYNC-001`、`PR-THIRD-001`（updateItemRatio 步长字段维护）、`MC-RESTRICT-001`
- 关键字段：`start_num`、`min_unit`
