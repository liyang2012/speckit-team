# SS-SHELF-005 changeLogType 为空时的系统操作日志

## 状态

有效；2026-09-19 完成当前源码审校，运行效果未验证。

## 规则

写入入口在非手动/初始化/平台或店铺风险下架原因时可能先把非空 changeLogType 清为null。`buildItemChangeLogDO` 对新品/非新品上架和手动下架按传入类型构建文案；对null且PUT_ON使用AUTO_PUT_ON(19)，对null且TAKE_DOWN使用AUTO_PUT_DOWN(29)，并把changeCreateUser改0、名称改“系统”。createUser等其他字段仍按QO设置，不能说所有操作者字段均为0。

调用方只在QO当前状态为2或3时构建该商品日志；新ZYT把QO改为1时后续日志会受影响。自动上架失败记录走SS008另一方法，不能用本方法证明它写入DB。

## 适用范围

正常渠道变更的日志组装与分类；失败提示日志单独按SS008核验。

## 必要结果

已实际调用builder的日志type/changeCreateUser/name符合对应分支；DB及ES最终结果待运行。

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/third/store/service/ItemOperationThirdStoreInfoApiImpl.java`
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/config/enums/ChangeAuditCfgEnum.java`

## 验证案例

覆盖null+3→19、null+2→29、手动类型被非手动原因清空、新ZYT后续日志、未知非空类型。待运行。

## 异常与补偿

builder为内存赋值，但持久化在无有效事务注解的updateShelfStatus中；不能推定外部发送失败全回滚。

## 当前代码风险

未知非空changeLogType未命中分支时type/content可未设；QO被ZYT修改可改变后续日志和操作时间。

## 来源与冲突

- 以当前源码为现状依据；未提供独立业务口径。
- 历史文档与实现不符处已纠正，原文保存在 v3.7.0 基线。源码风险保留，不据文档治理认定业务验收通过。

## 维护信息

- 最后核验：2026-09-19（源码及文档治理；业务运行未验证）
- 关联规则：`SS-SHELF-001`（统一入口）、`SS-SHELF-008`（核算成本价门禁）
- 关联需求：无
