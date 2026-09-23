# PCA-AUDIT-002 变更审核按类型调用后置操作及失败边界

## 状态

有效。最后核验：2026-09-19。当前源码审校；运行行为未验证。

## 规则

audit 在本地 @Transactional(rollbackFor=Exception.class) 中查待审核记录及门店商品，先 auditRejected 更新审批字段，再按通过/驳回分支处理。通过时1/20/21/22执行品牌图片及可选同步标品；2从审核afterInfo转价格DTO调用examinePrice；3从请求qo.afterInfo转ItemRestrictDTO调用addItemRestrict，是加购限购变更，不能称限销；4/5构造PUT_ON_APPROVAL→PUT_ON请求。驳回4/5构造→WAIT_PUT_ON请求。

上架渠道优先审核记录distributionChannel，缺失时查渠道状态待审批。日志只对分支实际收集的数据落库，再调用日志ES入口；统一afterCommit发三方基础与限制同步，价格类型变更列表非空才通知ERP价型。品牌图片分支另有afterCommit通知。

## 适用范围

仅本文命名入口和所列条件；其他入口、数据库物理约束及运行投影需要分别验证。

## 必要结果

分别验证审核记录、具体委托返回/目标数据、分支日志和异步投影。调用updateShelfStatus并不自动证明已上架。

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/change/service/ItemChangeAuditApiImpl.java`：本轮读取的当前实现。
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/config/enums/ChangeAuditCfgEnum.java`：本轮读取的当前实现。

## 验证案例

见 `verification/lifecycle-cases.md` 中关联本规则的场景。案例是验收定义，本轮未执行业务请求或重跑历史业务测试。

## 异常与补偿

异常可触发本地回滚，但不能回滚外部系统。auditRejected带version条件却不检查更新行数；上架与加购限购委托返回未检查。审核记录不存在时末尾解引用changeAudit可抛异常而非预期业务失败。afterCommit失败不回滚DB，运行补偿未核实。

## 当前代码风险

版本条件更新零行仍可能继续后置操作；委托业务返回失败也未统一阻断审批提交。当前仅源码风险，实际发生情况未验证。

## 来源与冲突

- 代码行为：本轮逐段读取以上当前源码，具体规则、事务、顺序、异常核验见结构化审校报告。
- 业务人员口径：未新增确认；历史口径不覆盖本轮观测到的源码变化。
- 需求或设计文档：不代替当前实现。
- 冲突：旧文档与当前源码的差异已按本文更正；尚未取得运行证据。

## 维护信息

- 最后核验：2026-09-19
- 关联需求：未新增
