# INV-STOCK-003 库存不共享原因优先级链

## 状态

有效；2026-09-19 完成当前源码审校，运行效果未验证。

## 规则

`SaleInventoryReasonRule` 在 `isLoadStock=true` 时、stage=1、顺序 31 装配不共享原因；从 `STOCK_NO_SHARE_DATA` 与 `STOCK_LEVEL_DATA` 读取预取结果，缺失 Map 视为空。

判断顺序为：非自营 → 分公司未开启共享 → 冷藏品且未开启冷藏共享 → 当前商品存在禁止共享或层级信息 → 非三方活动品原品存在相应信息。前三项优先返回固定文案；后两项把禁止共享记录与层级记录的 `suppsFlag`、`supupsFlag` 分别相加，任一和 >=1 生成对应上级/上上级后缀；两者都未命中则后缀为空。

`StockSourceEnum` 定义来源：1 手动、2 上级限销、3 上级销售黑名单、4 上级/上上级指定人员开票。本规则仅消费禁止共享数据，不负责写入策略或商品表。

## 适用范围

- 包含：不共享原因的优先级判定、禁止共享名单管理
- 排除：库存展示格式（属于 INV-STOCK-002）

## 必要结果

| 表面 | 必须成立的结果 |
|---|---|
| 列表响应 | 按上述优先级设置原因及层级后缀；不写 DB/MQ |

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/v2/assembly/rule/SaleInventoryReasonRule.java`：不共享原因优先级链
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/config/enums/StockSourceEnum.java`：禁止共享来源枚举

## 验证案例

1. 三方商品 -> 返回 "非自营商品不共享库存"
2. 自营 + 分支未开启共享 -> 返回 "未开启库存共享"
3. 冷藏品 + 未开启冷藏共享 -> 返回 "冷藏品不允许共享库存"
4. 商品在 no_share_stock_goods 表 + supps_flag=1 -> 返回 "该商品已禁止库存共享（上级）"

## 异常与补偿

本规则不持久化、不定义异步补偿。共享开关经 CommonCacheApi 查询，禁止共享数据由预取提供；未证明修改 DB 后所有节点立即生效。

## 当前代码风险

无命中分支时源码没有显式清除旧 saleInventoryReason；是否存在对象复用需结合调用场景验证。配置、缓存时效和运行效果本轮未验证。

## 来源与冲突

- 代码行为：优先级链在 `SaleInventoryReasonRule` 中核验。
- 业务人员口径：未提供额外口径。
- 需求或设计文档：未找到独立需求文档。
- 冲突：无。

## 维护信息

- 最后核验：2026-09-19（当前源码与文档治理；未执行中间件或业务运行验证）
- 关联规则：`INV-STOCK-002`（三级库存展示）
- 关联需求：无
