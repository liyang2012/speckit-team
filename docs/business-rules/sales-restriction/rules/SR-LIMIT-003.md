# SR-LIMIT-003 展示控制：不可见不可买 vs 可见不可买

## 状态

有效（当前源码范围）；2026-09-19 核验。环境配置、DB/ES 投影结果及页面行为未执行运行验证。

## 规则

普通限销 token 的 `0-/1-` 表示不可见不可买/可见不可买。禁销命中或专销未命中后，`fillData` / `checkIsLimitSale` 检查对应**完整规则字符串**：存在任意 `1-` 就将 `effectiveStatus` 设为 7，否则设为 2。即使匹配的是 `0-` 记录，另一条 `1-` 也可能使结果为 7。智药通在投影时强制 `0-`。

`getIsShowPrice` 在全部有效记录中，筛选 `is_show=1` 且非白名单，按 createTime 倒序取最新 isShowPrice；没有则默认字符串 `1`。联系方式独立取最近一条非空 businessPhone 的记录，不一定来自本次命中的客户或同一渠道。

本卡确认后端状态及字段组装；页面是否隐藏、禁用按钮和展示联系方式是消费契约，当前未运行页面验收。

## 适用范围

- 包含：限销展示控制（`is_show`、`is_show_price`）、effectiveStatus 映射
- 排除：限销校验优先级逻辑（属于 SR-LIMIT-001）、上下架状态（属于 shelf-status）

## 必要结果

| 表面 | 必须成立的结果 |
|---|---|
| 后端DTO | 受限时按完整规则串生成 2/7 和原因映射 |
| 投影消息 | 价格展示和联系人按各自聚合规则生成；ES落点、页面展示未验证 |

## 代码证据

- `item2/jzt-item-cc/jzt-item-infra/src/main/java/com/jzt/zhcai/item/limitSale/entity/ItemStoreLimitSaleDO.java`：展示配置字段
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/limitSale/service/ItemLimitSaleEsHandler.java`：fillData、checkIsLimitSale与返回状态
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/ItemLimitSaleListener.java`：getIsShowPrice、getBusinessMap、智药通0-转换
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/store/enums/SalesAuthorityReasonConstants.java`：原因码与展示顺序；两者不能倒置

## 验证案例

- **前提**：客户命中 0- 禁销，另有 1- 禁销
- **动作**：执行 fillData
- **结果**：按完整串得状态 7

- **前提**：同组所有 token 都以 0- 开头
- **动作**：禁销命中或专销未命中
- **结果**：状态 2

- **前提**：两条可见不可买记录有不同 isShowPrice
- **动作**：Consumer构建投影
- **结果**：取最新 createTime 的非白名单记录；页面行为另验

## 异常与补偿

DTO计算无本地事务；消息构建与ES应用分离。Consumer逐商品捕获发送调用异常，外层重试不能覆盖所有失败。不能以同步延迟会自行恢复替代实际复核。

## 当前代码风险

展示状态、联系人、价格展示来自不同聚合维度，可能不对应同一命中记录；这是当前实现事实，业务意图是否符合预期未确认。

## 来源与冲突

- 代码行为：`is_show` 字段、effectiveStatus 映射和过滤原因常量均在源码中核验。
- 业务人员口径：未提供额外口径。
- 需求或设计文档：未找到独立需求文档。
- 冲突：无。

## 维护信息

- 最后核验：2026-09-19
- 关联规则：`SR-LIMIT-001`（校验优先级）、`SR-LIMIT-002`（规则维度）
- 关联需求：无
