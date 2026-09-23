# 一品多码生命周期验证矩阵

本矩阵用于验证跨规则场景。执行任务时只选择受影响场景，但必须同时检查正常结果、失败边界和补偿后的最终结果。

| ID | 场景 | 关联规则 | Given | When | 观察点 | Then |
|---|---|---|---|---|---|---|
| MC-V-001 | 自营活动品新增 | `MC-ACT-001` `MC-ACT-002` `MC-SELF-001` `MC-SYNC-002` | 自营原品存在且无当前活动关系 | 发送 `ACTIVE_CREATE` + `ITEM_CHANGE` 新增消息 | 活动关系、活动品主表、`restrictSign`、Redis、ES、营销和订单结果消息 | 创建活动品，`restrictSign=1`，必要投影一致，两个结果消息均包含原品和新活动品 ID |
| MC-V-002 | 三方活动品新增 | `MC-ACT-001` `MC-ACT-002` `MC-THIRD-001` `MC-SYNC-002` | 三方原品存在且无当前活动关系 | 发送 `THIRD_ACTIVE_CREATE` + `ITEM_CHANGE` 新增消息 | 与 MC-V-001 相同，并检查三方相关投影 | 创建活动品，`restrictSign=0`，三方必要投影一致 |
| MC-V-003 | 主活动信息更新 | `MC-ACT-001` `MC-CONS-001` | 活动已有多个活动品关系 | 发送 `MAIN_INFO` | 活动名、起止日期、时间戳；商品数据是否被无关改写 | 同一活动 ID 和类型的关系主信息更新，未声明商品维度不被主动处理 |
| MC-V-004 | PRICE_ONLY | `MC-ACT-001` `MC-CONS-001` | 原品已存在活动关系，三个业务字段非 null | `insertItemStoreId[].itemStoreId` 携带原品 ID，发送 `mqType=256` | 原品到活动品映射、Kafka Topic/`es_id`、`min_activity_price`、`max_activity_price`、`is_hide_store`、本服务 DB/Redis 调用链 | `es_id` 使用映射后的活动品 ID；自营到 `jzzc-item-base`、三方到 `jzzc-item-thirdinfo`；三个业务字段透传且供应商隐藏不代表上下架；不进入本服务 DB 和 Redis 写链；关系查询不额外过滤删除态；发送返回不等于搜索生效 |
| MC-V-005 | 原品同步多个活动品 | `MC-SYNC-001` `MC-COMP-001` | 一个原品关联两个有效活动品 | 触发一个 `MultipleCodeSyncApiImpl.syncXxx` | 聚合消息 `types`、两个活动品的目标投影 | 两个活动品都执行声明投影，不执行未声明维度 |
| MC-V-006 | 售罄 | `MC-SOLD-001` `MC-SYNC-002` | 有效活动品 `activeState=0` | 发送 `SOLD_OUT` | DB 状态、缓存、ES、营销结果 | 有效活动品变为 `1`，相关投影反映售罄 |
| MC-V-007 | 恢复且包含删除态关系 | `MC-SOLD-001` | 一个有效售罄活动品和一个删除态活动品 | 发送 `RECOVER_FROM_SOLD_OUT` | 两条活动关系是否都进入 Handler | 仅有效活动品恢复为 `0`，删除态活动品保持不变 |
| MC-V-008 | 整体逻辑删除超过一批 | `MC-DEL-001` `MC-CONS-001` | 活动有 501 条未删除关系 | 发送 `DELETE_ACTIVITY` | 分页扫描、DB 删除态、Redis Set 实际成员、ES | 按500条游标批次尝试所查未删关系；正常处理核对正向 SREM 实际移除数与DB/ES，反向Key保留；不因序列化层数预判残留，单条失败或并发变化单独记录；未执行运行验收 |
| MC-V-009 | 物理删除与历史缓存补偿 | `MC-DEL-002` `MC-CONS-001` | 已逻辑删除且达到保留期的数据；另有 `item_store_info_active_del` 历史审计记录、原品和未删除活动品保护样本 | 执行物理删除 Job 并消费 `mqType=128`；再人工执行 `cleanupPhysicalDeletedActiveCacheJobHandler`（`{}` 和合法 `batchSize`） | 关系和各派生表、`ITEM_ACTIVE_DEL`、ES 备份与删除、目标活动品价格/库存/医保三类 Redis 投影、历史键集游标、Job 汇总和失败日志 | `PHYSICAL_DEL` 不退回普通逻辑删除，保留删除标记；仅按活动品 ID 在当前线程按价格、库存、医保顺序清理三类 Redis 投影，不处理限购或禁售/可售共享 Hash。历史记录全量有界分页，空 Key / 重复执行成功；单维度失败继续后续维度和记录，Job 成功摘要列出失败活动品和维度。 |
| MC-V-010 | 重复消息 | `MC-ACT-001` `MC-CONS-001` | 首次新增已成功 | 重复发送相同新增消息 | 是否查询已有活动关系、是否生成第二个活动品 | 走已有关系更新路径，不生成重复活动品；外围消息按当前代码行为记录并核验 |
| MC-V-011 | 事务段失败 | `MC-SYNC-002` `MC-ACT-002` | 在事务 Handler 构造可复现异常 | 消费创建或更新消息 | 事务回滚、后三段、结果消息 | `handActive=false`，后三段和结果消息不执行 |
| MC-V-012 | 非事务段失败 | `MC-SYNC-002` `MC-CONS-001` | 事务段成功，非事务 Handler 有异常逃出自身方法 | 消费创建或更新消息 | 非事务链余项、Redis、ES、结果消息 | 共享外层 catch 记录失败，Redis 与 ES 阶段被跳过；`handActive` 仍可能返回 true 并发送结果消息，任务必须标记待补偿 |
| MC-V-013 | Redis 失败 | `MC-SYNC-002` `MC-COMP-002` `MC-CONS-001` | DB 正确，Redis 正向集合写入失败 | 正常消费后执行 Redis 修复 | DB 关系、正向集合、反向映射 | 修复后仅确认指定原品的正向集合与 DB 一致；反向映射不由该修复方法维护，必须单独核验 |
| MC-V-014 | ES 失败 | `MC-SYNC-002` `MC-COMP-001` `MC-CONS-001` | DB 和 Redis 正确，ES Handler 失败 | 按缺失 ES 类型重放 | ES 文档和未声明投影 | ES 恢复，未声明 DB/Redis 维度不被补偿流程主动扩大 |
| MC-V-015 | RocketMQ 自动重试 | `MC-SYNC-001` `MC-CONS-001` | 聚合消费者首次抛出异常 | 重新消费消息 | `reconsumeTimes`、最终投影 | 未达最大次数时抛异常触发重试；成功后核验必要投影 |
| MC-V-016 | 最大重试耗尽 | `MC-CONS-001` | 消息持续失败直到最大次数 | 再次消费 | 最大重试日志、业务投影 | 仅记录日志不能视为完成，必须创建人工或 Job 补偿记录 |
| MC-V-017 | Redis 关系 DB 为空 | `MC-COMP-002` | DB 查询无关系但 Redis 仍有旧集合 | 执行 Redis 关系修复 | Redis Key | 当前代码直接返回且不会清 Key；将该场景标记为潜在冲突并提请确认 |
| MC-V-018 | 过期活动逻辑清理 | `MC-DEL-001` `MC-CONS-001` | 活动结束超过当前代码缓冲时间 | 执行 `autoDeleteActiveJobHandler` | 去重键、64 消息、自营/三方 Topic | 每个活动 ID+类型只发送一次对应入口消息，消费后投影进入删除态 |
| MC-V-019 | 补偿后最终一致 | `MC-COMP-001` `MC-COMP-002` `MC-CONS-001` | 任一必要投影缺失 | 执行最小范围补偿 | 原始失败点和全部必要投影 | 原失败点恢复，全部必要投影一致，才关闭任务 |
| MC-V-020 | 自营活动品复制限购 | `MC-RESTRICT-001` `MC-SELF-001` | 自营原品有日周月限购、指定客户和有效 `item_restrict_record` | 发送 `ACTIVE_CREATE + ITEM_CHANGE` 新增消息 | 活动品 `item_restrict`、`item_restrict_cust`、`item_restrict_record`、ES、订单 Redis、`hasRestricted`、runtime 增量 MQ | DB 复制原品规则、客户关系和新限购明细；runtime MQ 包含新增 `restrict_record_id`；其他必要投影分别核验，不以 DB 成功替代 |
| MC-V-020A | 活动品营销更新同步限购 | `MC-RESTRICT-001` `MC-SYNC-002` | 活动品已存在旧 `item_restrict_record`，原品存在当前有效新限购明细 | 发送同活动关系的营销更新消息 | 活动品 `item_restrict`、`item_restrict_record`、runtime 增量 MQ | `ItemRestrictHandler#update` 同步旧限购和新限购明细；`restrictSign=1` 时旧行失效并复制原品当前明细，MQ 包含旧 ID 和新 ID；`restrictSign=0/3` 时不重建并广播旧 ID |
| MC-V-021 | 三方活动品隔离限购 | `MC-RESTRICT-001` `MC-THIRD-001` | 三方原品存在限购和新限购明细 | 发送 `THIRD_ACTIVE_CREATE + ITEM_CHANGE` 新增消息 | 活动品限购旧表、新 `item_restrict_record`、runtime MQ | `restrictSign=0`，活动品不新增 `item_restrict`、`item_restrict_cust` 或 `item_restrict_record`，不发送新明细 runtime 增量 MQ |
| MC-V-022 | 原品限购变更 | `MC-RESTRICT-001` `MC-SYNC-001` | 自营或合营原品关联两个有效活动品，原品存在当前有效新限购明细 | 新增或修改原品限购 | 聚合 `types`、活动品 DB、ES、订单 Redis、`hasRestricted`、`item_restrict_record`、runtime MQ | `UPDATE_DB_ITEM_RESTRICT`、`UPDATE_DB_ITEM_RESTRICT_RECORD`、`UPDATE_ES_ITEM_RESTRICT`、`UPDATE_REDIS_ITEM_RESTRICT` 四种投影类型全部执行；两个活动品与原品新规则一致，runtime MQ 包含旧失效 ID 和新 ID |
| MC-V-023 | 原品限购删除 | `MC-RESTRICT-001` `MC-CONS-001` | 自营或合营原品和活动品都存在旧限购与新限购明细 | 删除原品限购并触发聚合同步 | 活动品 DB、ES、订单 Redis、`item_restrict_record`、runtime MQ | 旧限购 DB 投影删除活动品 `item_restrict` 和客户关系；新明细失效活动品旧 `item_restrict_record` 并广播旧 ID；ES 旧限购字段和订单 Redis 需分别核验，不能只按 DB 删除成功判定完成 |
| MC-V-024 | 三方历史限购清理 | `MC-RESTRICT-001` | 三方活动品遗留 `item_restrict`、客户关系或 `item_restrict_record` | 原品限购触发聚合同步 | 活动品主记录、客户关系、新限购明细 | 当前代码删除客户关系后返回，主记录可能保留；新明细不对三方原品重建；记录为历史兼容风险并提请确认 |
| MC-V-024A | 原品主表缺失限购投影 | `MC-RESTRICT-001` `MC-CONS-001` | 原品限购变更消息无 `storeId`，且原品 `item_store_info` 已查不到 | 原品限购触发聚合同步 | 活动品旧限购、新限购明细、runtime MQ | 旧限购和新限购明细共用三方原品判断；原品主表缺失按三方/不覆盖处理，不从原品重建活动品限购投影 |
| MC-V-024B | 新限购明细历史软删膨胀 | `MC-RESTRICT-001` `MC-CONS-001` | 活动品存在大量历史软删 `item_restrict_record`，并有 1001 条当前有效旧明细 | 原品限购变更或营销更新触发 `updateDBItemRestrictRecord` | 查询过滤条件、逻辑删除批次、runtime 增量 MQ、补偿查询 | 正常更新只查询 `is_delete=0` 的旧 ID，逻辑删除和广播按 500 条分批且覆盖 1001 条；历史软删 ID 不进入本次更新，但补偿入口仍可查询并重放全部历史 ID |
| MC-V-025 | 自营活动客户限制 | `MC-LIMIT-001` `MC-SELF-001` | 原品 ES 含可解析的禁销客户小类 | 活动品以 `limitSaleSign=3` 新增或更新 | `item_active_limit.limit_type`、客户范围、Kafka ES 消息 | 写入 `limit_type=1`，客户小类和大类映射正确，ES 与表一致 |
| MC-V-026 | 三方活动客户限制 | `MC-LIMIT-001` `MC-THIRD-001` | 三方原品 ES 含可解析的禁销客户小类 | 三方活动品以 `limitSaleSign=3` 新增或更新 | 三方客户类型映射、`limit_type`、ES | 使用三方映射并写入 `limit_type=2`，不能复用自营映射结果 |
| MC-V-027 | 活动限销从 0 切换到 1 或 2 | `MC-LIMIT-001` | 活动原为无限销且有多个活动品 | 发送 `LIMIT_SALE`，新值为 `1` 或 `2` | 活动关系、活动扩展、`item_active_limit`、`LIMIT_SALE_TO_ES` | 更新标记，清理旧活动客户限制，全部活动品限销 ES 更新 |
| MC-V-028 | 活动限销从 3 切换到 1 或 2 | `MC-LIMIT-001` `MC-CONS-001` | 活动品已有 `item_active_limit` | 发送 `LIMIT_SALE` 非零值互转消息 | 边界判断、旧表记录、ES | 当前代码可能不删除旧 `item_active_limit`；发现残留时标记未完成并补偿 |
| MC-V-029 | 重复 limitSaleSign=3 | `MC-LIMIT-001` `MC-CONS-001` | 活动品已有活动客户限制 | 重复消费相同 `LIMIT_SALE` 消息 | `item_active_limit` 记录数和 ES | 不应出现重复有效记录；当前代码无明确幂等证据，必须以 DB 实查结果判定 |
| MC-V-030 | 活动品删除清理活动客户限制 | `MC-LIMIT-001` `MC-DEL-001` `MC-DEL-002` | 活动品存在 `item_active_limit` | 分别执行逻辑删除和物理删除 | `item_active_limit`、ES 限销字段 | 表记录被删除，ES 不再保留已删除活动品的客户限制 |
| MC-V-031 | 聚合入口真实执行归属 | `MC-ENTRY-001` `MC-SYNC-001` | 从 cc Dubbo `syncXxx` 发起原品投影 | 跟踪到聚合消息消费 | cc `ItemStoreCreateApiImpl`、consumer `ItemStoreCreateApiImpl` | 不以 cc 已废弃空实现为终点，实际由 consumer 反射调度声明投影 |
| MC-V-032 | Redis 无活动品关系 | `MC-SYNC-001` | 原品 Redis 正向关系集合为空，分别准备 DB 无关系与 DB 有关系两组 | 调用任一 `syncXxx` | 缓存、DB、聚合 Topic | 两组均返回成功且不发聚合消息；DB 有关系时应识别缓存缺失，不能判定没有投影目标 |
| MC-V-033 | 活动品到原品关系查询 | `MC-ENTRY-001` `MC-COMP-002` | Redis 存在活动品到原品关系 | 分别调用 CC Dubbo 与前台本地单个、批量查询入口 | 返回映射、Redis Key、写入链和补偿链 | 两侧均从 `ITEM_ACTIVE_ORIGINAL_RELATION` 返回原品映射，不触发写入或补偿；前台批量超过 5000 条时返回空结果并告警 |
| MC-V-034 | 事务链中 Redis 不回滚 | `MC-SYNC-002` `MC-CONS-001` `MC-COMP-002` | 事务链执行到第 8 个 Handler（Redis 关系写入）后第 9 个 Handler 抛异常 | DB 事务回滚后分别检查关系与修复入口 | Redis `ITEM_ORIGINAL_ACTIVE_RELATION` 和 `ITEM_ACTIVE_ORIGINAL_RELATION`、关系查询结果 | Redis不随DB回滚。`refreshRedisActiveRelation`只对查询有结果的原品重建正向集合；DB无对应关系时不会清旧Key，反向映射也不维护。此类残留须保留证据并单独处置，不能记作该修复入口已恢复 |
| MC-V-035 | 三方品库存/价格 Handler 执行 | `MC-SYNC-002` | 三方原品创建消息 | 非事务链 `ItemStorageHandler` 和 `ItemStorePriceHandler` | Handler 是否执行（`businessModel=3`） | 三方品执行库存和价格 Handler；自营和合营品跳过 |
| MC-V-036 | 自营品库存/价格 Handler 跳过 | `MC-SYNC-002` | 自营原品创建消息 | 非事务链 `ItemStorageHandler` 和 `ItemStorePriceHandler` | Handler 是否执行（`businessModel=1`） | 自营品跳过库存和价格 Handler；不写入 `item_storage` 和 `item_store_price` |
| MC-V-037 | 物理删除审计备份 | `MC-DEL-002` | 已逻辑删除的活动品关系 | 执行物理删除 | `item_store_info_active_del` 备份表 + `item_store_info_active` 主表 | 先写入备份表（含 `delTime`），再物理删除主表记录；ES 文档先备份再删除 |
| MC-V-038 | 原品不存在静默跳过 | `MC-ACT-002` `MC-SYNC-002` `MC-CONS-001` | 原品 DB 不存在，分别准备新增与已有活动品 ID 的更新/恢复 | 调用 `handActive`（非 DELETE/PHYSICAL_DEL） | 四阶段执行、返回值、结果消息 | 直接返回 true 且四阶段不执行；新增 ID 为空不发结果，更新/恢复有 ID 时仍可能发营销结果，不代表处理完成 |
| MC-V-039 | Listener 重试耗尽 | `MC-CONS-001` | 自营消息持续抛异常，前次可能已有部分写入 | `reconsumeTimes == 3` | 日志、残缺投影、Broker 配置 | 本地仅记日志并返回；不能假定 DB/Redis/ES 无变化；创建/删除应重放对应营销消息，已存在活动品的指定维度可用 fixSyncActiveInfo 补偿 |
| MC-V-040 | 活动品限销 btwob 特殊过滤 | `MC-LIMIT-001` | 原品有 btwob 禁销，活动品 `limitSaleSign=1` | 限销 ES 同步（`ItemLimitSaleListener`） | ES 中 btwob 禁销字段 | `limitSaleSign=1` 或 `2` 的活动品复制 btwob 禁销；额外从 `item_active_limit` 追加活动品自身客户限销 |
| MC-V-041 | 限购客户阈值切换 | `MC-RESTRICT-001` | 原品限购关联客户数 >= 500 | 限购同步到 ES（`SyncRestrictToEsListener`） | ES 中 `custIds` 和 `isCustRef` 字段 | 不在 ES 存储客户 ID 列表，改为 `isCustRef=true`，运行时查 DB |
| MC-V-042 | 三方结果日志前缀回归 | `MC-THIRD-001` `MC-ACT-002` | 三方结果发送缺少活动品 ID 或发送抛异常 | 分别调用营销和订单结果发送方法 | 日志前缀、级别、是否发送 | 当前均为三方前缀；缺 ID 记录 warn 并返回，发送异常记录 error；历史自营前缀问题已修复 |
| MC-V-043 | 三方活动品继承原品核心证照门禁 | `MC-SHELF-001` `SS-SHELF-007` | 三方原品分别处于正常、关店、核心证照缺失、注销状态 | 创建三方活动品 | 原品 `thirdPutOnCheckV2`、活动品渠道状态、活动关系及 DB/Redis/ES/MQ 投影 | 正常时按既有条件上架；异常时活动品保持下架/待上架，但活动关系及其他必要投影继续，不写动态不可上架原因 |
| MC-V-044 | 特价活动品独立上架门禁与上下架 | `MC-SHELF-001` `MC-SELF-001` | 自营原品存在，特价活动新增消息（`activeType=10`），原品分别处于上架门禁通过与未通过场景 | 消费自营特价活动新增消息 | `createDBStoreInfo` 渠道状态、事务内上下架记录复制、非事务链末尾 `ItemAutoOnShelftHandler#create → autoOnShelf` 调用 `putOnCheckV2` 原品门禁校验、`updateShelfStatus` 上下架、活动关系及必要投影 | 渠道初始置空且为待上架；门禁通过则更新为已上架（`PUT_ON`，B2B渠道）；门禁未通过则更新为下架（`TAKE_DOWN`，`MANUAL_OTHER_STOP`）；活动关系与其余必要投影正常完成 |
| MC-V-045 | 自动上架异常不回滚创建事务 | `MC-SHELF-001` `MC-SYNC-002` | 三方或特价活动品的创建事务已完成，校验或上下架更新抛异常 | 执行非事务链末尾 `ItemAutoOnShelftHandler#create` | error 日志、活动关系和主表、Redis/ES 后续阶段、实际上下架状态 | Handler 捕获异常，已完成的创建事务不回滚；后续阶段仍可执行，不能据此判定已上架或已执行下架；按必要投影定位补偿 |

| MC-V-046 | Listener 标签校验局部返回 | `MC-ACT-001` | 店铺分组中有非空商品对象但 activityLabelItemId 为空，总量未超限 | 自营和三方 Listener 消费 | 告警、lambda 返回与后续入口 | 告警只退出当前分组校验；不得断言整条消息被拒绝，应检查后续业务是否进入 |
| MC-V-047 | 自动上架更新响应未检查 | `MC-SHELF-001` | 原品校验通过，但更新接口返回 0 或失败响应而未抛异常 | autoOnShelf 调用更新接口 | 更新响应、实际渠道状态、后续阶段 | 当前调用方不检查响应，仍可返回 true；必须回查实际状态，不能由返回值确认已上架 |

## 执行记录要求

### 注册证审核解除不可售

| 编号 | 场景 | 关联规则 | 前提 | 动作 | 观察点 | 预期结果 |
|---|---|---|---|---|---|---|
| MC-V-048 | 审核单品/批量解除不可售 | `MC-SYNC-001` | 原品已解除注册证不可售，存在活动关系 | 人工审核成功后提交事务；另验 OCR 成功共用回调 | 原品 storage MQ、活动品聚合 MQ 的原品 ID 和 types、活动品 DB/Redis | 提交前不发送；提交后每个目标原品各一份可售消息和聚合消息，types 先 DB 后 Redis；实际活动品状态与原品剩余不可售一致 |
| MC-V-049 | 审核事务回滚/未解除 | `MC-SYNC-001` | 原品事务回滚，或批量查询无匹配，或审核单/证照缺失 | 执行相应分支 | 事务同步回调、两类消息 | 不通知活动品解除，不发送本次可售刷新消息 |
| MC-V-050 | 原品解除注册证后仍有平台不可售 | `MC-SYNC-001` | 原品 type=2 已删除、type=1 保留，活动品残留旧记录 | 消费不可售聚合消息 | 活动品 item_store_forbid_record 与 is_enable_sale | 先按原品有效记录重建活动品，不保留旧注册证记录；平台不可售继续生效，缓存不能强制可售 |

2026-09-14 修复任务理解：生命周期为原品审核解除不可售后的活动品同步；修改仓库仅 `item2/jzt-item-cc`，沿用 consumer 现有 DB/Redis 投影。不修改审核分支、解除范围、活动关系和投影覆盖语义。必要结果为原品提交后通知、活动品 DB 及 Redis 一致；消息异常与关系缓存缺失按 `MC-SYNC-001`、`MC-COMP-001` 处理。本地验证证据见 [注册证不可售同步回归](../../qualification-compliance/verification/registration-forbid-sync-2026-09-14.md)，运行环境结果未验证。

每次验证至少保存：

- 输入消息或 Job 参数。
- 原品、活动品、活动 ID 和店铺 ID。
- 命中的规则编号。
- DB、Redis、ES 和消息观察结果。
- 是否执行补偿及补偿输入。
- 最终一致性结论。

不能访问某个外部系统时，应明确标记“未验证”，不能用其他投影结果推断其成功。

### 2026-09-12 删除关系口径复核

本轮通过 GitNexus 与当前源码复核 `MC-DEL-001`、`MC-DEL-002`：创建/删除序列化层级一致，逻辑删除执行正向 SREM，反向 Key 删除语句被注释；物理删除写 `ITEM_ACTIVE_DEL` 标记，不补做正向 SREM。保留现有案例的各投影观察点，清理生命周期中已驳回序列化风险的旧解释。未运行 Java 测试、Redis 实测或 DB/ES/MQ/Job 验收，案例结果不能据此标为通过。命令与审校证据见 [治理证据目录](../../../governance/2026-09-12-dev2/evidence/multiple-code/)。

## 2026-09-19 增补审校场景

本轮只做源码/文档核验，以下用例未执行；保留此前所有案例与结果边界。

| 编号 | 场景 | 关联规则 | 前提 | 动作 | 观察点 | 结果 |
|---|---|---|---|---|---|---|
| MC-V-051 | 合营特价门禁及响应未检查 | `MC-SHELF-001` | businessModel=2，activeType=10 | validIds非空/空/空响应/更新返回0 | putOnCheckV2、更新请求、实际渠道状态 | 请求与最终状态分开，测试未执行 |
| MC-V-052 | 关系重建空列表与部分缺失 | `MC-COMP-002` | 服务直接空列表或Job空参数/含无关系原品 | 对照查询条件与分组delete/SADD | SQL范围、未返回原品旧key、反向key | service空列表无in；Job空参无调用；测试未执行 |
| MC-V-053 | 历史清理并发边界 | `MC-DEL-002` | 计数后历史行新增/删除 | 按原count页上限扫描 | 游标、页数、遗漏/新增记录 | 不是一致快照证明，测试未执行 |
| MC-V-054 | 区间限购复制与订单合同 | `MC-RESTRICT-001` | timeRangeCount有值/空，endDate为空/过期/未来 | 复制SQL及HasRestricted事件处理 | 活动明细、八字段、timeRangeCountList | 按DB CURRENT_DATE筛选复制；订单写入需外部证据，测试未执行 |

## 2026-09-21 商品裂变实现验证

以下仅记录隔离测试，未把模拟事务/消息请求当作真实环境交付。

| 编号 | 场景 | 关联规则 | Given | When | 观察点 | Then |
|---|---|---|---|---|---|---|
| MC-V-055 | 顺序创建、有效规则防重、原ID重试/碰撞 | MC-SYNC-002 | 相应历史验证场景 | 查看原任务测试记录（本轮未重跑） | ProductFissionCreatePipelineTest / CreateMQListenerTest | DB/MQ待验 |
| MC-V-056 | type2初始待上架及原因清理预期（渠道已修复置1并清渠道原因，主表原因与ES异步结果待验） | MC-SHELF-001 | 相应历史验证场景 | 查看原任务测试记录（本轮未重跑） | 历史测试记录不能作为当前通过证据；源码差异见MC-V-065 | 实际投影待验 |
| MC-V-057 | 规则提交后读最新值、持锁等待Kafka确认 | MC-SYNC-002 | 相应历史验证场景 | 查看原任务测试记录（本轮未重跑） | ProductFissionRuleEsSyncServiceTest | Kafka/Logstash顺序及无upsert待验 |
| MC-V-058 | 专属删除状态竞争及精确关系清理 | MC-DEL-001 | 相应历史验证场景 | 查看原任务测试记录（本轮未重跑） | ProductFissionDubboServiceTest / DeleteTest | 真事务/Redis/ES待验 |
| MC-V-059 | 原品扩散保留type2身份，聚合入口原样传递；两条主表方法无有效规则过滤，缺失扩展补建见MC-V-066 | MC-SYNC-001 | 相应历史验证场景 | 查看原任务测试记录（本轮未重跑） | 两仓ProductFissionPropagationTest | 实际事件投影待验 |
| MC-V-060 | 风险下架、成本独立判断、禁止跟随上架 | MC-SHELF-001 | 相应历史验证场景 | 查看原任务测试记录（本轮未重跑） | 本人范围外：相关服务及专项测试已撤回 | 协作验收待提供，不计为当前本地覆盖 |

## 商品裂变 Web 鉴权职责补充（2026-09-21）

| 案例 | 关联规则 | 输入与操作 | 预期与验证边界 |
| --- | --- | --- | --- |
| 网关上下文操作人透传 | MC-ENTRY-001 | 登录员工店铺与请求店铺不同，请求已经网关授权；创建/修改/删除 | Web 不重新比较店铺，操作人 ID/姓名来自 AuthTokenContext；商品归属仍由业务链核验 |
| 查询无需操作人上下文 | MC-ENTRY-001 | 清空本地 AuthTokenContext，调用 query | 真实 Web 服务仅向 remote 传递 activeId，CC 按商品记录取得 storeId 并验证规则及原品归属，返回结果；不代表网关允许匿名请求 |

执行结果见 `specs/021-product-fission-zy/verification/gateway-auth-boundary.md`；网关实际拦截需部署联验。

### 商品裂变删除沿用历史 Redis 逻辑（2026-09-21）

关联规则 MC-DEL-001：事务成功后使用实际活动三字段构造成员，通过 raw SREM 移除正向关联；保留反向 Key，不扫描或重建 Set。局部单测核对删除字节与创建路径 GenericFastJsonRedisSerializer 的输出一致，Redis 失败仍尝试 ES 通知。执行结果见 `specs/021-product-fission-zy/verification/legacy-delete-redis.md`，真实 Redis/ES 联验未执行。

### 聚合入口撤回规则过滤（2026-09-21）

关联规则：MC-SYNC-001。混合 type1/type2 目标或仅 type2 目标到达 Consumer 聚合入口时，按事件 types 原样调用下游，不查询规则、不改写目标集合、不因规则失效提前返回。`ProductFissionPropagationTest#dispatcherPreservesTargetsAndDelegatesWithoutRuleFiltering` 验证该边界；下游属性同步的类型、activeId、独立状态及局部有效性检查仍由原测试覆盖。验证结果见 `specs/021-product-fission-zy/verification/us2-propagation.md`；不代表真实 MQ/Redis/ES 联验。


## 2026-09-21 增量复核新增场景（未执行）

| 编号 | 场景 | 关联规则 | Given | When | 观察点 | Then |
|---|---|---|---|---|---|---|
| MC-V-061 | 按活动类型 DB 反查 | `MC-ENTRY-001` | 不可变列表含 null/重复 ID，另准备超过5000条、空activeType及删除态关系；调用 batchGetOriginalItemStoreIdDB | 执行该场景指定操作（本轮未执行） | 源码与目标投影 | 合法列表去重且不修改原入参；越界返回空；按类型查询但不排除删除态，不能作为有效关系判定 |
| MC-V-062 | 物理删除价格规则 | `MC-DEL-002` | 目标有有效或失效价格规则；进入 PHYSICAL_DEL，再模拟规则SQL异常 | 执行该场景指定操作（本轮未执行） | 源码与目标投影 | 按活动品 ID 清理，零行不报错；SQL异常使事务失败且后三阶段不执行，真实回滚及投影待验 |
| MC-V-063 | type2 后置失败后重投 | `MC-SYNC-002` `MC-CONS-001` | DB事务成功、后置阶段逃出异常；重投消息时已有有效规则 | 执行该场景指定操作（本轮未执行） | 源码与目标投影 | 首次记录残缺投影；重投在查询有效规则后返回，不重跑后置阶段，不发送营销/订单结果 |
| MC-V-064 | type2 与旧类型归一 | `MC-SYNC-002` | 旧消息类型缺失/显式null，新消息type2，非法0/3；调用tran | 执行该场景指定操作（本轮未执行） | 源码与目标投影 | null归一1，合法2保留；非法类型进入Handler前抛异常；type1不写价格规则 |

以上是本轮定义的验证场景，未执行 Java 测试或 DB/Redis/ES/MQ 联验。既有 MC-V-055 至 MC-V-060 为其他任务的历史验证记录，不代表本轮已重新运行，MC-V-056/059 的当前源码差异已由用户确认按事实记录并保留待办。

| 编号 | 场景 | 关联规则 | Given | When | 观察点 | Then |
|---|---|---|---|---|---|---|
| MC-V-065 | type2 初始投影差异 | `MC-SHELF-001` `MC-CONS-001` | 原品已上架且存在历史停售原因；创建type2 | 执行该场景指定操作（本轮未执行） | 源码与目标投影 | 主表初始待上架但保留原因；type2复制渠道已改待上架并清渠道原因，创建ES请求仍移除状态字段；后续DataX/Kafka结果待联验，局部单测见MC-V-067 |
| MC-V-066 | 聚合补建扩展空 QO | `MC-SYNC-001` `MC-CONS-001` | 原品扩展存在、目标部分扩展缺失；以UPDATE_DB_ITEM_STORE_INFO_EXT聚合投影 | 执行该场景指定操作（本轮未执行） | 源码与目标投影 | 空QO缺陷已修复：补建身份及机构取各目标主表，成功后继续余下types；目标主表缺失或DB异常仍外抛且可能先有部分写入，专项用例见MC-V-068 |

## type2 渠道初始化修复（2026-09-21）

| 编号 | 场景 | 关联规则 | Given | When | 观察点 | Then |
|---|---|---|---|---|---|---|
| MC-V-067 | 仅裂变品重置全部复制渠道 | `MC-SHELF-001` | 原品B2B已上架、智药通已下架且带历史原因，目标包含type2与type1 | 真实Handler调用真实MinApi，Mock Mapper，使用生成的MapStruct转换器 | batchInsert入参、原品对象、返回及异常 | type2两渠道均待上架/原因0/空说明，type1及原品不变；缺省旧类型、无渠道、空目标与插入失败边界保持；执行结果见[修复记录](fission-channel-waiting-2026-09-21.md) |

## 聚合扩展补建修复（2026-09-21）

| 编号 | 场景 | 关联规则 | Given | When | 观察点 | Then |
|---|---|---|---|---|---|---|
| MC-V-068 | 空QO扩展补建及创建兼容 | `MC-SYNC-001` | 原品扩展存在，type1/type2目标扩展全缺失或部分已有 | 真实聚合反射传null并执行后续主表投影；另测非空创建QO/缺失目标主表 | 扩展insert/update字段、执行顺序与异常 | 按目标主表补齐类型/活动ID/机构，保留已有扩展身份，后续投影可继续；创建归一不变，目标主表缺失明确失败；6项专项单测通过，见[记录](fission-extension-null-qo-2026-09-21.md) |

## 责任链启动顺序修复（2026-09-22）

| 编号 | 场景 | 关联规则 | Given | When | 观察点 | Then |
|---|---|---|---|---|---|---|
| MC-V-069 | 启动即消费与组装失败 | `MC-SYNC-002` | 最小 Spring 容器先注册处理服务，再注册链配置；业务操作 Mock，链连接和遍历真实执行 | 服务初始化后立即依次调用四阶段；另模拟链连接异常 | 全部 Handler 调用顺序、初始化异常、消费执行次数 | 四条链按9/16/2/4完整执行；组装异常时不执行任何业务操作；见[验证记录](../../../../specs/021-product-fission-zy/verification/handler-startup-order-2026-09-22.md)，不代表真实MQ/事务/投影验收 |

## 2026-09-22 仅调价字段合同验证补充

以下是 MC-V-004 的细化断言，均为待执行的合同/运行验证，不新增“已通过”结果：

- 正常值：分别使用自营/三方及普通/特价入口；原品 ID 映射为活动品 `es_id`，核对 `min_activity_price`、`max_activity_price`、`is_hide_store` 与输入一致，`activityLabelItemId` 不进入仅调价 Map，无关搜索字段保留。
- 空值：逐个令三字段为 null；观察实际 JSON 和 ES 旧值，不能预设清空或归零。另验空商品对象、空原品 ID、关系不存在时的跳过行为。
- 路由：自营 `jzzc-item-base`、三方 `jzzc-item-thirdinfo`；记录实际 `es.itemStoreSearch.index` 配置、消息 key 和活动品 ID。
- 完成：区分发送调用返回、Broker 确认、下游消费和实际搜索回查；模拟异步发送失败，核验观测与受控营销消息重放，不能把原品聚合补偿当成恢复成功。

本轮沿用 [仅调价案例验证记录](../../../experiments/multiple-code-understanding/price-only-case/validation.md) 的两条已通过隔离测试：它们只覆盖自营空对象过滤与三方经营模式，不覆盖本段完整 JSON、空值及真实 Kafka→ES→搜索。字段合同见 [MC-ACT-001](../rules/MC-ACT-001.md#仅调价字段合同)。

## 上架列表复制按钮（2026-09-22）

| 编号 | 场景 | 关联规则 | Given | When | 观察点 | Then |
|---|---|---|---|---|---|---|
| MC-V-070 | 列表按钮与创建准入一致 | `MC-ENTRY-001` `POOL-TAB-001` | 当前商品事实分别满足/不满足每项准入条件，含新维护价V2、规则、库存和DB/ES状态 | 调用真实Web准入及按钮服务、列表Controller；Mock远程查询 | showCopyButton、创建拒绝、分页、调用次数和机构库存组织 | 同一事实得到一致结果；上架Tab才显示；按店铺/200分批，失败批次false；CC按机构配置查询本级库存；见[实施记录](../../../../specs/021-product-fission-zy/verification/copy-button.md)，真实中间件与时延待验 |

### 2026-09-22 发布前增量复核

MC-V-069 对当前源码组合重新执行启动顺序、裂变编排、Listener及自营/三方价格路径的5类11项隔离测试，全部通过；记录见 [发布收敛记录](../../../experiments/multiple-code-understanding/release-closure/README.md)。本次包含当前 `activityLabelItemId="0"` 赋值的编译与编排回归，不将旧报告中的临时编辑描述当作当前构建状态。

MC-V-070 补充 SQL 断言：有效新维护价 V2 仅检查未删、erp_status=1、结束时间晚于now和价格大于0，不附加开始时间门禁；需要以未来开始/已过期/零价样本核验真实数据库结果。该补充为当前源码合同，数据库用例尚未执行。MC-V-008、MC-V-065、MC-V-067、MC-V-068 的原有结果和运行验证边界保持不变。
