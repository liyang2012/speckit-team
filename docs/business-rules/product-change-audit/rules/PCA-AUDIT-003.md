# PCA-AUDIT-003 审核配置新增SQL查重与修改范围交集校验

## 状态

有效。最后核验：2026-09-19。当前源码审校；运行行为未验证。

## 规则

Web新增add先调用addJudge，CC addJudgeCount对未删除、相同change_type记录，以applicationScopeList逐项FIND_IN_SET求交；重复返回失败。Web修改modify要求用户与范围非空，getSame查同change_type，排除当前配置ID后逐个split逗号精确比较，交集则失败；不会trim空格。新增和修改不是同一种算法，新增SQL并未整体废弃。

价格类型的非空averageRatio在Web两入口校验0.01～999.99。CC add/modify自身只是insert/updateById，不重复Web交集检查。

## 适用范围

仅本文命名入口和所列条件；其他入口、数据库物理约束及运行投影需要分别验证。

## 必要结果

已核对Web路径拒绝范围交集；不能扩张成所有直调CC或并发请求都有数据库级不重叠约束。

## 代码证据

- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/change/controller/ItemChangeAuditCfgController.java`：本轮读取的当前实现。
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/change/service/ItemChangeAuditCfgApiImpl.java`：本轮读取的当前实现。
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/change/ItemChangeAuditCfgMapper.xml`：本轮读取的当前实现。

## 验证案例

见 `verification/lifecycle-cases.md` 中关联本规则的场景。案例是验收定义，本轮未执行业务请求或重跑历史业务测试。

## 异常与补偿

查重与写入分离，无该调用层的原子互斥；DB异常传播，没有自动补偿。

## 当前代码风险

直调CC不走Web范围检测、查重写入存在竞争窗口；本轮未查真实数据库约束或验证并发。

## 来源与冲突

- 代码行为：本轮逐段读取以上当前源码，具体规则、事务、顺序、异常核验见结构化审校报告。
- 业务人员口径：未新增确认；历史口径不覆盖本轮观测到的源码变化。
- 需求或设计文档：不代替当前实现。
- 冲突：旧文档与当前源码的差异已按本文更正；尚未取得运行证据。

## 维护信息

- 最后核验：2026-09-19
- 关联需求：未新增
