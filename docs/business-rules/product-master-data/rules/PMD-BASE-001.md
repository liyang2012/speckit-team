# PMD-BASE-001 标品编辑按基本码更新属性、按标品ID更新品牌

## 状态

有效。最后核验：2026-09-19。当前源码审校；运行行为未验证。

## 规则

`saveItemBaseInfo` 先按 itemId 查标品，不存在返回失败；在本地事务内保存销售分类、图片和品牌，再执行 updateItemBaseInfo。其 SQL 按 base_no 更新关联词、is_has_brand 和扩展属性，没有默认版本或 is_delete 条件；同基本码所有匹配记录受影响。品牌三个字段在 item_base_info 由 updateItemBaseBrandInfo 按 item_id 更新。

`saveBaseBrand` 只在新品牌集合非空时删除并重建当前 itemId 的 item_base_brand_ref；传空集合会清空主表品牌字段，但不会删除旧关联表记录。不能将 WHERE item_id 的品牌主表 SQL 等同于关联表更新。

## 适用范围

仅本文命名入口和所列条件；其他入口、数据库物理约束及运行投影需要分别验证。

## 必要结果

应分别观察 item_base_info 同基本码属性、当前 itemId 品牌字段，以及 item_base_brand_ref；不能以单个版本返回成功证明这些表值语义一致。

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/base/service/ItemBaseInfoDubboApiImpl.java`：本轮读取的当前实现。
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/base/ItemBaseInfoMapper.xml`：本轮读取的当前实现。

## 验证案例

见 `verification/lifecycle-cases.md` 中关联本规则的场景。案例是验收定义，本轮未执行业务请求或重跑历史业务测试。

## 异常与补偿

本地 @Transactional 覆盖保存；数据库异常传播。提交后外部同步不随本地事务回滚。

## 当前代码风险

空品牌集合保留旧 item_base_brand_ref，而主表品牌被清空；属性又按基本码跨版本写入，需业务评估这些不一致边界。

## 来源与冲突

- 代码行为：本轮逐段读取以上当前源码，具体规则、事务、顺序、异常核验见结构化审校报告。
- 业务人员口径：未新增确认；历史口径不覆盖本轮观测到的源码变化。
- 需求或设计文档：不代替当前实现。
- 冲突：旧文档与当前源码的差异已按本文更正；尚未取得运行证据。

## 维护信息

- 最后核验：2026-09-19
- 关联需求：未新增
