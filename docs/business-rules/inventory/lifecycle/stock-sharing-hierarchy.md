# 库存展示与不共享原因

## 入口与处理过程

2026-09-19 核验的是组装阶段的当前源码：`StockRule` 消费 STOCK_DATA，`SaleInventoryReasonRule` 消费共享开关、STOCK_LEVEL_DATA 与 STOCK_NO_SHARE_DATA。它们不在此阶段写库存或禁止共享表，不能据此声明缓存变更立即生效。

### 三级展示

缺少整个库存数据集时直接返回；有数据集但商品未命中时三个数量置零。三级均零显示“0”；合营/三方或上两级均零时只显示本级，否则显示“本级/上级/上上级”。本规则不决定下单顺序或购买按钮。`supupsItemStoreId` 赋值当前存在自身赋自身的代码，保留源码风险。

### 原因优先级

非自营 → 分公司未共享 → 冷藏且冷藏共享关闭 → 当前商品出现在两个禁止共享数据集之一 → 非三方活动品的原品出现在数据集之一。命中后合并上级/上上级标志；没有命中时不会显式清除对象旧原因。来源枚举仅标识手动、限销、销售限制黑名单、指定人员开票四种来源，不证明生成链路已审校。

### 库存等级

StockStatusEnum 对特殊字符串 999999999999 返回 -1；天数 >60 返回 1，30≤天数<60 返回 2，7≤天数<30 返回 3，其余返回 4。因此 60 当前返回 4。该边界作为现状记录，未据经验修改实现。

## 完成条件

在已提供的数据集和开关值下，响应数量、展示字符串、原因与等级符合上述源码分支。数据加载、缓存刷新及页面真实行为未运行验证。

## 失败与补偿

这些规则是内存组装/枚举计算，没有在本阶段声明异步补偿。对象复用与缺数场景应单独验证；不能把未匹配原因当作共享必定可用。

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/v2/assembly/rule/StockRule.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/v2/assembly/rule/SaleInventoryReasonRule.java`
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/store/enums/StockStatusEnum.java`

## 关联规则

- [INV-STOCK-002](../rules/INV-STOCK-002.md)
- [INV-STOCK-003](../rules/INV-STOCK-003.md)
- [INV-STOCK-005](../rules/INV-STOCK-005.md)
