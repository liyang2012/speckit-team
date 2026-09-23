# shelf-status 源码风险跟踪

2026-09-19当前源码取证后的正式登记。全部identified、Owner/Reviewer待指定，业务源码未修改，运行未验证。检查触发、证据和后续入口与risk-review.json对应；矩阵均为未执行预期。

<a id="risk-ss-shelf-002-057610d65d56"></a>

## RISK-SS-SHELF-002-057610D65D56

- 来源Gap：COV-057610D65D56。
- 规则：[SS-SHELF-002](../rules/SS-SHELF-002.md)。
- 现行事实与处置：当前源码审校已确认：聚合被实际调用后，主表字段应与此算法相符；无渠道记录的商品会跳过。运行一致性未验证。 关联SS-SHELF-002，原文档误写已纠正，业务源码未修改；配置与投影实际运行未验证，维护Owner/Reviewer待指定。具体复核触发：代码/配置/调用方变化或获得异常运行输入时，按关联规则矩阵逐项验证，不以消息发送或静态文档关闭风险。
- 验证入口：[生命周期矩阵](lifecycle-cases.md)；本轮未执行。

<a id="risk-ss-shelf-006-0f57e0b7236e"></a>

## RISK-SS-SHELF-006-0F57E0B7236E

- 来源Gap：COV-0F57E0B7236E。
- 规则：[SS-SHELF-006](../rules/SS-SHELF-006.md)。
- 现行事实与处置：当前源码审校已确认：共享QO改变后续日志/时间/消息，形成同请求状态不一致风险；保留待验证，不改业务实现。 关联SS-SHELF-006，原文档误写已纠正，业务源码未修改；配置与投影实际运行未验证，维护Owner/Reviewer待指定。具体复核触发：代码/配置/调用方变化或获得异常运行输入时，按关联规则矩阵逐项验证，不以消息发送或静态文档关闭风险。
- 验证入口：[生命周期矩阵](lifecycle-cases.md)；本轮未执行。

<a id="risk-ss-shelf-004-363cee9508b1"></a>

## RISK-SS-SHELF-004-363CEE9508B1

- 来源Gap：COV-363CEE9508B1。
- 规则：[SS-SHELF-004](../rules/SS-SHELF-004.md)。
- 现行事实与处置：当前源码审校已确认：需核对源消息、原品/活动品原因DB和Redis、目标校验入口；源码治理未验证投递及缓存序列化实际效果。 关联SS-SHELF-004，原文档误写已纠正，业务源码未修改；配置与投影实际运行未验证，维护Owner/Reviewer待指定。具体复核触发：代码/配置/调用方变化或获得异常运行输入时，按关联规则矩阵逐项验证，不以消息发送或静态文档关闭风险。
- 验证入口：[生命周期矩阵](lifecycle-cases.md)；本轮未执行。

<a id="risk-ss-shelf-007-3975b4c12ef9"></a>

## RISK-SS-SHELF-007-3975B4C12EF9

- 来源Gap：COV-3975B4C12EF9。
- 规则：[SS-SHELF-007](../rules/SS-SHELF-007.md)。
- 现行事实与处置：当前源码审校已确认：`ItemSalesApplyApiImpl.isShelfByChannal` 阻断日志直接读取可能为null的storeLicenseStatus；RPC异常可能形成空指针而非正常待上架回退。CC V2/V3也并非一个检查调用覆盖所有店铺，调用方须正确分组。本轮不据此推断部署或运行成功。 关联SS-SHELF-007，原文档误写已纠正，业务源码未修改；配置与投影实际运行未验证，维护Owner/Reviewer待指定。具体复核触发：代码/配置/调用方变化或获得异常运行输入时，按关联规则矩阵逐项验证，不以消息发送或静态文档关闭风险。
- 验证入口：[生命周期矩阵](lifecycle-cases.md)；本轮未执行。

<a id="risk-ss-shelf-003-44c6534e16be"></a>

## RISK-SS-SHELF-003-44C6534E16BE

- 来源Gap：COV-44C6534E16BE。
- 规则：[SS-SHELF-003](../rules/SS-SHELF-003.md)。
- 现行事实与处置：当前源码审校已确认：先校验后去重可误拒绝；并发读计数再写和跨店铺请求只取首商品店铺均需验证，不声明严格全局限额。 关联SS-SHELF-003，原文档误写已纠正，业务源码未修改；配置与投影实际运行未验证，维护Owner/Reviewer待指定。具体复核触发：代码/配置/调用方变化或获得异常运行输入时，按关联规则矩阵逐项验证，不以消息发送或静态文档关闭风险。
- 验证入口：[生命周期矩阵](lifecycle-cases.md)；本轮未执行。

<a id="risk-ss-shelf-002-48fac8eeeaaa"></a>

## RISK-SS-SHELF-002-48FAC8EEEAAA

- 来源Gap：COV-48FAC8EEEAAA。
- 规则：[SS-SHELF-002](../rules/SS-SHELF-002.md)。
- 现行事实与处置：当前源码审校已确认：调用顺序和后置消息失败可能造成渠道/主表短时或持续不一致，需对账；未从源码证明所有入口最终汇聚。 关联SS-SHELF-002，原文档误写已纠正，业务源码未修改；配置与投影实际运行未验证，维护Owner/Reviewer待指定。具体复核触发：代码/配置/调用方变化或获得异常运行输入时，按关联规则矩阵逐项验证，不以消息发送或静态文档关闭风险。
- 验证入口：[生命周期矩阵](lifecycle-cases.md)；本轮未执行。

<a id="risk-ss-shelf-004-6a4e7c9d1f83"></a>

## RISK-SS-SHELF-004-6A4E7C9D1F83

- 来源Gap：COV-6A4E7C9D1F83。
- 规则：[SS-SHELF-004](../rules/SS-SHELF-004.md)。
- 现行事实与处置：当前源码审校已确认：DB写成功后Redis失败、消息达阈值结束，以及写入JSON字符串与读取逗号转换的兼容性须运行核验；未擅自修改业务代码。 关联SS-SHELF-004，原文档误写已纠正，业务源码未修改；配置与投影实际运行未验证，维护Owner/Reviewer待指定。具体复核触发：代码/配置/调用方变化或获得异常运行输入时，按关联规则矩阵逐项验证，不以消息发送或静态文档关闭风险。
- 验证入口：[生命周期矩阵](lifecycle-cases.md)；本轮未执行。

<a id="risk-ss-shelf-008-82574ec742d8"></a>

## RISK-SS-SHELF-008-82574EC742D8

- 来源Gap：COV-82574EC742D8。
- 规则：[SS-SHELF-008](../rules/SS-SHELF-008.md)。
- 现行事实与处置：当前源码审校已确认：V2/V3语义不同；失败ID解析依赖固定文案；putOnCheckCommon未传入渠道且空data分支构造对象不return，null仍可能后续stream异常。保留源码风险与运行缺口。 关联SS-SHELF-008，原文档误写已纠正，业务源码未修改；配置与投影实际运行未验证，维护Owner/Reviewer待指定。具体复核触发：代码/配置/调用方变化或获得异常运行输入时，按关联规则矩阵逐项验证，不以消息发送或静态文档关闭风险。
- 验证入口：[生命周期矩阵](lifecycle-cases.md)；本轮未执行。

<a id="risk-ss-shelf-001-bcd92503ab6e"></a>

## RISK-SS-SHELF-001-BCD92503AB6E

- 来源Gap：COV-BCD92503AB6E。
- 规则：[SS-SHELF-001](../rules/SS-SHELF-001.md)。
- 现行事实与处置：当前源码审校已确认：入口迁移未证明全部完成；V2成本提示与V3拦截有差异。新建ZYT污染共享QO及写入部分成功须运行核验。 关联SS-SHELF-001，原文档误写已纠正，业务源码未修改；配置与投影实际运行未验证，维护Owner/Reviewer待指定。具体复核触发：代码/配置/调用方变化或获得异常运行输入时，按关联规则矩阵逐项验证，不以消息发送或静态文档关闭风险。
- 验证入口：[生命周期矩阵](lifecycle-cases.md)；本轮未执行。

<a id="risk-ss-shelf-005-f5f09eb99a78"></a>

## RISK-SS-SHELF-005-F5F09EB99A78

- 来源Gap：COV-F5F09EB99A78。
- 规则：[SS-SHELF-005](../rules/SS-SHELF-005.md)。
- 现行事实与处置：当前源码审校已确认：未知非空changeLogType未命中分支时type/content可未设；QO被ZYT修改可改变后续日志和操作时间。 关联SS-SHELF-005，原文档误写已纠正，业务源码未修改；配置与投影实际运行未验证，维护Owner/Reviewer待指定。具体复核触发：代码/配置/调用方变化或获得异常运行输入时，按关联规则矩阵逐项验证，不以消息发送或静态文档关闭风险。
- 验证入口：[生命周期矩阵](lifecycle-cases.md)；本轮未执行。
