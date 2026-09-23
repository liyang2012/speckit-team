# PRICE-015 开放平台价格策略

## 状态

有效。最后核验：2026-09-19（Codex 当前源码审校；未执行业务运行验收）。

## 规则

`insertOrUpdate` 要求恰好一个店铺。自定义策略（1）必须提供关系；九州众采策略（2）不保存自定义关系。新增默认启用；新增/从禁用改启用均查询同店铺同平台的未删除启用记录，属于应用层查重，未验证数据库唯一约束或并发互斥。

自主定价已配置时，自定义策略拒绝 ERP 商品级（2）和客户级（3）；九州众采大类（1）下的子价格编码也必须属于自主定价编码集合。大类4为开放平台自定义、5为ERP新维护价。关系顺序按请求列表从1递增；客户级 codeKey 为三级价格编码中的 X 替换成 subPriceType，其他大类直接使用 subPriceType。

编辑先更新主表，再物理删除全部旧关系，再批量插入新关系。该实现没有把策略配置同步到ES的调用；查询直接读取开放平台策略表。不能把价格策略索引的其他消费者投影作为本规则必要结果。

## 适用范围

当前列明入口与当前源码；数据库、缓存、消息和下游投影的运行结果未验证。

## 必要结果

| 表面 | 必须成立的结果 |
|---|---|
| DB | 主表与有序关系按上述分支更新；实际提交结果未验证 |
| 自主定价门禁 | ERP2/3拒绝；大类1还校验子类型 |
| 查询 | 按平台、店铺及启用状态读取关系 |

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/openPrice/ItemOpenPriceStrategyApiImpl.java`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/openPrice/ItemOpenPriceStrategyMapper.xml`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/openPrice/ItemOpenPriceStrategyRelationshipMapper.xml`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/dictitem/service/enums/PriceTypeEnum.java`
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/openprice/controller/OpenPriceController.java`

## 验证案例

上述必要结果是源码推导的验证预期；验证矩阵见 `../verification/lifecycle-cases.md`，未执行。

## 异常与补偿

校验阶段捕获异常转失败；写入异常可传播；关系业务校验失败未抛异常，未发现专用自动恢复。

## 当前代码风险

ERP客户级缺三级名称/编码时，insertRelationship 返回失败对象而非抛异常；可能在主表已写或旧关系已删后正常提交。启用查重未见锁，不能保证并发唯一。

## 来源与冲突

- 当前代码为本轮事实来源；业务人员口径未提供，不将未经确认的业务意图写成已满足要求。
- 文档旧描述不符处按当前实现修正；运行行为未验证。

## 维护信息

- 审校者：Codex；核验日期：2026-09-19；依据：当前源码。
- 责任 Owner / Reviewer：待指定；本轮审校者不替代维护责任人。
