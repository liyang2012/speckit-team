# 限购业务规则

本目录是商品域限购业务的事实入口。限购以门店商品为主体，限制客户的购买数量、购买次数或有效购买步长。

限购不包含营销活动限销、专销、禁销、`LIMIT_SALE`、`limitSaleSign` 或 `item_active_limit`。

## 强制规则

证据优先级：

1. 当前代码行为。
2. 业务人员口径。
3. 需求文档。

修改限购相关行为时必须：

1. 识别受影响的 `PR-*` 规则编号。
2. 重新核验 `jzt-item-web`、`jzt-item-cc`、`item-front-server`、`item-front-web` 和 `jzt-item-consumer` 中的当前行为。
3. 同步更新规则卡、[限购生命周期](lifecycle/purchase-restriction.md)、[限购审核流程](lifecycle/purchase-restriction-audit.md)和[验证矩阵](verification/lifecycle-cases.md)。
4. 按场景核验 MySQL、客户关系、变更记录、订单 Redis、ES、`hasRestricted`、MQ 和活动品投影。

## 术语和数据

| 术语 | 当前含义 |
|---|---|
| 额度限购 | 日、周、月累计最大数量或次数，以及单笔订单最大数量 |
| 适用范围 | 区域、客户类型、指定客户和客户标签共同决定的限购客户范围 |
| 起订数量 | `startNum`，一次购买的有效起始数量 |
| 最小可售单位 | `minUnit`，可拆零商品的购买和增减数量单位 |
| 购买步长 | 大小包装、拆零、小数属性、`startNum` 和 `minUnit` 共同计算出的加购、减购和最小可售数量 |
| 有限购标记 | `hasRestricted`，当前只反映数量和次数类额度是否存在 |
| 必要投影 | 某场景完成时必须一致的 DB、Redis、ES、MQ 或活动品结果 |

核心数据：

- `item_restrict`：额度、适用范围、起订量、最小可售单位和 `has_restricted`。
- `item_restrict_cust`：限购规则与指定客户关系。
- `item_restrict_cust_change_record`：指定客户增删变更记录。

## 业务入口

| 仓库 | 入口 | 主要职责 |
|---|---|---|
| `jzt-item-web` | `/item/restrict` | 自营、合营限购查询、审核、维护、导入和删除 |
| `jzt-item-web` | `/item/third/restrict` | 三方限购维护、导入、查询和删除 |
| `jzt-item-cc` | `ItemRestrictApiImpl` | 主表、客户关系、审核、日志和下游同步 |
| `item-front-server` | `ItemRestrictServiceImpl` | 客户适用范围、购买步长和库存不足判定 |
| `item-front-web` | `BullProurementServiceImpl#getCustCartNum` | 批量采购场景按开关消费日、月限购数量 |
| `jzt-item-consumer` | 限购 MQ Listener | ES、`hasRestricted`、批量客户关系和活动品投影 |
| `jzt-item-web` / `jzt-item-cc` | 限购修复入口 | 按商品重发 ES、全量重发 ES、初始化 `hasRestricted` |

## 生命周期地图

```text
页面维护 / Excel 导入 / 批量维护
  -> ItemRestrictController / ItemThirdRestrictController
  -> 审核配置判断 (PR-AUDIT-001)
  -> 待审核记录 或 ItemRestrictApiImpl
  -> item_restrict
  -> item_restrict_cust (PR-CUST-001)
  -> item_restrict_cust_change_record
  -> 订单 Redis / 商品 ES / hasRestricted / 活动品投影

前台查询或加购
  -> ItemRestrictDubboImpl
  -> ItemRestrictServiceImpl
  -> 适用客户匹配
  -> 额度字段
  -> 起订量和最小可售单位
  -> 包装步长和库存不足判定

购物中心查询 / 批量采购
  -> 独立查询或采购规则开关
  -> 渠道自己的客户匹配和额度比较
  -> 不得默认与标准前台查询完全一致

三方限购 (PR-THIRD-001)
  -> ItemThirdRestrictController（独立入口）
  -> type + count 模型（非分列额度）
  -> 客户大分类映射
  -> 导单系数联动

消息失败或投影不一致
  -> RocketMQ 重试 / 按商品重发 / 全量重发 / 标记初始化
  -> 回查全部必要投影
```

## 规则索引

| 规则 | 含义 |
|---|---|
| [PR-QUOTA-001](rules/PR-QUOTA-001.md) | 购买额度与适用客户范围 |
| [PR-STEP-001](rules/PR-STEP-001.md) | 起订量、最小可售单位与包装步长 |
| [PR-CHANNEL-001](rules/PR-CHANNEL-001.md) | 不同查询和采购渠道的限购消费边界 |
| [PR-SYNC-001](rules/PR-SYNC-001.md) | 限购投影、重试和修复完成条件 |
| [PR-AUDIT-001](rules/PR-AUDIT-001.md) | 限购变更审核配置与前置锁定 |
| [PR-CUST-001](rules/PR-CUST-001.md) | 限购客户关系管理与变更追踪 |
| [PR-THIRD-001](rules/PR-THIRD-001.md) | 三方限购经营模式差异 |

一品多码只负责限购规则向活动品的复制和投影，见 [MC-RESTRICT-001](../multiple-code/rules/MC-RESTRICT-001.md)。

## 完成条件

限购维护完成不能只依据接口返回、数据库主表写入或消息发送成功。必须按具体场景确认：

- `item_restrict` 当前值正确。
- 指定客户关系和客户变更记录正确。
- 额度和客户范围在审核通过后生效；三方包装和步长字段需额外检查审核前副作用。
- 订单 Redis 中的日、周、月限制正确。
- 商品 ES 中的额度、适用范围和购买步长正确。
- `hasRestricted` 的 DB 和 ES 投影正确。
- 关联活动品需要投影时，其 DB、Redis 和 ES 与原品规则一致。
- 实际消费渠道已按其当前实现核验，不能以标准前台查询结果替代购物中心或批量采购结果。
- 使用修复入口后必须回查目标数据；接口返回或异步任务启动不代表修复完成。

## 查询建议

- 业务关键词：`限购`、`购物中心限购`、`批量采购限购`、`起订量`、`最小可售单位`
- 核心符号：`ItemRestrictApiImpl`、`ItemRestrictServiceImpl`、`BullProurementServiceImpl#getCustCartNum`
- 精确数据与消息：`item_restrict`、`item_restrict_cust`、`SAVE_ITEM_RESTRICT_CUST_RELATION`、`HAS_RESTRICTED_SEND`、`JZZC_ITEM_RESTRICT`
- 修复入口：`/schedule/initRestrictIdToEsByItemStoreId`、`SyncTaskApiImpl#syncRestrictToEs`、`initHasRestrictedHandler`

## 当前证据边界

Wiki 版本和仓库 commit 基线见 [.wiki-state.json](.wiki-state.json)。

目录于 2026-06-24 按五个 Java 仓库当前代码复核。业务人员已明确限购与限销是完全不同的业务；未提供字段级例外口径。购物中心查询、批量采购的名称导入与商品编码/订单号导入、独立客户关系 API 和修复任务的当前行为已作为渠道差异或风险记录，不擅自改写为统一业务口径。

### 候选运行备注（Run codex-purchase-restriction-20260624）

`ItemStoreInfoApiImpl.java` 自 revision 8 的变更属于首销时间阈值查询，与限购投影无关；`MC-RESTRICT-001` 外部规则基线已捕获且未漂移，但不等同于人工接受。已知风险及其正式整改状态见 [deep-scan-conflicts.md](deep-scan-conflicts.md) 和 `risk-review.json`。
