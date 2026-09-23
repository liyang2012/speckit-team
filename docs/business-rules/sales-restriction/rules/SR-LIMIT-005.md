# SR-LIMIT-005 限销按渠道独立维护（B2B/智药通）

## 状态

有效（当前源码范围）；2026-09-19 核验。环境配置、DB/ES 投影结果及页面行为未执行运行验证。

## 规则

`limit_source` 以逗号拆分，精确包含 `btwob` / `zyt` 时分别构建 B2B / 智药通的 reject、only、white 字段，不是任意子串命中。渠道字段独立不表示商品一定可售，其他门禁仍生效。

| 类型 | B2B字段 | 智药通字段 |
|---|---|---|
| 禁销 | reject_yjj_to | reject_zyt_to |
| 专销 | only_yjj_to | only_zyt_to |
| 白名单 | white_yjj_to | white_zyt_to |

B2B token保留 isShow；智药通固定使用 `0-`，所以不能声称两渠道展示策略完全相同。运行时 `checkLimitSale` 只按 saleType=1/2 选取对应字段；渠道未识别不增加本方法限销。

## 适用范围

- 包含：渠道维度的限销独立配置、`limit_source` 字段解析、ES 字段按渠道拆分
- 排除：渠道本身的定义和管理（属于 DistributionChannelEnum）、前台渠道路由

## 必要结果

| 表面 | 必须成立的结果 |
|---|---|
| ES 字段 | 按渠道拆分为独立的 `reject_*_to` / `only_*_to` / `white_*_to` |
| 运行时校验 | 不同渠道查询返回独立的限销结果 |

## 代码证据

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/ItemLimitSaleListener.java`：initRejectAndOnly精确拆分及渠道展示差异，Kafka发送边界
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/enums/SaleChannelEnum.java`：btwob/zyt
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/store/enums/DistributionChannelEnum.java`：对外渠道键
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/limitSale/service/ItemLimitSaleEsHandler.java#checkLimitSale`：saleType选择

## 验证案例

- **前提**：仅btwob禁销且其他门禁正常
- **动作**：分别用saleType=1/2判定
- **结果**：B2B匹配禁销，智药通不受此记录阻断

- **前提**：btwob,zyt同时配置且is_show=1
- **动作**：构建token
- **结果**：B2B前缀1-，智药通前缀0-

- **前提**：limit_source含前后空格
- **动作**：源码按逗号split后contains
- **结果**：不自动trim，不可按模糊包含推断匹配

## 异常与补偿

渠道字段在同一次消息构建中装配，但最终投影未验证。逐商品异常可能被捕获，Kafka异步结果未等待；必须核对两个渠道字段，不能仅凭Consumer返回认定更新成功。

## 当前代码风险

智药通固定0-与B2B不同；陈旧投影及未标准化渠道字符串可能影响命中。当前无运行验证。

## 来源与冲突

- 代码行为：渠道拆分逻辑在 `ItemLimitSaleListener` 中核验，渠道枚举在 `DistributionChannelEnum` 中确认。
- 业务人员口径：未提供额外口径。
- 需求或设计文档：未找到独立需求文档。
- 冲突：无。

## 维护信息

- 最后核验：2026-09-19
- 关联规则：`SR-LIMIT-002`（规则维度）、`SR-LIMIT-001`（校验优先级）
- 关联需求：无
