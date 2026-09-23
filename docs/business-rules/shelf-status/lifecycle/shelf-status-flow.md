# 上下架状态流转

## 入口与处理过程

2026-09-19 当前源码审校。推荐 checkAndUpdateShelfStatus 对 B2B PUT_ON 调用 CC putOnCheckV2，将 validIds 交给渠道写入；空有效集合可返回成功但未执行上架。V2低于成本仅提示，V3自动校验才在该项移除有效集合。不能把上架校验、审核与实际写入合为同一动作。

状态枚举为0部分上架、1待上架、2下架、3上架、4审核中、5非上架查询。枚举存在0不等于主表聚合会产生0：当前独立聚合方法按“任一3→3，否则任一2→2，否则1”计算。

渠道写入依次处理渠道状态、渠道日志、正常变更日志、日志Kafka/ES发送、操作人时间及B2B下游通知。updateShelfStatus的事务注解已注释，主表聚合是另一个入口；不声明渠道、主表、ES原子一致。

新建ZYT强制1，同时修改共享QO且没有恢复，会影响后续日志/操作时间/消息；B2B及已有渠道行仍有读取原局部目标状态的分支。

## 完成条件

按具体入口核对目标渠道、主表聚合、操作记录和各下游投影。正常变更写DB日志，成本拒绝自动恢复的失败日志当前只发Kafka/ES；两者不能混淆。本轮仅源码与治理，业务运行未验证。

## 失败与补偿

没有整体事务保证；异常后可能部分写入。重试、下游消费、并发与聚合触发覆盖需要运行证据。下架限额按参数启动并先检查旧计数+请求长度，再去重存计数，详见SS003。

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemStoreInfoApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/third/store/service/ItemOperationThirdStoreInfoApiImpl.java`
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/config/enums/ShelfStatusEnum.java`

## 关联规则

- [SS-SHELF-001](../rules/SS-SHELF-001.md)
- [SS-SHELF-002](../rules/SS-SHELF-002.md)
- [SS-SHELF-003](../rules/SS-SHELF-003.md)
- [SS-SHELF-006](../rules/SS-SHELF-006.md)
- [SS-SHELF-007](../rules/SS-SHELF-007.md)
- [SS-SHELF-008](../rules/SS-SHELF-008.md)
