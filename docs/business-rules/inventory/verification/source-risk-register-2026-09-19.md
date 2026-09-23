# inventory 源码风险跟踪

2026-09-19当前源码取证后的正式登记。全部identified、Owner/Reviewer待指定，业务源码未修改，运行未验证。检查触发、证据和后续入口与risk-review.json对应；矩阵均为未执行预期。

<a id="risk-inv-stock-006-1e2a82107144"></a>

## RISK-INV-STOCK-006-1E2A82107144

- 来源Gap：COV-1E2A82107144。
- 规则：[INV-STOCK-006](../rules/INV-STOCK-006.md)。
- 现行事实与处置：当前源码审校已确认：扣减/回退锁不同且仅有5秒租约；主流程逐条读改写，不能据锁存在证明异类操作并发安全。realStorageSync 未实现。源码风险保留开放，本轮未连接中间件。 关联INV-STOCK-006，原文档误写已纠正，业务源码未修改；配置与投影实际运行未验证，维护Owner/Reviewer待指定。具体复核触发：代码/配置/调用方变化或获得异常运行输入时，按关联规则矩阵逐项验证，不以消息发送或静态文档关闭风险。
- 验证入口：[生命周期矩阵](lifecycle-cases.md)；本轮未执行。

<a id="risk-inv-stock-001-3da696a90927"></a>

## RISK-INV-STOCK-001-3DA696A90927

- 来源Gap：COV-3DA696A90927。
- 规则：[INV-STOCK-001](../rules/INV-STOCK-001.md)。
- 现行事实与处置：当前源码审校已确认：5 秒锁租约、相同版本重复处理及失败后成功返回均是当前源码边界。应通过失败日志、指标、两类 AMS 表和实际投影对账验证；本轮不修改该实现，运行与并发风险待专项验证。 关联INV-STOCK-001，原文档误写已纠正，业务源码未修改；配置与投影实际运行未验证，维护Owner/Reviewer待指定。具体复核触发：代码/配置/调用方变化或获得异常运行输入时，按关联规则矩阵逐项验证，不以消息发送或静态文档关闭风险。
- 验证入口：[生命周期矩阵](lifecycle-cases.md)；本轮未执行。

<a id="risk-inv-stock-006-7b8157fef872"></a>

## RISK-INV-STOCK-006-7B8157FEF872

- 来源Gap：COV-7B8157FEF872。
- 规则：[INV-STOCK-006](../rules/INV-STOCK-006.md)。
- 现行事实与处置：当前源码审校已确认：锁 | 同类操作使用固定锁；异类并发和租约超时效果未验证 关联INV-STOCK-006，原文档误写已纠正，业务源码未修改；配置与投影实际运行未验证，维护Owner/Reviewer待指定。具体复核触发：代码/配置/调用方变化或获得异常运行输入时，按关联规则矩阵逐项验证，不以消息发送或静态文档关闭风险。
- 验证入口：[生命周期矩阵](lifecycle-cases.md)；本轮未执行。

<a id="risk-inv-stock-002-837a7849fda1"></a>

## RISK-INV-STOCK-002-837A7849FDA1

- 来源Gap：COV-837A7849FDA1。
- 规则：[INV-STOCK-002](../rules/INV-STOCK-002.md)。
- 现行事实与处置：当前源码审校已确认：当前 `o.setSupupsItemStoreId(o.getSupupsItemStoreId())` 是自赋值，不能据此证明上上级商品 ID 已由预取结果补齐；本轮记录源码风险，不修改业务实现。 关联INV-STOCK-002，原文档误写已纠正，业务源码未修改；配置与投影实际运行未验证，维护Owner/Reviewer待指定。具体复核触发：代码/配置/调用方变化或获得异常运行输入时，按关联规则矩阵逐项验证，不以消息发送或静态文档关闭风险。
- 验证入口：[生命周期矩阵](lifecycle-cases.md)；本轮未执行。

<a id="risk-inv-stock-004-8f41b49fa541"></a>

## RISK-INV-STOCK-004-8F41B49FA541

- 来源Gap：COV-8F41B49FA541。
- 规则：[INV-STOCK-004](../rules/INV-STOCK-004.md)。
- 现行事实与处置：当前源码审校已确认：MQ | 提交后尝试发送库存变更；消费结果未验证 关联INV-STOCK-004，原文档误写已纠正，业务源码未修改；配置与投影实际运行未验证，维护Owner/Reviewer待指定。具体复核触发：代码/配置/调用方变化或获得异常运行输入时，按关联规则矩阵逐项验证，不以消息发送或静态文档关闭风险。
- 验证入口：[生命周期矩阵](lifecycle-cases.md)；本轮未执行。

<a id="risk-inv-stock-004-9f1060f53db0"></a>

## RISK-INV-STOCK-004-9F1060F53DB0

- 来源Gap：COV-9F1060F53DB0。
- 规则：[INV-STOCK-004](../rules/INV-STOCK-004.md)。
- 现行事实与处置：当前源码审校已确认：清零接口信任调用方提供的 ID 范围；无汇总行时跳过库存更新。Redis 初始化的计数条件包含 reservation_storage>0，而分页 SQL 未含该条件，扫描覆盖效果需专项验证。 关联INV-STOCK-004，原文档误写已纠正，业务源码未修改；配置与投影实际运行未验证，维护Owner/Reviewer待指定。具体复核触发：代码/配置/调用方变化或获得异常运行输入时，按关联规则矩阵逐项验证，不以消息发送或静态文档关闭风险。
- 验证入口：[生命周期矩阵](lifecycle-cases.md)；本轮未执行。

<a id="risk-inv-stock-003-cea7d20bc935"></a>

## RISK-INV-STOCK-003-CEA7D20BC935

- 来源Gap：COV-CEA7D20BC935。
- 规则：[INV-STOCK-003](../rules/INV-STOCK-003.md)。
- 现行事实与处置：当前源码审校已确认：无命中分支时源码没有显式清除旧 saleInventoryReason；是否存在对象复用需结合调用场景验证。配置、缓存时效和运行效果本轮未验证。 关联INV-STOCK-003，原文档误写已纠正，业务源码未修改；配置与投影实际运行未验证，维护Owner/Reviewer待指定。具体复核触发：代码/配置/调用方变化或获得异常运行输入时，按关联规则矩阵逐项验证，不以消息发送或静态文档关闭风险。
- 验证入口：[生命周期矩阵](lifecycle-cases.md)；本轮未执行。

<a id="risk-inv-stock-005-d7cf90ed9a88"></a>

## RISK-INV-STOCK-005-D7CF90ED9A88

- 来源Gap：COV-D7CF90ED9A88。
- 规则：[INV-STOCK-005](../rules/INV-STOCK-005.md)。
- 现行事实与处置：当前源码审校已确认：60 天落入缺货分支是当前代码边界。是否符合业务预期需另行确认；本次仅准确记录，不自动修复枚举或把风险标为解决。 关联INV-STOCK-005，原文档误写已纠正，业务源码未修改；配置与投影实际运行未验证，维护Owner/Reviewer待指定。具体复核触发：代码/配置/调用方变化或获得异常运行输入时，按关联规则矩阵逐项验证，不以消息发送或静态文档关闭风险。
- 验证入口：[生命周期矩阵](lifecycle-cases.md)；本轮未执行。
