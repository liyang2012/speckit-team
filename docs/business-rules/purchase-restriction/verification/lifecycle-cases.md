# 限购生命周期验证矩阵

2026-09-19完成规则源码审校，2026-09-20再次逐行同步当前验证矩阵，保留原PR-V-001～091编号。本表全部场景本轮未执行；历史隔离测试记录不代表当前业务验收。已删除合同、已注释任务、日期边界及审核入口差异按已审规则和当前源码修正。下列投影观察/回查是未来验收要求，方法返回或发送成功不等于运行完成；责任Owner/Reviewer待确认。

| 案例 | 场景 | 规则 | 数据/触发 | 入口 | 观察项 | 当前源码预期 | 本轮执行状态 |
|---|---|---|---|---|---|---|---|
| PR-V-001 | 编辑入口无需审核 | `PR-AUDIT-001` `PR-QUOTA-001` | updateRestrict 的类型3配置未命中 | /addItemRestrict → updateRestrict | - | 调用旧 addItemRestrict 写本地限购；提交后消息与外部投影分开核验，不能从返回成功确认 Redis/ES 完成 | 未执行；源码推导 |
| PR-V-002 | 编辑入口需要审核 | `PR-AUDIT-001` | 类型3、isNeedAudit=true且经营类型在application_scope | /addItemRestrict → updateRestrict | - | 创建待审核记录，暂不执行旧 addItemRestrict；不推广至直接写入的 addExamine 或新明细入口 | 未执行；源码推导 |
| PR-V-003 | 全客户额度限购 | `PR-QUOTA-001` | 未配置区域、类型、客户和标签 | 任意客户查询 | - | 返回完整额度限购 | 未执行；源码推导 |
| PR-V-004 | 区域与客户类型组合 | `PR-QUOTA-001` | 同时配置区域和客户类型 | 客户只命中一项，再同时命中两项 | - | 只命中一项不生效；两项同时命中才生效 | 未执行；源码推导 |
| PR-V-005 | 全国区域 | `PR-QUOTA-001` | 区域包含 `01` | 不同地区客户查询 | - | 区域条件均命中 | 未执行；源码推导 |
| PR-V-006 | 指定客户独立命中 | `PR-QUOTA-001` | 区域和类型不命中，客户在关系表 | 查询限购 | - | 返回完整额度限购 | 未执行；源码推导 |
| PR-V-007 | 客户标签独立命中 | `PR-QUOTA-001` | 客户标签与规则标签有交集 | 查询限购 | - | 返回完整额度限购 | 未执行；源码推导 |
| PR-V-008 | 客户关系少于 500 条 | `PR-QUOTA-001` | 未删除type=1客户单位明细499行，行数不按客户去重 | 同步 ES 并查询 | - | 拼接客户ID并标 isCustRef=true；SQL未限定总量维度、日期或开关，Kafka发送不代表ES生效 | 未执行；源码推导 |
| PR-V-009 | 客户关系至少 500 条 | `PR-QUOTA-001` | 未删除type=1客户单位明细500行 | 同步 ES 并查询 | - | 客户集合写空字符串、isCustRef=true；不能把明细行数阈值写成去重客户数，也不保证各下游回查合同一致 | 未执行；源码推导 |
| PR-V-010 | 仅单笔额度 | `PR-QUOTA-001` | 只配置 `orderCount` | 保存规则 | - | Has事件八字段聚合可置 hasRestricted=1；订单消息不含 orderCount，不能推导单笔额度已被订单Redis消费 | 未执行；源码推导 |
| PR-V-011 | 不可拆零包装取整 | `PR-STEP-001` | 大包装 `10` 不可拆零，`startNum=12` | 查询步长 | - | 有效起订量为 `20` | 未执行；源码推导 |
| PR-V-012 | 可拆零小数最小单位 | `PR-STEP-001` | 大中包装可拆零、允许小数、`minUnit=0.25` | 查询步长 | - | 起订和增减步长使用 `0.25` | 未执行；源码推导 |
| PR-V-013 | 步长不受客户范围影响 | `PR-STEP-001` | 客户不命中额度范围，商品配置 `startNum` | 查询限购 | - | 返回商品级起订量，不返回不适用额度 | 未执行；源码推导 |
| PR-V-014 | 库存不足状态入口证据缺口 | `PR-STEP-001` | 有效最小数量 `5`，库存 `3` | 初始化商品状态 | - | 当前步长卡证据不足以证明必设 effectiveStatus=8；重新定位状态计算入口并核验前不得判定该场景通过 | 未执行；源码推导/边界待验证 |
| PR-V-015 | 删除额度限购 | `PR-QUOTA-001` `PR-STEP-001` | 同时存在额度、客户关系、`startNum` 和 `minUnit` | 批量删除限购 | - | 额度和范围清空、客户关系删除、`hasRestricted=0`；当前步长字段仍保留并记录风险 | 未执行；源码推导 |
| PR-V-016 | 批量客户关系异步保存 | `PR-QUOTA-001` | 批量更新多个商品及客户 | 执行 `batchUpdateItemRestrictAll` | - | 主事务提交后每500条关系发消息；消费者写关系、差集和后续ES消息，未删除未输入的旧客户，不能承诺集合替换或自动最终一致 | 未执行；源码推导 |
| PR-V-017 | ES 无数据清理风险 | `PR-QUOTA-001` `PR-STEP-001` | ES 存在旧限购，消费者查不到 DB 限购数据 | 消费 ES 同步消息 | - | 当前不会清旧字段，场景不得判定完成，需显式补偿 | 未执行；源码推导 |
| PR-V-018 | 订单消息与事务回滚 | `PR-QUOTA-001` | 保存过程中主事务回滚 | 主事务回滚后观察外部投影 | - | 订单同步在 `afterCommit` 经 `HasRestrictedSyncEvent` 触发，回滚不产生订单 Redis 投影；仍应回查主表、Redis 和 ES 一致 | 未执行；源码推导 |
| PR-V-019 | `hasRestricted` 消息失败 | `PR-QUOTA-001` | 主表额度已更新 | 消费失败达到最大重试 | - | HasRestrictedListener 异常重消费恰3次时停止抛出；不能假定系统自动继续重放，需明确修复路径并回查DB、ES及订单投影 | 未执行；源码推导 |
| PR-V-020 | 活动品继承限购 | `PR-QUOTA-001` `PR-STEP-001` | 原品关联需要继承限购的活动品 | 修改额度或步长 | - | 按 `MC-RESTRICT-001` 核验活动品 DB、ES 和订单 Redis | 未执行；源码推导 |
| PR-V-021 | 三方普通新增的审核边界 | `PR-AUDIT-001` `PR-STEP-001` | 审核配置开启，同时修改包装或拆零 | 普通 /add → addExamine | - | 仅允许三方；该方法当前不读取审核配置、不创建待审，先发日志并可能更新包装，再写步长与新明细；区别 updateRestrict 待审入口 | 未执行；源码推导 |
| PR-V-022 | 批量减少指定客户 | `PR-QUOTA-001` | 原规则有多个指定客户，新批次移除其中一部分 | 执行 `batchUpdateItemRestrictAll` | - | 实查旧客户关系是否残留；残留时不得判定批量更新完成 | 未执行；源码推导 |
| PR-V-023 | `AndCust` 不保存客户关系 | `PR-QUOTA-001` | 批量请求携带新客户列表 | 执行 `batchUpdateItemRestrictAndCust` | - | 主表日周月数量和范围按代码更新；客户列表只进入日志，`item_restrict_cust` 不应被误判为已更新 | 未执行；源码推导 |
| PR-V-024 | 批量字段不对称 | `PR-QUOTA-001` `PR-STEP-001` | DTO 同时携带周次数、单笔额度、起订量和最小单位 | 分别调用三个批量方法 | - | 只更新各方法显式赋值字段；其余字段保持原值，并按入口记录验证结果 | 未执行；源码推导 |
| PR-V-025 | 购物中心旧合同缺失 | `PR-CHANNEL-001` | 调用方仍请求 `findItemRestrict4ShoppingMall` | 调用 Web -> Service -> Dubbo -> cc | - | Web旧端点仍调用 findItemRestrict4ShoppingMall，但当前CC接口及实现已无此方法；记录跨仓合同缺口，不把历史返回null写成当前实现 | 未执行；源码推导/边界待验证 |
| PR-V-026 | 购物中心部署依赖待核 | `PR-CHANNEL-001` | 本地Web调用与CC当前接口不一致 | 调用购物中心旧接口 | - | 实际依赖包/部署版本及失败类型未验证；不能把静态合同缺口直接写成当前已发生NPE或无限购 | 未执行；源码推导/边界待验证 |
| PR-V-027 | 批量采购限购开关关闭 | `PR-CHANNEL-001` | 比价规则 `purchaseLimitLtQty` 不为 `2` | 执行批量采购导入 | - | 不调用限购和订单已购量查询，不因限购规则标记失败 | 未执行；源码推导 |
| PR-V-028 | 批量采购恰好达到日月上限 | `PR-CHANNEL-001` | 已购数量加本次数量等于日上限或月上限 | 执行批量采购限购检查 | - | 当前使用 `>=` 判失败，返回对应日或月限购失败原因 | 未执行；源码推导 |
| PR-V-029 | 批量采购忽略其他额度维度 | `PR-CHANNEL-001` | 只配置周额度、次数额度或 `orderCount` | 执行批量采购限购检查 | - | 当前路径不比较这些字段；记录渠道差异，不误判为已覆盖 | 未执行；源码推导 |
| PR-V-030 | 批量采购订单查询异常 | `PR-CHANNEL-001` | 订单中心查询抛出异常 | 执行批量采购限购检查 | - | 当前按零购买记录继续；回查真实已购量，确认结果前不得判定完成 | 未执行；源码推导 |
| PR-V-031 | 按商品重发限购 ES | `PR-SYNC-001` | 指定商品 ES 限购字段错误，DB 正确 | 调用 `/schedule/initRestrictIdToEsByItemStoreId` | - | 只为传入商品发送消息；消费后 ES 与 DB 一致并保留消息证据 | 未执行；源码推导 |
| PR-V-032 | 全量限购 ES 异步重发 | `PR-SYNC-001` | 多批历史商品需要重建 ES | 调用 `syncRestrictIdToEs` | - | 按分页批次核验消息和 ES；方法返回或异步启动不能作为全量完成证据 | 未执行；源码推导 |
| PR-V-033 | 初始化正向 `hasRestricted` | `PR-SYNC-001` | 存在额度字段但 `has_restricted=0` | 执行 `initHasRestrictedHandler` | - | 符合过滤条件的记录更新为 `1`，Kafka 消费后 ES 同步为 `1` | 未执行；源码推导 |
| PR-V-034 | 初始化不清理错误标记 | `PR-SYNC-001` | 额度已清空但历史 `has_restricted=1` | 执行 `initHasRestrictedHandler` | - | 当前任务不会清零；使用正常变更或专项修复后再核验 DB 与 ES | 未执行；源码推导 |
| PR-V-035 | 直连客户关系 API 绕过投影 | `PR-SYNC-001` | 直接调用 `ItemRestrictCustApiImpl` 增删改关系 | 完成 Dubbo 调用 | - | 关系表变化不等于生命周期完成；补查变更记录、ES 和活动品投影并执行必要补偿 | 未执行；源码推导 |
| PR-V-036 | 审核通过回调完整执行 | `PR-AUDIT-001` | 限购变更提交审核，审核人批准 | 审核通过触发 `controlSalesChange()` | - | 通过分支读取审核请求 qo.afterInfo 并调用旧 addItemRestrict；本地审核/旧限购DB在声明事务内，差集日志依赖before完整，Redis/ES投影另验 | 未执行；源码推导 |
| PR-V-037 | 前置待审查询与并发边界 | `PR-AUDIT-001` | 已有待审核限购记录 | 再次提交同一商品限购变更 | - | isUnderReview 按类型、商品和待审状态查count，命中时拒绝；不是锁，不能保证并发提交互斥 | 未执行；源码推导 |
| PR-V-038 | 三方编辑复用CC审核 | `PR-AUDIT-001` | 三方限购，审核开启 | 三方 /addItemRestrict | - | 三方有独立Web Service/Client，但与普通编辑均调用同一CC updateRestrict，不是独立CC审核状态机 | 未执行；源码推导 |
| PR-V-039 | 客户关系先删后写一致性 | `PR-CUST-001` | 限购规则有旧客户列表 | 修改限购，更换为新客户列表 | - | 旧关系删后按新列表写入；变更表只记输入before与新列表差集，不为保留客户重记新增；before缺失可能漏删除追踪 | 未执行；源码推导 |
| PR-V-040 | 批量请求规模上限 | `PR-CUST-001` | 客户列表长度×商品列表长度超过配置maxNum（源码默认10000） | 调用 `batchUpdateItemRestrictAll` | - | 超过才拒绝，等于允许；实际配置未验证，这是单次规模阈值而非QPS限流 | 未执行；源码推导 |
| PR-V-041 | 客户变更追踪导出 | `PR-CUST-001` | 限购规则经历多次客户增删 | 调用 `/export` 导出变更记录 | - | 导出内容包含操作类型、时间戳、客户信息，与 DB 记录一致 | 未执行；源码推导 |
| PR-V-042 | 三方限购额度模型转换 | `PR-THIRD-001` | 三方限购 type=DAY_COUNT, count=100 | 保存并查询三方限购 | - | DB 中 dayCount=100，weekCount/monthCount 不受影响；前端展示为 type+count | 未执行；源码推导 |
| PR-V-043 | 三方客户大类映射小类 | `PR-THIRD-001` | 三方限购使用 custBigTypeNo | 三方 batchUpdateItemRestrict | - | custBigTypeNo 接收大类编码集合，按缓存映射为小类编码/名称；不存在的大类列表可使flatMap异常，不是中文转大类后直接写关系表 | 未执行；源码推导 |
| PR-V-044 | 三方导单系数验证 | `PR-THIRD-001` | 三方限购编辑，涉及 itemRatio | 提交限购变更 | - | `checkItemRatio()` 验证通过：导单系数、包装量、起订量联动校验正确 | 未执行；源码推导 |
| PR-V-045 | 三方导入行数上限差异 | `PR-THIRD-001` | 三方 Excel 超过 5000 行 | 上传导入 | - | 拒绝（超上限）；自营/合营 1000 行上限独立验证 | 未执行；源码推导 |
| PR-V-046 | 删除后 start_num 残留 | `PR-CUST-001` | 限购规则有 startNum=10, minUnit=1 | 删除限购 | - | hasRestricted=0，额度和客户关系清空；但 start_num 和 min_unit 保留在 DB（已知风险） | 未执行；源码推导 |
| PR-V-047 | 商品编码/订单号导入未进入限购数量校验 | `PR-CHANNEL-001` | 比价规则 `purchaseLimitLtQty=2`，分别使用商品编码、订单号、品名或自定义模板导入 | 调用 `matchingProducts` | - | 商品编码/订单号路径进入 `importItemByItemStoreId`，当前不调用 `getCustCartNum`；名称/自定义路径进入 `importItemByName` 并调用该方法。是否应统一执行由业务策略确认，不得把当前代码差异直接定性为缺陷。 | 未执行；源码推导 |
| PR-V-048 | 统一V2查询合同 | `PR-QUOTA-001` | 旧表与新明细可区分数据 | CC/front findRestrictByItemStoreIds | - | CC直接委派V2，front稳定V2/runtime；当前无CC旧版本开关，不再验证不存在的legacy/011路由 | 未执行；源码推导 |
| PR-V-049 | 普通明细多规则聚合 | `PR-QUOTA-001` | 同一商品命中两条普通明细，日/月额度大小不同 | 调用新路径查询 | - | 每个额度维度取命中记录中的非空最小值，未配置维度不覆盖已有值 | 未执行；源码推导 |
| PR-V-050 | 新额度与旧步长混合来源 | `PR-QUOTA-001` `PR-STEP-001` | 新表存在额度，旧 `item_restrict` 存在 `startNum/minUnit` | 开启新路径查询 | - | 额度来自 `item_restrict_record`，步长仍从旧表补入；两侧版本均需核验 | 未执行；源码推导 |
| PR-V-051 | 审核回调失败事务回滚 | `PR-AUDIT-001` | 审核通过后 `addItemRestrict()` 抛异常 | 调用 `audit()` | - | 审核状态和限购 DB 一起回滚；订单事件在 `afterCommit` 发送，回滚不会产生订单 Redis 投影，回查确认无外部残留 | 未执行；源码推导 |
| PR-V-052 | 新明细逻辑删除 runtime 收敛 | `PR-SYNC-001` | 前台 runtime 已加载目标明细 | 调用 `batchDeleteRestrictRecord()` | - | DB 逻辑删除并发送 `syncRoaringBitmap` 增量刷新；每个实例移除旧 ID 后完成，未收敛时用全量或增量广播补偿 | 未执行；源码推导 |
| PR-V-053 | 新明细编辑失败事务回滚 | `PR-SYNC-001` | 编辑请求包含旧 ID，并在删旧或插新阶段制造异常 | 调用 `batchAddRestrictRecord()` | - | 有 `@Transactional`，异常时删旧/插新一起回滚；afterCommit 消息未发送，核验 DB 与 runtime 后按需补偿 | 未执行；源码推导 |
| PR-V-054 | 共享 Bitmap 读写互斥 | `PR-SYNC-001` | 查询/诊断和增量访问同一 Bitmap | 并发读写及全量发布 | - | 共享读写锁保护查询与State发布，构建/增量另用公平buildLock；历史隔离记录不是本轮执行或真实多实例验证 | 未执行；源码推导 |
| PR-V-055 | runtime 核心 RocketMQ 路由 | `PR-SYNC-001` | 多个前台实例均启用新限购 runtime，生产端和消费者配置核心 RocketMQ | 分别发送全量和增量刷新消息 | - | 两个 Topic 保持生产消费一致，监听器使用 `rocketmq.core.name-server` 属性和广播模式；每个实例均收到消息并完成对应刷新 | 未执行；源码推导 |
| PR-V-056 | 按商品增量补偿 | `PR-SYNC-001` | 已知商品的新增或逻辑删除明细可能未进入 runtime | 向 `itemRestrictRecordRuntimeIncrementRefreshByItemStoreIdsJobHandler` 传入逗号分隔商品 ID | - | 查询关联明细 ID 后每批最多 1000 条发送增量广播；每个实例按 DB 当前状态新增或移除记录并保留回查证据 | 未执行；源码推导 |
| PR-V-057 | `hasRestricted` 聚合回写 | `PR-SYNC-001` | 同商品七周期/单笔字段和timeRangeCount分别非空 | 消费 `HasRestrictedSyncEvent` | - | 八字段逐项非null MIN，任一非null可置1；不按客户、开始日或总量开关过滤。订单消息含六周期字段及timeRangeCountList、不含orderCount；各外部投影未验证 | 未执行；源码推导 |
| PR-V-058 | ERP 明细导单系数换算 | `PR-THIRD-001` | ERP 同步明细，导单系数 `itemRatio=2` | 调用 `erpBatchAddRestrictRecord` | - | 普通ERP入口仅接纳自营，orderCount除正系数FLOOR；isInit!=0仅省略新增ID的runtime通知，被删ID仍通知，活动品及Has事件仍发送 | 未执行；源码推导 |
| PR-V-059 | 导单系数变化重算 | `PR-THIRD-001` | 已有 ERP 来源明细，导单系数从 2 变为 3 | 触发 `ITEM_RATIO_SYNC_ERP_RESTRICT_RECORD` | - | source=1 的 orderCount/timeRangeCount 按旧值×旧系数÷新系数FLOOR，日周月未重算；分批删旧插新无整体事务，后发runtime/活动品/Has，完成情况待运行回查 | 未执行；源码推导 |
| PR-V-060 | 本地updateItemRatio写入范围 | `PR-THIRD-001` | 分别传入三方及非三方businessModel | 调用 `updateItemRatio` | - | 按请求经营类型限制，成功分支只写包装/拆零、旧startNum及日志；不在此写系数/isDecimal，也不发ERP重算消息。另一路ratio服务独立核验 | 未执行；源码推导 |
| PR-V-061 | 旧新增入口仅三方 | `PR-CHANNEL-001` | 自营/合营通过 ItemRestrictController /add 提交 | 调用 /add | - | 拒绝提交，提示“自营、合营请使用新的限购新增接口” | 未执行；源码推导 |
| PR-V-062 | 新明细入口不审核 | `PR-AUDIT-001` | 审核配置开启，通过 /item/restrictRecord 新增 | 调用 `batchAddRestrictRecord` | - | 不写 item_change_audit、无 isUnderReview 检查，直接写入 `item_restrict_record`；按边界留证 | 未执行；源码推导 |
| PR-V-063 | 旧表初始化任务已注释 | `PR-SYNC-001` | 旧主表存在历史限购，新明细表为空 | 检查 initItemRestrictRecordJobHandler 合同/XXL/服务体 | - | 当前合同、XXL入口和服务体被注释，不能执行历史初始化算法作为补偿；替代迁移/补偿入口待确认 | 未执行；源码推导/边界待验证 |
| PR-V-064 | 新明细物理清理 | `PR-SYNC-001` | 存在 `is_delete=1` 且 `update_time` 早于 N 天的明细 | 执行 `delItemRestrictRecordJobHandler` | - | 主键游标 500/页物理删除符合条件记录 | 未执行；源码推导 |
| PR-V-065 | hasRestricted 修复入口 | `PR-SYNC-001` | 指定商品 `has_restricted` 投影错误 | 执行 `repairItemHasRestrictedJobHandler` / `syncEsItemHasRestrictedJobHandler` | - | 两个Consumer任务各最多1000页×1000条，只按现有状态重发Kafka；不修DB、不发订单消息，不能作为Has全投影修复保证 | 未执行；源码推导 |
| PR-V-066 | 多条总量与普通并存 | `PR-QUOTA-001` | 两条普通加三条日期有效特殊总量，开关和客户条件均命中 | 统一兼容DTO查询 | - | 同商品DTO含普通七字段MIN与三条specialTotalRestrictList；只有特殊时兼容DTO也非null，普通计算视图仍null，不返回旧混合列表 | 未执行；源码推导 |
| PR-V-067 | 日期边界与跨日 | `PR-QUOTA-001` | DATE 起止、null、反向区间 | 北京午夜前后无刷新查询 | - | 存在的起止边界均包含；单侧为空仍可有效，双空并入普通MIN；完整反向区间/未来开始/已过结束排除，按当前北京日期判断 | 未执行；源码推导 |
| PR-V-068 | 客户范围与关联分类 | `PR-CUST-001` | 总量isRelationValid=0/1/null；relationId=1/2/null/0/其他 | runtime 和 DB 查询 | - | 先满足原客户范围；isRelationValid=1放行附加关联门禁，否则仅relationId=1/2排除；null/0/其他继续，普通规则不受附加门禁 | 未执行；源码推导 |
| PR-V-069 | 总量默认关闭与启停 | `PR-SYNC-001` | 关闭/开启/关闭，未来总量存在 | 全量与增量刷新 | - | 关闭构建不载入总量；开启载入未来有效记录；关闭后全量清理；配置批中变化丢弃。已初始化runtime查询不实时重读开关，实际多实例待验 | 未执行；源码推导 |
| PR-V-070 | 不完整分页及构建失败 | `PR-SYNC-001` | 超页数上限、DB/转换失败 | 刷新 | - | 不发布不完整全量，保留成功版本；原始页推进；FAILED/CONFIG_CHANGED 可诊断 | 未执行；源码推导 |
| PR-V-071 | 两处商品组装 | `PR-CHANNEL-001` `PR-STEP-001` | 仅总量、仅附属、混合规则 | 各入口查询 | - | 统一查询后普通标量与specialTotalRestrictList分开装配；CC字段单列，front放itemRestrictInfo，特殊总量不进入包装普通计算视图 | 未执行；源码推导 |
| PR-V-072 | front原步长入口的特殊列表 | `PR-STEP-001` | 包装10不可拆零，混合/仅总量/空规则，日周月日期为空 | ItemRestrictDubboImpl.findStepInfo | 原DTO、包装步长、specialTotalRestrictList | 先从ES取包装再统一查规则，特殊列表附到原返回合同，不改变包装步长；当前无WithRestrictRules专用API；空特殊列表风险见PR-V-088 | 未执行；源码推导 |
| PR-V-073 | CC原V3步长计算 | `PR-STEP-001` `PR-QUOTA-001` | 包装与客户QO交集，空日期日周月、仅总量、开关及关联条件 | findStepInfoV3 | 原ItemStepInfoCO、包装步长、特殊列表、输入对象 | 在调用方取得统一查询结果后计算；普通与特殊分开，V3会修改传入包装对象并取同ID首条，当前无V3WithRestrictRules合同 | 未执行；源码推导 |
| PR-V-074 | CC 商品聚合消费完整规则 | `PR-STEP-001` | 混合/仅总量/空规则，失败或空响应 | ItemStoreInfoEsApiImpl#initRestrictInfo | 普通额度、包装步长、specialTotalRestrictList | 先复制包装字段；统一查询成功且map非空后调用一次原V3，特殊列表独立透传；空/失败查询保留已有出参，不使用已删除itemRestrictRuleList | 未执行；源码推导 |
| PR-V-075 | 周期总量并入普通 | `PR-QUOTA-001` | 普通日10、双空日期日6/周0/月200 | front runtime/DB、CC 查询 | 聚合额度、完整列表 | 逐字段 MIN，0 有效；周期总量不重复输出；两侧旧 DTO 可取到聚合额度 | 未执行；源码推导 |
| PR-V-076 | 特殊总量兼容旧 DTO | `PR-QUOTA-001` `PR-STEP-001` | 仅起始、仅结束、反向/过期日期、仅特殊规则 | 旧 Dubbo、单/跨店组装、步长 | specialTotalRestrictList、普通计算视图、序列化 | 任一日期非空走特殊分支；只比较存在边界，单侧有效也可逐条返回；仅特殊时有兼容DTO但普通计算视图无规则；运行序列化兼容另验 | 未执行；源码推导 |
| PR-V-077 | 统一查询与精简特殊 DTO | `PR-QUOTA-001` `PR-STEP-001` `PR-CHANNEL-001` | 普通/周期/特殊混合、仅特殊、商品与步长 | 统一DTO查询与原步长入口 | MIN 标量、specialTotalRestrictList | 当前无混合列表专用API；特殊DTO含recordId/erpPk/source/beginDate/endDate/timeRangeCount，普通MIN与特殊列表分开；序列化历史记录不等于本轮已测 | 未执行；源码推导 |
| PR-V-078 | 已过期总量不入内存 | `PR-SYNC-001` | 过去/今天/未来结束、空日期、普通规则、北京时间跨日 | front 全量和按 ID 增量刷新 | recordMap、bitmap | 过期总量不新增明细或索引；增量移除recordMap后旧bitmap ID可能残留但查询跳过，全量重建清理；今天/未来/空结束保留，真实多实例未验证 | 未执行；源码推导 |
| PR-V-079 | CC 原步长兼容特殊列表 | `PR-STEP-001` | 普通/周期/特殊 DTO、无规则、复用输入、旧序列化对象 | V2 findStepInfoV3 与原对外门面 | 原 ItemStepInfoCO、步长、独立列表 | 原ItemStepInfoCO承载步长及特殊列表，调用方统一查询后复用，不存在WithRestrictRules门面；输入修改及旧序列化兼容需按当前合同验收 | 未执行；源码推导 |
| PR-V-080 | CC 对外步长单入口与商品组装 | `PR-STEP-001` `PR-CHANNEL-001` | 普通/周期/特殊、无规则、重复商品、失败或空查询/步长 | 先 findRestrictByItemStoreIds 再 findStepInfoV3 | 原 CO 和商品字段 | 查询成功且map非空时调用原V3，特殊列表单列，复制包装避免旧计算污染；重复商品取首条，空/失败保留已有出参；WithRestrictRules合同和子类已删除 | 未执行；源码推导 |
| PR-V-081 | 时间区间单侧日期边界 | `PR-QUOTA-001` | 缺开始、缺结束、完整区间、双空周期、普通额度 | CC 过滤器、front runtime/DB 回退 | 普通聚合、specialTotalRestrictList | 单侧日期存在的边界有效即可返回特殊列表，不进入普通额度；双空总量照常聚合；历史双侧必填要求与现代码有分歧，保留业务确认项，不引用不存在的验证文件 | 未执行；源码推导/边界待验证 |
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
