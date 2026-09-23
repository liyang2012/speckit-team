# 变更审核、配置和日志查询边界

## 触发条件与入口

提交端读取待审状态后决定拦截；audit先尝试更新审核字段再执行类型委托；日志与通知按分支处理。配置管理、日志读取是独立入口，不是每次审核的强制步骤。

## 核心业务对象

对象、条件和范围与下列关联规则一致；入口同名不意味着跨仓自动汇聚。

## 正常处理过程

### PCA-AUDIT-001

isUnderReview 按 changeType、itemStoreId、approve_status=PENDING_REVIEW 查询计数并返回是否大于0；batchIsUnderReview 返回匹配商品ID去重列表。该方法只查询，并不自己阻断、加锁或插入。已核对价格与加购限购 Web 提交入口调用后返回“已有待审核数据，不能再添加数据”。

该查询与后续提交分离，不能由此证明数据库同类型商品永远只有一条待审记录。SYSTEM 不在PENDING条件内，但不能概括所有提交入口都自动排除某种业务。

### PCA-AUDIT-002

audit 在本地 @Transactional(rollbackFor=Exception.class) 中查待审核记录及门店商品，先 auditRejected 更新审批字段，再按通过/驳回分支处理。通过时1/20/21/22执行品牌图片及可选同步标品；2从审核afterInfo转价格DTO调用examinePrice；3从请求qo.afterInfo转ItemRestrictDTO调用addItemRestrict，是加购限购变更，不能称限销；4/5构造PUT_ON_APPROVAL→PUT_ON请求。驳回4/5构造→WAIT_PUT_ON请求。

上架渠道优先审核记录distributionChannel，缺失时查渠道状态待审批。日志只对分支实际收集的数据落库，再调用日志ES入口；统一afterCommit发三方基础与限制同步，价格类型变更列表非空才通知ERP价型。品牌图片分支另有afterCommit通知。

### PCA-AUDIT-003

Web新增add先调用addJudge，CC addJudgeCount对未删除、相同change_type记录，以applicationScopeList逐项FIND_IN_SET求交；重复返回失败。Web修改modify要求用户与范围非空，getSame查同change_type，排除当前配置ID后逐个split逗号精确比较，交集则失败；不会trim空格。新增和修改不是同一种算法，新增SQL并未整体废弃。

价格类型的非空averageRatio在Web两入口校验0.01～999.99。CC add/modify自身只是insert/updateById，不重复Web交集检查。

### PCA-AUDIT-005

findItemChangeLogByItemStoreId先查门店经营模式，等于3才三方，未查到按非三方分支；实际pageItemChangeLogByCondition读取ES。三方过滤2/10/11/16/17/18/36/37，非三方过滤同集合中除18/36外的6项。checkValue不等于1时还排除change_content匹配“智药通”的日志，按change_create_time降序分页。

三方返回记录审核时间为空时以申请时间作为展示值；不是更新数据库。价格类型等过滤仅影响该查询展示，不代表日志没有保存或ES没有记录。

## 状态变化与必要结果

单次查询命中时，已核对的调用入口返回失败；并发唯一性须另有当前源码/约束证据。

分别验证审核记录、具体委托返回/目标数据、分支日志和异步投影。调用updateShelfStatus并不自动证明已上架。

已核对Web路径拒绝范围交集；不能扩张成所有直调CC或并发请求都有数据库级不重叠约束。

结果与经营模式、类型、checkValue和ES当前投影一致；空查询结果不能证明没有业务变更。

## 失败表现

只读查询无互斥事务或CAS；查询异常传播。已有审核需按相应流程处理，不由该查询自动补偿。

异常可触发本地回滚，但不能回滚外部系统。auditRejected带version条件却不检查更新行数；上架与加购限购委托返回未检查。审核记录不存在时末尾解引用changeAudit可抛异常而非预期业务失败。afterCommit失败不回滚DB，运行补偿未核实。

查重与写入分离，无该调用层的原子互斥；DB异常传播，没有自动补偿。

查询无写事务；ES异常捕获后返回failure500，外层转换未统一校验响应成功，不能承诺所有失败都有相同格式；无DB自动回退。

## 重试与补偿

本轮未执行运行请求，也未证明外部投影最终完成。重试必须依据具体调用方或消费者实现，不由 MQ 名称推断。

## 并发、顺序与幂等

查询后提交存在竞争窗口；当前证据不足以声明所有入口或数据库唯一性保障，实际并发重复未运行验证。

版本条件更新零行仍可能继续后置操作；委托业务返回失败也未统一阻断审批提交。当前仅源码风险，实际发生情况未验证。

直调CC不走Web范围检测、查重写入存在竞争窗口；本轮未查真实数据库约束或验证并发。

仅确认当前静态查询逻辑，ES投影新鲜度与运行故障未验证。

## 关联规则

`PCA-AUDIT-001`, `PCA-AUDIT-002`, `PCA-AUDIT-003`, `PCA-AUDIT-005`

## 代码证据

- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/config/enums/ChangeAuditCfgEnum.java`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/change/ItemChangeAuditCfgMapper.xml`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/change/service/ItemChangeAuditApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/change/service/ItemChangeAuditCfgApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/change/service/ItemChangeLogApiImpl.java`
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/change/controller/ItemChangeAuditCfgController.java`
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemRestrictController.java`
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemStorePriceController.java`

## 验证案例

见 verification/lifecycle-cases.md。2026-09-19 为源码审校日期，不是运行验证日期。
