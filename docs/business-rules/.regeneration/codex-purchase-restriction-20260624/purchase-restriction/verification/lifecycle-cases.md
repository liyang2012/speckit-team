# 限购生命周期验证矩阵

| 编号 | 场景 | 关联规则 | 前提 | 动作 | 观察点 | 结果 |
|---|---|---|---|---|---|---|
| PR-V-001 | 无需审核直接生效 | `PR-QUOTA-001` | 当前经营类型关闭限购审核 | 新增每日额度 | - | 主表、变更日志、订单 Redis、ES、`hasRestricted=1` |
| PR-V-002 | 需要审核等待生效 | `PR-QUOTA-001` | 当前经营类型开启限购审核 | 提交限购变更 | - | 只新增待审核记录，审核前原规则保持不变 |
| PR-V-003 | 全客户额度限购 | `PR-QUOTA-001` | 未配置区域、类型、客户和标签 | 任意客户查询 | - | 返回完整额度限购 |
| PR-V-004 | 区域与客户类型组合 | `PR-QUOTA-001` | 同时配置区域和客户类型 | 客户只命中一项，再同时命中两项 | - | 只命中一项不生效；两项同时命中才生效 |
| PR-V-005 | 全国区域 | `PR-QUOTA-001` | 区域包含 `01` | 不同地区客户查询 | - | 区域条件均命中 |
| PR-V-006 | 指定客户独立命中 | `PR-QUOTA-001` | 区域和类型不命中，客户在关系表 | 查询限购 | - | 返回完整额度限购 |
| PR-V-007 | 客户标签独立命中 | `PR-QUOTA-001` | 客户标签与规则标签有交集 | 查询限购 | - | 返回完整额度限购 |
| PR-V-008 | 客户关系少于 500 条 | `PR-QUOTA-001` | 规则关联 499 个客户 | 同步 ES 并查询 | - | ES 保存客户 ID，`isCustRef=true` |
| PR-V-009 | 客户关系至少 500 条 | `PR-QUOTA-001` | 规则关联 500 个客户 | 同步 ES 并查询 | - | ES 客户 ID 为空、`isCustRef=true`，前台回查 DB |
| PR-V-010 | 仅单笔额度 | `PR-QUOTA-001` | 只配置 `orderCount` | 保存规则 | - | `hasRestricted=1`；专项检查订单同步事件未误删 |
| PR-V-011 | 不可拆零包装取整 | `PR-STEP-001` | 大包装 `10` 不可拆零，`startNum=12` | 查询步长 | - | 有效起订量为 `20` |
| PR-V-012 | 可拆零小数最小单位 | `PR-STEP-001` | 大中包装可拆零、允许小数、`minUnit=0.25` | 查询步长 | - | 起订和增减步长使用 `0.25` |
| PR-V-013 | 步长不受客户范围影响 | `PR-STEP-001` | 客户不命中额度范围，商品配置 `startNum` | 查询限购 | - | 返回商品级起订量，不返回不适用额度 |
| PR-V-014 | 库存低于最小购买量 | `PR-STEP-001` | 有效最小数量 `5`，库存 `3` | 初始化商品状态 | - | `effectiveStatus=8` 并提示暂无法购买 |
| PR-V-015 | 删除额度限购 | `PR-QUOTA-001` `PR-STEP-001` | 同时存在额度、客户关系、`startNum` 和 `minUnit` | 批量删除限购 | - | 额度和范围清空、客户关系删除、`hasRestricted=0`；当前步长字段仍保留并记录风险 |
| PR-V-016 | 批量客户关系异步保存 | `PR-QUOTA-001` | 批量更新多个商品及客户 | 执行 `batchUpdateItemRestrictAll` | - | 主表提交后客户关系消息分批消费，关系表、变更记录和 ES 最终一致 |
| PR-V-017 | ES 无数据清理风险 | `PR-QUOTA-001` `PR-STEP-001` | ES 存在旧限购，消费者查不到 DB 限购数据 | 消费 ES 同步消息 | - | 当前不会清旧字段，场景不得判定完成，需显式补偿 |
| PR-V-018 | 订单消息与事务回滚 | `PR-QUOTA-001` | 保存过程中订单消息已发送 | 主事务随后回滚 | - | 回查并修正订单 Redis，不能保留未提交额度 |
| PR-V-019 | `hasRestricted` 消息失败 | `PR-QUOTA-001` | 主表额度已更新 | 消费失败达到最大重试 | - | 重放消息，DB 与 ES 标记一致后完成 |
| PR-V-020 | 活动品继承限购 | `PR-QUOTA-001` `PR-STEP-001` | 原品关联需要继承限购的活动品 | 修改额度或步长 | - | 按 `MC-RESTRICT-001` 核验活动品 DB、ES 和订单 Redis |
| PR-V-021 | 三方审核前包装变更 | `PR-STEP-001` | 三方限购需要审核，同时修改包装或拆零属性 | 提交限购变更但不审批 | - | 待审核记录存在；专项检查包装主表、步长和 ES 是否已提前变化 |
| PR-V-022 | 批量减少指定客户 | `PR-QUOTA-001` | 原规则有多个指定客户，新批次移除其中一部分 | 执行 `batchUpdateItemRestrictAll` | - | 实查旧客户关系是否残留；残留时不得判定批量更新完成 |
| PR-V-023 | `AndCust` 不保存客户关系 | `PR-QUOTA-001` | 批量请求携带新客户列表 | 执行 `batchUpdateItemRestrictAndCust` | - | 主表日周月数量和范围按代码更新；客户列表只进入日志，`item_restrict_cust` 不应被误判为已更新 |
| PR-V-024 | 批量字段不对称 | `PR-QUOTA-001` `PR-STEP-001` | DTO 同时携带周次数、单笔额度、起订量和最小单位 | 分别调用三个批量方法 | - | 只更新各方法显式赋值字段；其余字段保持原值，并按入口记录验证结果 |
| PR-V-025 | 购物中心不按请求客户精确匹配 | `PR-CHANNEL-001` | 规则存在指定客户关系，请求客户不在关系中 | 调用 `findItemRestrict4ShoppingMall` | - | 记录当前实际返回和 SQL；不得按标准前台规则预期自动过滤 |
| PR-V-026 | 购物中心客户关系集合查询 | `PR-CHANNEL-001` | 同批商品命中多条限购和多条客户关系 | 调用购物中心查询 | - | 验证 `eq(restrictId, restrictIds)` 的实际 SQL 和结果，未验证前不得判定语义正确 |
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
| PR-V-043 | 三方客户大分类映射 | `PR-THIRD-001` | 三方限购使用 custBigTypeNo | 保存限购规则 | - | 通过 `redisCacheUtil.getThirdBigTypeMap()` 映射为小分类后写入 `item_restrict_cust` |
| PR-V-044 | 三方导单系数验证 | `PR-THIRD-001` | 三方限购编辑，涉及 itemRatio | 提交限购变更 | - | `checkItemRatio()` 验证通过：导单系数、包装量、起订量联动校验正确 |
| PR-V-045 | 三方导入行数上限差异 | `PR-THIRD-001` | 三方 Excel 超过 5000 行 | 上传导入 | - | 拒绝（超上限）；自营/合营 1000 行上限独立验证 |
| PR-V-046 | 删除后 start_num 残留 | `PR-CUST-001` | 限购规则有 startNum=10, minUnit=1 | 删除限购 | - | hasRestricted=0，额度和客户关系清空；但 start_num 和 min_unit 保留在 DB（已知风险） |
| PR-V-047 | 商品编码/订单号导入未进入限购数量校验 | `PR-CHANNEL-001` | 比价规则 `purchaseLimitLtQty=2`，分别使用商品编码、订单号、品名或自定义模板导入 | 调用 `matchingProducts` | - | 商品编码/订单号路径进入 `importItemByItemStoreId`，当前不调用 `getCustCartNum`；名称/自定义路径进入 `importItemByName` 并调用该方法。是否应统一执行由业务策略确认，不得把当前代码差异直接定性为缺陷。 |

## 执行要求

- 每个案例记录输入商品、经营类型、客户、规则主键和消息 ID。
- 审核、主表、客户关系、Redis、ES 和活动品投影必须分别保留证据。
- 当前代码风险场景应标记"未完成/已补偿"，不能用接口成功代替最终一致。
