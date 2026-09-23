# 标品编辑与条件通知

## 触发条件与入口

saveItemBaseInfo：读取标品→保存分类→比较旧图→保存图片品牌与属性→本地提交→按条件顺序通知。

## 核心业务对象

对象、条件和范围与下列关联规则一致；入口同名不意味着跨仓自动汇聚。

## 正常处理过程

### PMD-BASE-001

`saveItemBaseInfo` 先按 itemId 查标品，不存在返回失败；在本地事务内保存销售分类、图片和品牌，再执行 updateItemBaseInfo。其 SQL 按 base_no 更新关联词、is_has_brand 和扩展属性，没有默认版本或 is_delete 条件；同基本码所有匹配记录受影响。品牌三个字段在 item_base_info 由 updateItemBaseBrandInfo 按 item_id 更新。

`saveBaseBrand` 只在新品牌集合非空时删除并重建当前 itemId 的 item_base_brand_ref；传空集合会清空主表品牌字段，但不会删除旧关联表记录。不能将 WHERE item_id 的品牌主表 SQL 等同于关联表更新。

### PMD-BASE-002

保存处于 @Transactional，发送逻辑注册 afterCommit。通知有条件，不能固定表述为每次发送 7 条以上：销售分类调用在前；baseNo 非空才查全部 itemIds 发三方与自营合营基础同步；图片同步默认版本按 baseNo、其他按 itemId；品牌变更事件用当前 itemId；通用名经营简码通知执行。

classifyList 有勾选 isSync 的分类才发通用名挂网分类通知；默认版本才通知采购主图；仅图片新旧对比确有变化才发 thirdItemPicChange；默认版本且品牌编码变化才通知搜索聚合。图片对比发生在删除旧图前，图片变化事件发生在事务提交后。

## 状态变化与必要结果

应分别观察 item_base_info 同基本码属性、当前 itemId 品牌字段，以及 item_base_brand_ref；不能以单个版本返回成功证明这些表值语义一致。

本地数据提交与符合条件的事件触发应分开验证；MQ 接收、消费者处理和 ES/外围完成属于运行证据，当前未验证。

## 失败表现

本地 @Transactional 覆盖保存；数据库异常传播。提交后外部同步不随本地事务回滚。

afterCommit 中顺序发送，没有逐条异常隔离；前一发送抛异常可阻断后续发送，已提交 DB 不回滚。未核实统一补偿任务，不能承诺自动一致。

## 重试与补偿

本轮未执行运行请求，也未证明外部投影最终完成。重试必须依据具体调用方或消费者实现，不由 MQ 名称推断。

## 并发、顺序与幂等

空品牌集合保留旧 item_base_brand_ref，而主表品牌被清空；属性又按基本码跨版本写入，需业务评估这些不一致边界。

提交后事件顺序调用存在部分发送边界，不能将接口成功或第一条事件发送当作全部投影完成。

## 关联规则

`PMD-BASE-001`, `PMD-BASE-002`

## 代码证据

- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/base/ItemBaseInfoMapper.xml`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/base/service/ItemBaseInfoDubboApiImpl.java`

## 验证案例

见 verification/lifecycle-cases.md。2026-09-19 为源码审校日期，不是运行验证日期。
