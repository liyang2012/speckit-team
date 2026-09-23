# 商品准入与申码业务规则

本目录是商品准入与申码的业务事实入口，记录当前已核验的规则、生命周期、完成条件、风险和验证口径。

## 能力边界

**包含**

- 合营申码提交、快速申码预检、行业库匹配
- 三方申码创建（Excel 批量导入、开放平台同步、一键匹配、数药通对码）
- 新品首营认证分流（正式提交 applyType=1 时，authType=0/1 发资质 MQ，2 同步手签，空值暂存不推送）
- ERP 分流（非新品 applyType=2 走 ERP 推送）
- 跨店申码（自动跨店和指定店铺跨店）
- 三方申码失败重提

**不包含**

- 商品变更与审核（申码完成后的资料修改和变更审核流程，事实入口：`product-change-audit`）
- 自营商品创建与门店商品维护（businessModel=1 的普通商品新建、维护或一品多码活动品创建，事实入口：`multiple-code` / `store-maintenance`）
- 上下架与可售状态（申码完成后的上架操作，事实入口：`shelf-status`）
- 库存同步（属库存能力，触发与完成条件另按其规则核验，事实入口：`inventory`）
- 价格同步（属价格能力，触发与完成条件另按其规则核验，事实入口：`price`）
- 资质证照管理（证照类型配置和有效期管理属资质能力，事实入口：`qualification-compliance`）

## 维护责任

- Owner：待确认
- Reviewer：待确认
- 复核周期：`90` 天
- 升级路径：`出现申码失败积压、跨店去重失效、三方商品创建死信时，升级至商品中心技术负责人与招商业务负责人`


责任核验（2026-09-19）：原登记团队未找到可核实的指派记录，保留在全库治理原始基线与责任核验清单；不将代理源码审校等同于团队责任确认。实际审校者见 review.json。
## 证据规则

证据优先级：

1. 当前代码行为
2. 已确认的业务人员口径
3. 需求或设计文档

来源冲突时，保留冲突和影响范围，不自行融合。

## 术语与对象

| 术语或对象 | 当前含义 | 适用范围 |
|---|---|---|
| 申码 | 商品首营申请，包括新品和非新品 | 合营、三方 |
| applyType | 申码类型：1=新品（标品），2=非新品（商品） | 合营、三方 |
| businessModel | 经营模式：1=自营，2=合营，3=三方 | 全范围 |
| 电子首营（DZSY） | 新品按 authType 分资质 MQ、同步手签或不推送；基本码回写是独立消息入口 | 合营新品 |
| 行业库匹配 | 与数据中台/速药通行业库进行标品匹配 | 合营、三方 |
| 跨店申码 | 一个店铺已申码成功的商品自动复制到其他关联店铺 | 合营新品 |
| erpNo | 三方商品编码，用于三方商品唯一标识 | 三方 |
| 数药通对码 | 三方商品与平台标品的匹配过程 | 三方 |

## 生命周期地图

```text
合营申码候选选择
  -> Web 层 salesApplyPage 补齐 branchId 并透传 CC
  -> CC 按本级、上级、标品候选查询
  -> newProductType 分别固定为 0、2、1
  -> first_sale_time 作为返回字段，不作为当前三年筛选或类型判定门禁

合营批量导入老品匹配
  -> 行业库返回候选 ERP 编码
  -> CC getItemStoreIdInfo(type=1) 透传 Mapper
  -> 按本分公司、有库存、ERP 启用可售、经营简码非空、原品和特殊展示标记筛选
  -> 按经营模式、更新时间排序取一条；没有 first_sale_time 三年条件

合营申码提交
  -> Web 层校验（供应商资质、合同有效期、DZSY Token、经营范围）
  -> CC 层 saveSalesApply（参数校验、applyType 分流）
  -> applyType=1: authType=0/1 发资质 MQ；2 同步手签；空值 TO_SUBMIT、不推送
  -> applyType=2: 非新品 → ERP 推送（MQ: item_sales_apply_to_erp）
  -> ERP 消费端只回写申码状态、ERP 单号、erpNo、失败原因和通知，不创建门店商品

跨店申码是独立 MQ 阶段（item-cc_auto-cross-store-apply）
  -> source 分流与目标店铺资格按 PA-APPLY-006 核验
  -> 不由前序 ERP 返回成功推断全部跨店已触发或已完成

三方申码创建
  -> 页面导入 / 开放平台同步 / 一键匹配
  -> createThirdGoodsOriginal（原始记录）或 createThirdGoods（申码记录）
  -> erpNo 去重过滤（商品表 + 申码表）
  -> 行业库匹配（MQ: item_matching_industry_libraries）
  -> 匹配结果回写（待发布 / 待确认 / 匹配失败）
  -> 经营范围校验 + 生产企业名称校验
  -> 批量发布或单条提交

失败重提
  -> retrySalesApplyFail（同批 erpNo 保留最后遇到的输入，再做存在性与经营范围校验）
  -> 已存在或超范围更新为提交失败；简码非空且范围通过才设待发布
  -> 简码为空时不在该分支重设状态；成功通知另受 COMPLETED 条件约束
```

## 系统入口与职责

| 入口类型 | 仓库或系统 | 入口 | 当前职责 |
|---|---|---|---|
| HTTP | jzt-item-web | `POST /item/salesApply/saveSalesApply` | 合营申码页面提交 |
| HTTP | jzt-item-web | `POST /item/store/salesApplyPage` | 合营首营商品列表查询，本级/上级/标品固定返回新品类型 0/2/1 |
| HTTP | jzt-item-web | `POST /item/salesApply/matchingItemStore` | 合营批量导入老品匹配，按当前商品条件排序取一条，无三年购进日期过滤 |
| HTTP | jzt-item-web | `POST /item/salesApply/getApplyForFastApply` | 快速申码预检 |
| HTTP | jzt-item-web | `POST /item/salesApply/getItemStoreInfoByMatchingIndustry` | 行业库匹配查询 |
| HTTP | jzt-item-web | `POST /item/third/salesApply/uploadSfExcel` | 三方申码 Excel 导入 |
| HTTP | jzt-item-web | `POST /item/third/salesApply/matchingSfItemStore` | 三方商品匹配 |
| HTTP | jzt-item-web | `POST /item/third/salesApply/oneClickMatchingUploadExcel` | 三方一键匹配 |
| HTTP | jzt-item-web | `POST /open/sync/createThirdGoods` | 开放平台三方商品创建 |
| Dubbo | jzt-item-cc | `ItemSalesApplyApi#saveSalesApply` | 合营申码核心保存和分流 |
| Dubbo | jzt-item-cc | `ItemSalesApplyToThirdApi#createThirdGoods` | 三方申码创建和对码 |
| Dubbo | jzt-item-cc | `ItemSalesApplyToSfApi#retrySalesApplyFail` | 三方申码失败重提 |
| MQ Consumer | jzt-item-consumer | `AutoCrossStoreApplyListener` | 自动跨店申码消费 |
| MQ Consumer | jzt-item-consumer | `SalesApplyToSYListener` | 消费独立首营基本码回写消息、获取 Token 后调用 sendBaseNoToSY；不是资质推送消息的直接消费者 |
| MQ Consumer | jzt-item-consumer | `ThirdItemCreateListener` | 三方商品创建同步消费 |
| MQ Consumer | jzt-item-consumer | `RetrySalesApplyFailToCommitListener` | 三方申码失败重提消费 |

## 生命周期文档

- [合营申码提交与分流](lifecycle/hybrid-apply-submit.md)
- [三方申码创建与匹配](lifecycle/third-apply-create.md)
- [跨店申码](lifecycle/cross-store-apply.md)
- [电子首营推送](lifecycle/dzsy-push.md)
- [三方申码失败重提](lifecycle/third-apply-retry.md)

## 规则索引

| 规则 | 含义 | 状态 |
|---|---|---|
| [PA-APPLY-001](rules/PA-APPLY-001.md) | 合营正式提交分流：新品按 authType 分资质 MQ、同步手签或暂存；非新品走 ERP | 有效 |
| [PA-APPLY-002](rules/PA-APPLY-002.md) | 合营候选新品类型与非新品提交提示：固定候选类型，当前无三年日期门禁 | 有效 |
| [PA-APPLY-003](rules/PA-APPLY-003.md) | 合营经营范围校验：仅商业企业校验经营简码范围 | 有效 |
| [PA-APPLY-004](rules/PA-APPLY-004.md) | 三方申码 erpNo 双重去重：商品表和申码表联合过滤 | 有效 |
| [PA-APPLY-005](rules/PA-APPLY-005.md) | 三方申码行业库匹配状态机 | 有效 |
| [PA-APPLY-006](rules/PA-APPLY-006.md) | 跨店申码自动触发与店铺过滤规则 | 有效 |
| [PA-APPLY-007](rules/PA-APPLY-007.md) | 特管药品三方申码拦截 | 有效 |
| [PA-APPLY-008](rules/PA-APPLY-008.md) | 三方申码生产企业名称一致性校验 | 有效 |
| [PA-APPLY-009](rules/PA-APPLY-009.md) | 合营申码状态锁定与重提交防护 | 有效 |
| [PA-APPLY-010](rules/PA-APPLY-010.md) | 合营采购渠道自动分配规则 | 有效 |

## 完成条件

- 合营申码：核对 `item_sales_apply` 和 `item_certificate` 的实际写入；正式非新品提交调用 ERP MQ，新品按 authType 分别核验资质 MQ、同步手签结果或空值暂存，不能统一以“对应 MQ 发出”作为完成条件
- ERP 消费端：非新品申码消费 `item_sales_apply_to_erp` 后，成功时回写 `extract_billid`、`license_status` 和必要的 `erp_no`，失败时回写 `sales_apply_status=SUBMIT_FALSE` 与 `fail_reason`；该链路不创建 `item_store_info`
- 三方申码：申码记录写入 `item_sales_apply`，行业库匹配 MQ 发出，匹配结果回写申码记录状态
- 跨店申码：目标店铺申码记录创建，跨店标签更新
- 电子首营：资质 MQ、同步手签和独立基本码回写分别核验其触发、返回与外部回执；Token 获取或本地调用成功不证明全部链路已完成
- 失败重提：核对 erpNo 过滤、经营范围分支和批量更新后的逐条状态；空简码分支保留输入状态，不保证都成为待发布，也不保证发出创建成功通知

## 查询建议

- 业务关键词：`合营申码、三方申码、跨店申码、电子首营、行业库匹配、失败重提、首批购进日期`
- 核心符号：`ItemSalesApplyApiImpl、ItemStoreInfoApiImpl、ItemSalesApplyToThirdApiImpl、AutoCrossStoreApplyListener、SalesApplyToSYListener`
- 精确数据：`item_sales_apply、item_certificate、item_store_info.first_sale_time、item_third_store_original_info、Topics.AUTO_CROSS_STORE_APPLY、Topics.SALES_APPLY_TO_SY`

## 当前证据边界

Wiki 版本和仓库 commit 基线见 [.wiki-state.json](.wiki-state.json)。

当前逐卡语义审校日期以 `review.json` 为准；PA-APPLY-001、PA-APPLY-002、PA-APPLY-004 的既有审校为 2026-09-19。2026-09-20 仅针对本页、验证矩阵和失败重提生命周期的残留误写，复核对应源码并同步已审规则，不刷新无关规则日期。修订前文本和本轮证据见 `../governance/v3.7.0/residual-capability-source-review.json`。

当前候选列表中，本级、上级、标品 `newProductType` 分别固定为 0、2、1；批量匹配没有三年购进日期过滤；非新品正式提交的购进次数固定为 0，返回 `statusHint=1`，不因日期阻断。新品正式提交按 authType 分路，不能把资质 MQ、同步手签、独立基本码回写混为同一阶段。失败重提的 CC 与 Consumer 各有实现，MQ 监听器调用 Consumer 本地实现，其异常重投边界见对应生命周期。

历史三年门禁的业务意图未获确认；当前实现与历史要求是否应一致另列待确认，不把文档纠错当作业务确认。外部运行、配置生效值、DB/MQ 和投影结果未验证。自营普通商品维护或活动品创建不进入本能力申码状态机；三方工艺弱匹配/变量复用、MQ 批量创建单条异常缺失败记录等既有风险继续保留。

## 已处置记录

| ID | 原 TODO | 状态 | 优先级 | 处置证据 |
|---|---|---|---|---|
| PA-TODO-001 | ERP 消费端已核验并写回完成条件 | `resolved` | P0 | ERP 消费端普通分支与共享审核分支均完整核验，成功时回写 extract_billid/license_status/erp_no，失败时回写 sales_apply_status=SUBMIT_FALSE 与 fail_reason |
| PA-TODO-002 | batchSaveSaleApplySfByMq 事务边界已核验 | `confirmed-risk` | P1 | 单条异常只回滚并记录日志、不落失败申码记录的行为已确认。风险：MQ 批量创建中某条异常后无法追踪失败商品。需业务确认是否增加失败记录补偿机制 |
| PA-TODO-003 | 自营商品创建已核验为非本能力范围 | `dismissed` | P2 | businessModel=1 的普通商品维护或一品多码活动品创建不进入 item_sales_apply 申码状态机，属 multiple-code 能力范围 |
| PA-TODO-004 | 三方行业库工艺标签弱匹配已核验并登记风险 | `confirmed-risk` | P1 | 糖度弱匹配、浓缩三态和人工/天然变量复用已记录于 PA-APPLY-005、PA-V-023 与风险状态；继续等待业务确认是否接受当前口径 |
