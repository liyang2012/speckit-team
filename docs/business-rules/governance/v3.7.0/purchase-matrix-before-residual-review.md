# 限购生命周期验证矩阵

2026-09-19按当前源码修订，保留原PR-V-001～081编号并新增082～091。所有场景本轮未执行；历史隔离测试记录保留原记录，不能冒充当前业务验收。已删除合同/任务的原用例改为当前边界和替代待办。表中预期并非风险接受或运行完成证据。

| 案例 | 场景 | 规则 | 数据/触发 | 入口 | 观察项 | 当前源码预期 | 本轮执行状态 |
|---|---|---|---|---|---|---|---|
| PR-V-001 | 无需审核直接生效 | `PR-QUOTA-001` | 当前经营类型关闭限购审核 | 新增每日额度 | - | 主表、变更日志、订单 Redis、ES、`hasRestricted=1` |
| PR-V-002 | 需要审核等待生效 | `PR-QUOTA-001` | 当前经营类型开启限购审核 | 提交限购变更 | - | 只新增待审核记录，审核前原规则保持不变 |
| PR-V-003 | 全客户额度限购 | `PR-QUOTA-001` | 未配置区域、类型、客户和标签 | 任意客户查询 | - | 返回完整额度限购 |
| PR-V-004 | 区域与客户类型组合 | `PR-QUOTA-001` | 同时配置区域和客户类型 | 客户只命中一项，再同时命中两项 | - | 只命中一项不生效；两项同时命中才生效 |
| PR-V-005 | 全国区域 | `PR-QUOTA-001` | 区域包含 `01` | 不同地区客户查询 | - | 区域条件均命中 |
| PR-V-006 | 指定客户独立命中 | `PR-QUOTA-001` | 区域和类型不命中，客户在关系表 | 查询限购 | - | 返回完整额度限购 |
| PR-V-007 | 客户标签独立命中 | `PR-QUOTA-001` | 客户标签与规则标签有交集 | 查询限购 | - | 返回完整额度限购 |
| PR-V-008 | 客户关系少于 500 条 | `PR-QUOTA-001` | `item_restrict_record` 客户单位明细合计 499 个客户 | 同步 ES 并查询 | - | ES 保存客户 ID，`isCustRef=true`（来源为新明细表） |
| PR-V-009 | 客户关系至少 500 条 | `PR-QUOTA-001` | `item_restrict_record` 客户单位明细至少 500 个客户 | 同步 ES 并查询 | - | ES 客户 ID 为空、`isCustRef=true`，前台旧路径回查 `item_restrict_cust`、新路径回查 `item_restrict_record` |
| PR-V-010 | 仅单笔额度 | `PR-QUOTA-001` | 只配置 `orderCount` | 保存规则 | - | `hasRestricted=1`；专项检查订单同步事件未误删 |
| PR-V-011 | 不可拆零包装取整 | `PR-STEP-001` | 大包装 `10` 不可拆零，`startNum=12` | 查询步长 | - | 有效起订量为 `20` |
| PR-V-012 | 可拆零小数最小单位 | `PR-STEP-001` | 大中包装可拆零、允许小数、`minUnit=0.25` | 查询步长 | - | 起订和增减步长使用 `0.25` |
| PR-V-013 | 步长不受客户范围影响 | `PR-STEP-001` | 客户不命中额度范围，商品配置 `startNum` | 查询限购 | - | 返回商品级起订量，不返回不适用额度 |
| PR-V-014 | 库存低于最小购买量 | `PR-STEP-001` | 有效最小数量 `5`，库存 `3` | 初始化商品状态 | - | `effectiveStatus=8` 并提示暂无法购买 |
| PR-V-015 | 删除额度限购 | `PR-QUOTA-001` `PR-STEP-001` | 同时存在额度、客户关系、`startNum` 和 `minUnit` | 批量删除限购 | - | 额度和范围清空、客户关系删除、`hasRestricted=0`；当前步长字段仍保留并记录风险 |
| PR-V-016 | 批量客户关系异步保存 | `PR-QUOTA-001` | 批量更新多个商品及客户 | 执行 `batchUpdateItemRestrictAll` | - | 主表提交后客户关系消息分批消费，关系表、变更记录和 ES 最终一致 |
| PR-V-017 | ES 无数据清理风险 | `PR-QUOTA-001` `PR-STEP-001` | ES 存在旧限购，消费者查不到 DB 限购数据 | 消费 ES 同步消息 | - | 当前不会清旧字段，场景不得判定完成，需显式补偿 |
| PR-V-018 | 订单消息与事务回滚 | `PR-QUOTA-001` | 保存过程中主事务回滚 | 主事务回滚后观察外部投影 | - | 订单同步在 `afterCommit` 经 `HasRestrictedSyncEvent` 触发，回滚不产生订单 Redis 投影；仍应回查主表、Redis 和 ES 一致 |
| PR-V-019 | `hasRestricted` 消息失败 | `PR-QUOTA-001` | 主表额度已更新 | 消费失败达到最大重试 | - | 重放消息，DB 与 ES 标记一致后完成 |
| PR-V-020 | 活动品继承限购 | `PR-QUOTA-001` `PR-STEP-001` | 原品关联需要继承限购的活动品 | 修改额度或步长 | - | 按 `MC-RESTRICT-001` 核验活动品 DB、ES 和订单 Redis |
| PR-V-021 | 三方审核前包装变更 | `PR-STEP-001` | 三方限购需要审核，同时修改包装或拆零属性 | 提交限购变更但不审批 | - | 待审核记录存在；专项检查包装主表、步长和 ES 是否已提前变化 |
| PR-V-022 | 批量减少指定客户 | `PR-QUOTA-001` | 原规则有多个指定客户，新批次移除其中一部分 | 执行 `batchUpdateItemRestrictAll` | - | 实查旧客户关系是否残留；残留时不得判定批量更新完成 |
| PR-V-023 | `AndCust` 不保存客户关系 | `PR-QUOTA-001` | 批量请求携带新客户列表 | 执行 `batchUpdateItemRestrictAndCust` | - | 主表日周月数量和范围按代码更新；客户列表只进入日志，`item_restrict_cust` 不应被误判为已更新 |
| PR-V-024 | 批量字段不对称 | `PR-QUOTA-001` `PR-STEP-001` | DTO 同时携带周次数、单笔额度、起订量和最小单位 | 分别调用三个批量方法 | - | 只更新各方法显式赋值字段；其余字段保持原值，并按入口记录验证结果 |
| PR-V-025 | 购物中心旧接口废弃 | `PR-CHANNEL-001` | 调用方仍请求 `findItemRestrict4ShoppingMall` | 调用 Web -> Service -> Dubbo -> cc | - | cc 当前返回 `null`；不得按废弃前的客户匹配语义解释结果 |
| PR-V-026 | 购物中心空响应传播 | `PR-CHANNEL-001` | cc 返回 `null`，Web Controller 仍执行 `rsp.getData()` | 调用购物中心旧接口 | - | 捕获当前空指针失败证据；不能降级为“无限购”，确认替代合同后再验收 |
| PR-V-027 | 批量采购限购开关关闭 | `PR-CHANNEL-001` | 比价规则 `purchaseLimitLtQty` 不为 `2` | 执行批量采购导入 | - | 不调用限购和订单已购量查询，不因限购规则标记失败 |
| PR-V-028 | 批量采购恰好达到日月上限 | `PR-CHANNEL-001` | 已购数量加本次数量等于日上限或月上限 | 执行批量采购限购检查 | - | 当前使用 `>=` 判失败，返回对应日或月限购失败原因 |
| PR-V-029 | 批量采购忽略其他额度维度 | `PR-CHANNEL-001` | 只配置周额度、次数额度或 `orderCount` | 执行批量采购限购检查 | - | 当前路径不比较这些字段；记录渠道差异，不误判为已覆盖 |
| PR-V-030 | 批量采购订单查询异常 | `PR-CHANNEL-001` | 订单中心查询抛出异常 | 执行批量采购限购检查 | - | 当前按零购买记录继续；回查真实已购量，确认结果前不得判定完成 |
| PR-V-031 | 按商品重发限购 ES | `PR-SYNC-001` | 指定商品 ES 限购字段错误，DB 正确 | 调用 `/schedule/initRestrictIdToEsByItemStoreId` | - | 只为传入商品发送消息；消费后 ES 与 DB 一致并保留消息证据 |
| PR-V-032 | 全量限购 ES 异步重发 | `PR-SYNC-001` | 多批历史商品需要重建 ES | 调用 `syncRestrictIdToEs` | - | 按分页批次核验消息和 ES；方法返回或异步启动不能作为全量完成证据 |
| PR-V-033 | 初始化正向 `hasRestricted` | `PR-SYNC-001` | 存在额度字段但 `has_restricted=0` | 执行 `initHasRestrictedHandler` | - | 符合过滤条件的记录更新为 `1`，Kafka 消费后 ES 同步为 `1` |
| PR-V-034 | 初始化不清理错误标记 | `PR-SYNC-001` | 额度已清空但历史 `has_restricted=1` | 执行 `initHasRestrictedHandler` | - | 当前任务不会清零；使用正常变更或专项修复后再核验 DB 与 ES |
| PR-V-035 | 直连客户关系 API 绕过投影 | `PR-SYNC-001` | 直接调用 `ItemRestrictCustApiImpl` 增删改关系 | 完成 Dubbo 调用 | - | 关系表变化不等于生命周期完成；补查变更记录、ES 和活动品投影并执行必要补偿 |
| PR-V-036 | 审核通过回调完整执行 | `PR-AUDIT-001` | 限购变更提交审核，审核人批准 | 审核通过触发 `controlSalesChange()` | - | before/after 变更日志完整；`addItemRestrict()` 实际执行；主表、客户关系、Redis、ES 全部同步 |
| PR-V-037 | 审核前置锁定防并发 | `PR-AUDIT-001` | 已有待审核限购记录 | 再次提交同一商品限购变更 | - | `isUnderReview()` 返回 true，拒绝提交 |
| PR-V-038 | 三方审核独立服务 | `PR-AUDIT-001` | 三方限购，审核开启 | 提交三方限购变更 | - | 使用 `ItemThirdChangeAuditService` 而非自营审核服务 |
| PR-V-039 | 客户关系先删后写一致性 | `PR-CUST-001` | 限购规则有旧客户列表 | 修改限购，更换为新客户列表 | - | 旧客户记录物理删除，新客户批量写入；`item_restrict_cust_change_record` 记录增删 |
| PR-V-040 | 批量操作限流触发 | `PR-CUST-001` | `custSize * itemListSize > 10000` | 调用 `batchUpdateItemRestrictAll` | - | 拒绝执行，返回限流错误 |
| PR-V-041 | 客户变更追踪导出 | `PR-CUST-001` | 限购规则经历多次客户增删 | 调用 `/export` 导出变更记录 | - | 导出内容包含操作类型、时间戳、客户信息，与 DB 记录一致 |
| PR-V-042 | 三方限购额度模型转换 | `PR-THIRD-001` | 三方限购 type=DAY_COUNT, count=100 | 保存并查询三方限购 | - | DB 中 dayCount=100，weekCount/monthCount 不受影响；前端展示为 type+count |
| PR-V-043 | 三方客户大分类映射 | `PR-THIRD-001` | 三方限购使用 custBigTypeNo | 保存限购规则 | - | Controller 直接转换客户类型中文为 custBigTypeNo 后写入 `item_restrict_cust` |
| PR-V-044 | 三方导单系数验证 | `PR-THIRD-001` | 三方限购编辑，涉及 itemRatio | 提交限购变更 | - | `checkItemRatio()` 验证通过：导单系数、包装量、起订量联动校验正确 |
| PR-V-045 | 三方导入行数上限差异 | `PR-THIRD-001` | 三方 Excel 超过 5000 行 | 上传导入 | - | 拒绝（超上限）；自营/合营 1000 行上限独立验证 |
| PR-V-046 | 删除后 start_num 残留 | `PR-CUST-001` | 限购规则有 startNum=10, minUnit=1 | 删除限购 | - | hasRestricted=0，额度和客户关系清空；但 start_num 和 min_unit 保留在 DB（已知风险） |
| PR-V-047 | 商品编码/订单号导入未进入限购数量校验 | `PR-CHANNEL-001` | 比价规则 `purchaseLimitLtQty=2`，分别使用商品编码、订单号、品名或自定义模板导入 | 调用 `matchingProducts` | - | 商品编码/订单号路径进入 `importItemByItemStoreId`，当前不调用 `getCustCartNum`；名称/自定义路径进入 `importItemByName` 并调用该方法。是否应统一执行由业务策略确认，不得把当前代码差异直接定性为缺陷。 |
| PR-V-048 | 旧路由兼容与退出 | `PR-QUOTA-001` | 新旧表可区分数据 | CC 旧开关两值，front 无旧开关 | - | CC legacy/011 按旧控制；front 稳定 011，新完整方法不受 CC 旧开关影响；本地兼容测试通过，现场待验 |
| PR-V-049 | 普通明细多规则聚合 | `PR-QUOTA-001` | 同一商品命中两条普通明细，日/月额度大小不同 | 调用新路径查询 | - | 每个额度维度取命中记录中的非空最小值，未配置维度不覆盖已有值 |
| PR-V-050 | 新额度与旧步长混合来源 | `PR-QUOTA-001` `PR-STEP-001` | 新表存在额度，旧 `item_restrict` 存在 `startNum/minUnit` | 开启新路径查询 | - | 额度来自 `item_restrict_record`，步长仍从旧表补入；两侧版本均需核验 |
| PR-V-051 | 审核回调失败事务回滚 | `PR-AUDIT-001` | 审核通过后 `addItemRestrict()` 抛异常 | 调用 `audit()` | - | 审核状态和限购 DB 一起回滚；订单事件在 `afterCommit` 发送，回滚不会产生订单 Redis 投影，回查确认无外部残留 |
| PR-V-052 | 新明细逻辑删除 runtime 收敛 | `PR-SYNC-001` | 前台 runtime 已加载目标明细 | 调用 `batchDeleteRestrictRecord()` | - | DB 逻辑删除并发送 `syncRoaringBitmap` 增量刷新；每个实例移除旧 ID 后完成，未收敛时用全量或增量广播补偿 |
| PR-V-053 | 新明细编辑失败事务回滚 | `PR-SYNC-001` | 编辑请求包含旧 ID，并在删旧或插新阶段制造异常 | 调用 `batchAddRestrictRecord()` | - | 有 `@Transactional`，异常时删旧/插新一起回滚；afterCommit 消息未发送，核验 DB 与 runtime 后按需补偿 |
| PR-V-054 | 共享 Bitmap 读写互斥 | `PR-SYNC-001` | 查询/诊断和增量访问同一 Bitmap | 并发读写及全量发布 | - | 读写互斥、同一 State 版本一致；本地测试通过，真实负载和多实例未验证 |
| PR-V-055 | runtime 核心 RocketMQ 路由 | `PR-SYNC-001` | 多个前台实例均启用新限购 runtime，生产端和消费者配置核心 RocketMQ | 分别发送全量和增量刷新消息 | - | 两个 Topic 保持生产消费一致，监听器使用 `rocketmq.core.name-server` 属性和广播模式；每个实例均收到消息并完成对应刷新 |
| PR-V-056 | 按商品增量补偿 | `PR-SYNC-001` | 已知商品的新增或逻辑删除明细可能未进入 runtime | 向 `itemRestrictRecordRuntimeIncrementRefreshByItemStoreIdsJobHandler` 传入逗号分隔商品 ID | - | 查询关联明细 ID 后每批最多 1000 条发送增量广播；每个实例按 DB 当前状态新增或移除记录并保留回查证据 |
| PR-V-057 | `hasRestricted` 聚合回写 | `PR-SYNC-001` | `item_restrict_record` 同一商品多条明细，日/周/月数量和次数、单笔数量维度不同 | 消费 `HasRestrictedSyncEvent` | - | 7 维度取非空最小值聚合，`hasRestricted` 由数量/次数维度 anyMatch 决定；旧主表 `has_restricted` 回写、Kafka `JZZC_ITEM_RESTRICT` 更新 ES、订单 Redis 同步 |
| PR-V-058 | ERP 明细导单系数换算 | `PR-THIRD-001` | ERP 同步明细，导单系数 `itemRatio=2` | 调用 `erpBatchAddRestrictRecord` | - | `orderCount = ERP 数量 ÷ 2`（FLOOR）；isInit=0 时同步咆哮位图，isInit=1 时不同步 |
| PR-V-059 | 导单系数变化重算 | `PR-THIRD-001` | 已有 ERP 来源明细，导单系数从 2 变为 3 | 触发 `ITEM_RATIO_SYNC_ERP_RESTRICT_RECORD` | - | source=1 明细按 ×2 ÷3（FLOOR）重算，先删后插；咆哮位图、active 和 ES 同步收敛 |
| PR-V-060 | updateItemRatio 经营模式限制 | `PR-THIRD-001` | 自营店铺请求修改导单系数 | 调用 `updateItemRatio` | - | 非三方拒绝：“非三方店铺不支持导单系数修改”；三方修改同步 ES 并发起重算消息 |
| PR-V-061 | 旧新增入口仅三方 | `PR-CHANNEL-001` | 自营/合营通过 ItemRestrictController /add 提交 | 调用 /add | - | 拒绝提交，提示“自营、合营请使用新的限购新增接口” |
| PR-V-062 | 新明细入口不审核 | `PR-AUDIT-001` | 审核配置开启，通过 /item/restrictRecord 新增 | 调用 `batchAddRestrictRecord` | - | 不写 item_change_audit、无 isUnderReview 检查，直接写入 `item_restrict_record`；按边界留证 |
| PR-V-063 | 新明细初始化任务 | `PR-SYNC-001` | 旧主表存在历史限购，新明细表为空 | 执行 `initItemRestrictRecordJobHandler` | - | Redis key `INIT_ITEM_RESTRICT_RECORD_JOB_HANDLER` 防重；主键游标 500/页按 restrict_type 拆分，空条件生成全客户记录，不发 MQ |
| PR-V-064 | 新明细物理清理 | `PR-SYNC-001` | 存在 `is_delete=1` 且 `update_time` 早于 N 天的明细 | 执行 `delItemRestrictRecordJobHandler` | - | 主键游标 500/页物理删除符合条件记录 |
| PR-V-065 | hasRestricted 修复入口 | `PR-SYNC-001` | 指定商品 `has_restricted` 投影错误 | 执行 `repairItemHasRestrictedJobHandler` / `syncEsItemHasRestrictedJobHandler` | - | 前者按 itemStoreId 游标 1000/页（最多 1000 页）重发聚合事件，后者按 restrictId 游标重发 ES 同步；逐商品回查 DB 与 ES 一致 |
| PR-V-066 | 多条总量与普通并存 | `PR-QUOTA-001` | 两普通加三有效总量 | 完整查询 | - | 四条：普通七字段独立 MIN 加三条总量；仅总量旧视图仍 null |
| PR-V-067 | 日期边界与跨日 | `PR-QUOTA-001` | DATE 起止、null、反向区间 | 北京午夜前后无刷新查询 | - | 两端包含，单侧 null 无效、双空按周期聚合，无哨兵值；反向排除；日期每日动态判断 |
| PR-V-068 | 客户范围与关联分类 | `PR-CUST-001` | A/B/C/null 与 permission 0/1/null | runtime 和 DB 查询 | - | 总量先命中原范围；permission=1 不绕过范围；0/null 排除 A/C；普通不变 |
| PR-V-069 | 总量默认关闭与启停 | `PR-SYNC-001` | 关闭/开启/关闭，未来总量存在 | 全量与增量刷新 | - | 关闭不写总量；开启加载未来记录；关闭全量清理；配置变化丢弃批次；本地通过，现场待验 |
| PR-V-070 | 不完整分页及构建失败 | `PR-SYNC-001` | 超页数上限、DB/转换失败 | 刷新 | - | 不发布不完整全量，保留成功版本；原始页推进；FAILED/CONFIG_CHANGED 可诊断 |
| PR-V-071 | 两处商品组装 | `PR-CHANNEL-001` `PR-STEP-001` | 仅总量、仅附属、混合规则 | 各入口查询 | - | 一次候选查询生成双视图，完整列表独立赋值；普通标量/包装步长不受总量影响 |
| PR-V-072 | 新 Dubbo 步长与完整规则 | `PR-STEP-001` | 包装10不可拆零，混合/仅总量/空规则，日周月日期为空 | findStepInfoWithRestrictRules | 步长、普通标量、itemRestrictRuleList、失败包装 | 普通保持原聚合；总量独立逐条返回且不改变包装步长；空列表保留默认步长；旧接口无新增列表字段；本地隔离及 Java/JSON 序列化验证通过，订单实际 Dubbo 接入待验 |
| PR-V-073 | CC V3 步长与完整规则 | `PR-STEP-001` `PR-QUOTA-001` | 包装与客户QO交集，空日期日周月、仅总量、开关及关联条件 | findStepInfoV3WithRestrictRules | marketStartNum/marketMinUnit、普通额度、独立总量列表、输入对象 | 复用V3_MARKET，普通与总量分离；同周期总量不合并；仅总量默认步长、空列表、小数最小单位、关联和开关通过本地隔离测试，旧方法/DTO不变；实际Dubbo接入待验 |
| PR-V-074 | CC 商品聚合消费完整规则 | `PR-STEP-001` | 混合/仅总量/空规则，失败或空响应 | ItemStoreInfoEsApiImpl#initRestrictInfo | 普通额度、包装步长、商品 itemRestrictRuleList | 一次新查询，完整列表透传且总量不进入普通标量；失败保持原出参；本地隔离与 JSON 往返验证，消费端环境待验 |
| PR-V-075 | 周期总量并入普通 | `PR-QUOTA-001` | 普通日10、双空日期日6/周0/月200 | front runtime/DB、CC 查询 | 聚合额度、完整列表 | 逐字段 MIN，0 有效；周期总量不重复输出；两侧旧 DTO 可取到聚合额度 |
| PR-V-076 | 特殊总量兼容旧 DTO | `PR-QUOTA-001` `PR-STEP-001` | 仅起始、仅结束、反向/过期日期、仅特殊规则 | 旧 Dubbo、单/跨店组装、步长 | specialTotalRestrictList、普通计算视图、序列化 | 任一日期非空进入特殊分支；缺任一侧无效，完整且有效记录逐条返回；仅特殊也有兼容 DTO，计算视图仍无普通规则；原序列化编号和全参构造器保留 |
| PR-V-077 | 统一查询与精简特殊 DTO | `PR-QUOTA-001` `PR-STEP-001` `PR-CHANNEL-001` | 普通/周期/特殊混合、仅特殊、商品与步长 | 统一旧 DTO 与新步长查询 | MIN 标量、specialTotalRestrictList | 删除未接入的混合列表接口；特殊列表只有六字段；front 默认包装不变，CC 商品透传有效特殊列表，Java/JSON 兼容回归 |
| PR-V-078 | 已过期总量不入内存 | `PR-SYNC-001` | 过去/今天/未来结束、空日期、普通规则、北京时间跨日 | front 全量和按 ID 增量刷新 | recordMap、bitmap | 过期源总量不新增明细或索引；增量删除已加载过期明细，全量清理残留 ID；今天/未来/空日期保留，普通不受影响；本地隔离通过，真实多实例待验 |
| PR-V-079 | CC 原步长兼容特殊列表 | `PR-STEP-001` | 普通/周期/特殊 DTO、无规则、复用输入、旧序列化对象 | V2 findStepInfoV3 与对外 WithRestrictRules 门面 | 原 ItemStepInfoCO、步长、独立列表 | 原参数/返回类型保持，特殊列表独立复制、无命中清空，不查库；门面一次查规则后复用，旧序列化缺失列表按空读取；现场调用待验 |
| PR-V-080 | CC 对外步长单入口与商品组装 | `PR-STEP-001` `PR-CHANNEL-001` | 普通/周期/特殊、无规则、重复商品、失败或空查询/步长 | 先 findRestrictByItemStoreIds 再 findStepInfoV3 | 原 CO 和商品字段 | 完整查询一次、步长一次，客户/关联门禁保持；重复商品取首条包装，旧 minUnit/额度不污染；空/失败保留出参；WithRestrictRules 及子类删除，现场消费端待验 |
| PR-V-081 | 时间区间日期必填 | `PR-QUOTA-001` | 缺开始、缺结束、完整区间、双空周期、普通额度 | CC 过滤器、front runtime/DB 回退 | 普通聚合、specialTotalRestrictList | 单侧缺失无效且不污染普通额度；双空周期照常聚合；完整区间包含起止日；验证边界见 time-range-required-dates.md |
| PR-V-082 | 总量到期任务范围 | `PR-SYNC-001` | 维度2，source非1，timeRangeCount非null且end昨天 | expireErpTotalRestrictRecordJobHandler | 源码与对应DB/消息/投影 | SQL没有source限制，仍会选取；逻辑删后通知未整体事务 | 未执行；源码推导 |
| PR-V-083 | 同ID有效记录变更 | `PR-SYNC-001` | runtime已有ID，DB原地改额度 | 增量后全量对照 | 源码与对应DB/消息/投影 | 增量跳过已存在有效ID，全量才能重新取字段 | 未执行；源码推导 |
| PR-V-084 | 提交后第一步失败 | `PR-SYNC-001` | batchAdd提交后ES日志抛错 | afterCommit回调 | 源码与对应DB/消息/投影 | DB已提交，后续active/Has/runtime可能未发 | 未执行；源码推导 |
| PR-V-085 | 缺before导致追踪漏记 | `PR-CUST-001` | 旧A/B，输入新A但before空 | 旧addItemRestrict | 源码与对应DB/消息/投影 | 关系变化但删除B差集缺失 | 未执行；源码推导 |
| PR-V-086 | 日志先于DB | `PR-AUDIT-001` | addExamine日志已Kafka send，随后DB失败 | 三方普通/add | 源码与对应DB/消息/投影 | 外部日志无法由DB回滚撤回 | 未执行；源码推导 |
| PR-V-087 | 外部编辑部分完成 | `PR-THIRD-001` | 外部open.itemratio成功、本地更新失败 | itemRatioChange | 源码与对应DB/消息/投影 | 价库存/系数/本地包装可能不一致，外部实现未核验 | 未执行；源码推导 |
| PR-V-088 | 空特殊列表 | `PR-STEP-001` | DTO非null但specialTotalRestrictList null | front findStepInfo | 源码与对应DB/消息/投影 | new ArrayList(null)可异常，不能假定自动空列表 | 未执行；源码推导 |
| PR-V-089 | 未来开始的投影 | `PR-QUOTA-001` | timeRangeCount非空、end有效、begin明天 | Has与客户查询对比 | 源码与对应DB/消息/投影 | Has可能置1，实时客户查询尚不返回 | 未执行；源码推导 |
| PR-V-090 | 活动品三方关系 | `PR-CUST-001` | 已有活动品客户关系、原品三方 | updateDBItemRestrict | 源码与对应DB/消息/投影 | 先删活动关系，后返回，不执行复制 | 未执行；源码推导 |
| PR-V-091 | 只有时间段额度初始化 | `PR-SYNC-001` | 旧表只有timeRangeCount | CC initHasRestricted | 源码与对应DB/消息/投影 | 七项SQL不选取，区别Has事件八项聚合 | 未执行；源码推导 |

维护责任人待指定。需要运行时，另行提供商品/客户/消息ID、DB前后值、实例版本与ES/订单消费证据；本轮未连接任何中间件。
