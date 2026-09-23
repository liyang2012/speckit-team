# 商品准入与申码生命周期验证矩阵

| 编号 | 场景 | 关联规则 | 前提 | 动作 | 观察点 | 结果 |
|---|---|---|---|---|---|---|
| PA-V-001 | 合营新品正常申码 | `PA-APPLY-001` | 合营店铺，applyType=1，operationType=2，DZSY Token 可用 | 提交申码 | `item_sales_apply` 状态、MQ `item_apply_license_to_sy` | authType=0/1 时 TO_EXTRACT 并发 MQ；2 同步手签；空时 TO_SUBMIT 不发 |
| PA-V-002 | 合营非新品正常申码 | `PA-APPLY-001` | 合营店铺，applyType=2，正式提交；有或没有近三年购进均覆盖 | 提交申码 | `item_sales_apply` 状态、MQ `item_sales_apply_to_erp`、statusHint | 状态 AUDITING(4)，调用 ERP MQ，statusHint=1；投递和外围结果另验 |
| PA-V-003 | 合营非新品近三年无购进 | `PA-APPLY-002` | 合营店铺，applyType=2，近 3 年无购进 | 提交申码 | 提交响应、`item_sales_apply` 状态 | 不因近三年购进记录阻断；响应含 `statusHint=1`，继续非新品状态流转 |
| PA-V-003A | 合营列表本级近期购进日期 | `PA-APPLY-002` | 本级候选满足其他查询条件，first_sale_time 在近三年内 | 查询 `salesApplyPage` | HTTP 响应 `newProductType` | 本级固定 newProductType=0，不因该日期改变 |
| PA-V-003B | 合营列表本级空或较早日期 | `PA-APPLY-002` | 本级候选满足其他查询条件，first_sale_time 为空或早于三年前 | 查询 `salesApplyPage` | HTTP 响应 `newProductType` | 本级固定 newProductType=0，日期不作门禁 |
| PA-V-003D | 合营列表上级日期边界 | `PA-APPLY-002` | 上级候选满足其他查询条件，分别覆盖空值、较早和近期日期 | 查询 `salesApplyPage` | HTTP 响应 `newProductType` | 上级固定 newProductType=2，不因日期改变 |
| PA-V-003C | 合营列表标品候选 | `PA-APPLY-002` | 本级和上级候选不足，补充 `item_base_info` 标品候选 | 查询 `salesApplyPage` | HTTP 响应 `newProductType` | 标品候选 `newProductType=1` |
| PA-V-003E | 合营批量匹配空或较早日期 | `PA-APPLY-002` | 行业库返回本分公司老编码，first_sale_time 为空或早于三年前 | 调用 `matchingItemStore` | `getItemStoreIdInfo` SQL、响应 `matchingResult`/`itemStoreId` | 没有日期条件，满足其他 SQL 条件的候选仍可参与排序 |
| PA-V-003F | 合营批量匹配现行筛选与排序 | `PA-APPLY-002` | 本分公司、有库存、ERP 启用可售、简码非空、原品且特殊展示标记不为1 | 调用 `matchingItemStore` | `getItemStoreIdInfo` SQL、响应 `matchingResult`/`itemStoreId` | 按 business_model 升序、update_time 降序取一条；不按购进日期筛选 |
| PA-V-004 | 合营经营范围不匹配 | `PA-APPLY-003` | 商业企业，商品经营简码超出店铺范围 | 提交申码 | Web 层响应 | 阻断，返回超范围编码 |
| PA-V-005 | 三方申码 erpNo 已存在 | `PA-APPLY-004` | 店铺已有同 erpNo 商品 | 开放平台同步 | `item_sales_apply`、开放平台异常推送 | 不创建新记录，推送 ITEM_CREATE_EXISTS |
| PA-V-006 | 三方申码完全匹配 | `PA-APPLY-005` | 行业库完全匹配（厂家+包装+工艺） | 行业库匹配 | `item_sales_apply` 状态 | 存在有效源商品/标品且后续校验通过才待发布 |
| PA-V-007 | 三方申码部分匹配 | `PA-APPLY-005` | 行业库部分匹配（matchType=1） | 行业库匹配 | `item_sales_apply` 状态 | 状态 TEMPORARY_STORAGE(12) |
| PA-V-008 | 三方申码匹配失败 | `PA-APPLY-005` | 数据中台无返回 | 行业库匹配 | `item_sales_apply` 状态 | 状态 MATCH_FALSE(9) |
| PA-V-009 | 三方特管药品拦截 | `PA-APPLY-007` | 商品为特管药品 | 行业库匹配 | `item_sales_apply` 状态 | 状态 SUBMIT_FALSE(7)，原因"特管药品" |
| PA-V-010 | 三方生产企业名称不一致 | `PA-APPLY-008` | 生产企业店铺，厂家名称与店铺不一致 | 名称校验 | `item_sales_apply` 状态 | 只有待发布且 holder、manufacturer 均不等店铺名时失败 |
| PA-V-011 | 跨店申码全部店铺 | `PA-APPLY-006` | source=1，供应商 5 个采购关系店铺 | 跨店 MQ 消费 | 各目标店铺 `item_sales_apply` | 排除源/已手动跨店/同基本码已成功或进行中店铺后，按资格逐店处理；标签不证明全部成功 |
| PA-V-012 | 跨店申码指定店铺 | `PA-APPLY-006` | source=2，applyStoreId=100 | 跨店 MQ 消费 | 店铺 100 的 `item_sales_apply` | 仅处理店铺100，仍须通过校验 |
| PA-V-013 | 状态锁定拒绝重提交 | `PA-APPLY-009` | 申码状态为 AUDITING(4) | 重新提交 | Web 层响应 | 阻断，返回"申码中或已完成状态不能提交" |
| PA-V-014 | 采购渠道 Y 类商品 | `PA-APPLY-010` | itemClassifyNo=Y | 提交申码 | `item_sales_apply.purchaseChannel` | custType 非空时 PC04；为空优先 PC02 |
| PA-V-015 | 采购渠道生产企业 | `PA-APPLY-010` | itemClassifyNo=A，custType=7 | 提交申码 | `item_sales_apply.purchaseChannel` | PC01（生产企业） |
| PA-V-016 | 电子首营推送失败重试 | `PA-APPLY-001` | DZSY Token 获取失败 | MQ 消费 | 重试次数和日志 | 按实际 authType 与对应消费入口核验；不由 PA001 断言全部是3次重试 |
| PA-V-017 | 三方定时器降级 | `PA-APPLY-005` | 记录状态 QUALIFICATIONS_TO_BE_SUBMITTED，cleanType=3 | 定时器触发 | `item_sales_apply` 状态 | 降级为 MATCH_FALSE(9) |
| PA-V-018 | 三方失败重提正常 | `PA-APPLY-004` | erpNo 不存在于店铺，经营范围匹配 | 失败重提 | `item_sales_apply` 状态 | Sf 重提不因失败/驳回/失效记录过滤；通过其他校验才可继续，不保证待发布 |
| PA-V-019 | 供应商营业执照注销 | `PA-APPLY-003` | 供应商营业执照已注销 | 提交申码 | Web 层响应 | 阻断，返回 code 110 |
| PA-V-020 | 合同有效期过期 | `PA-APPLY-003` | 合营中心协议已过期 | 提交申码 | Web 层响应 | 阻断，返回合同过期信息 |
| PA-V-021 | ERP 消费成功回写 | `PA-APPLY-001` | 合营非新品已发出 `item_sales_apply_to_erp`，ERP 返回 billId，主数据返回 erpNo | 消费 `SalesApplyToErpListener` | `item_sales_apply.extract_billid`、`license_status`、`erp_no`、通知消息 | 回写 billId、TO_ERP_SUCCESS、erpNo，并发送站内信/短信；不创建 `item_store_info` |
| PA-V-022 | ERP 消费失败回写 | `PA-APPLY-001` | 合营非新品已发出 `item_sales_apply_to_erp`，ERP 或主数据返回失败 | 消费 `SalesApplyToErpListener` | `item_sales_apply.sales_apply_status`、`fail_reason`、电子首营回写通知 | 回写 SUBMIT_FALSE 和失败原因；必要时通知电子首营失败 |
| PA-V-022A | ERP 历史消息补齐分公司 | `PA-APPLY-001` | ERP MQ 有 `applyId` 但缺少 `branchId`，申码记录存在 `branch_id` | 消费 `SalesApplyToErpListener` | `item_sales_apply.branch_id`、共享审核分支判断 | 先按 `applyId` 回填 `branchId`，再进入正确的共享审核或普通 ERP 分支 |
| PA-V-023 | 三方工艺标签弱匹配复核 | `PA-APPLY-005` | 厂家和包装通过，源商品未标注糖度，目标商品名称包含"有糖" | 行业库匹配 | `item_sales_apply` 状态、匹配标签字段 | 当前代码允许糖度弱匹配并写入 sugarTag=2；需业务确认是否接受 |
| PA-V-024 | 三方 MQ 批量创建单条异常 | `PA-APPLY-004` | BATCH_JK 批量创建中某条商品写库或补充信息时抛异常 | 执行 `batchSaveSaleApplySfByMq` | `item_store_info`、`item_sales_apply`、日志、后续条目结果 | 当前条目事务回滚且仅记录日志，不落失败申码记录；后续条目继续处理 |
| PA-V-025 | 自营商品创建边界排除 | `PA-APPLY-001` | businessModel=1 的普通门店商品维护或一品多码活动品创建 | 跟踪 `saveItemSimpleInfo` 或 `ACTIVE_CREATE` 消费链路 | 是否进入 `item_sales_apply` 申码状态机 | 不进入本能力申码状态机，归属 `multiple-code` / `store-maintenance` |
| PA-V-026 | 重提同批 erpNo 重复 | `PA-APPLY-004` | 两条输入 erpNo 相同，时间字段与输入顺序相反 | retrySalesApplyFail | 输入合并、DB 更新列表 | 保留最后遇到的输入，不按时间选最新，也不在该合并步骤作废其他记录 |
| PA-V-027 | 重提经营简码为空 | `PA-APPLY-004` | erpNo 过滤通过，补齐后经营简码集合仍为空 | retrySalesApplyFail | 输入状态和 DB 更新状态 | fillThirdItemQO 不重设此条状态；不能预期自动待发布 |
| PA-V-028 | 重提通知时序与状态 | `PA-APPLY-004` | 重提得到 TO_BE_RELEASED；另覆盖已存在 COMPLETED 的重复记录 | retrySalesApplyFail | applySendOpen、批量更新、开放平台消息 | 重提循环在批量更新前调用 helper，只有 COMPLETED 才发成功消息；过滤阶段也可能对已完成旧记录调用 helper |
| PA-V-029 | 重提 MQ 异常 | `PA-APPLY-004` | Consumer 本地实现抛异常；分别覆盖 reconsumeTimes=15、16、17 | RetrySalesApplyFailToCommitListener | 异常返回、日志和投递情况 | 恰等于16时仅日志，否则抛异常请求重投；不是本轮已验证的调度次数上限 |

## 覆盖要求

按适用性覆盖：

1. 每个生命周期阶段的正常路径：合营候选选择（V-003A/V-003B/V-003C/V-003D）、合营批量匹配（V-003E/V-003F）、合营提交（V-001/V-002）、三方创建（V-006/V-007）、跨店（V-011/V-012）、电子首营（V-001）、失败重提（V-018）
2. 每条本地规则至少一个案例：PA-APPLY-001 到 PA-APPLY-010 均已覆盖
3. 条件边界和明确排除场景：V-003/V-003A/V-003B/V-003C/V-003D/V-003E/V-003F（日期不作当前门禁、固定候选类型与实际 SQL 筛选排序）、V-004（经营范围）、V-010（生产企业名称）、V-027/V-028（重提状态与通知条件）
4. 事务失败、调用失败或部分结果成功：V-016（DZSY 推送失败）、V-022（ERP 消费失败）、V-024（三方 MQ 批量创建单条异常）
5. 已识别重试和补偿入口：V-016（按实际首营入口区分）、V-017（定时器降级）、V-022（ERP 普通失败回写，不能等同于异常重投）、V-029（失败重提监听器异常路径）
6. 重复、乱序、并发或幂等：V-013（顺序重提交状态检查，不证明并发原子防重）、V-026（同批输入合并，不证明跨请求幂等）
7. 跨仓库、跨系统或同步链：V-005（开放平台同步）、V-011（跨店多仓）、V-021/V-022/V-022A（ERP 消费端）
8. 当前代码风险和来源冲突对应的复核案例：V-023（工艺标签弱匹配）、V-024（三方 MQ 批量创建异常残留）、V-025（自营商品创建边界排除）

## 执行记录

每次执行至少记录输入、核心业务对象 ID、命中规则、各观察点结果、补偿输入和最终结论。无法访问的系统标记 `未验证`，不能由其他结果推断成功。

2026-09-19 源码审校：上表是待执行案例定义，不代表业务自动化或运行验收已通过。

2026-09-20 局部文档复核：修正候选日期前提、重提顺序和异常边界，新增 V-026～029；全部仍为未执行案例。关联规则的原语义核验日期保持不变。
