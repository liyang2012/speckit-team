# PR-AUDIT-001 限购新增与编辑入口的审核差异

## 状态

有效（当前源码范围）。最后核验：2026-09-19；Codex源码审校，环境与业务运行未验证。

## 规则

`CONTROL_SALES_CHANGE` 为枚举3。当前不能按方法名或旧注释推断所有限购写入都先审核：

| 当前入口 | 已核验调用与行为 |
|---|---|
| 普通Controller `/add` | 只保留businessModel=3三方，拒绝自营/合营；先查待审核，再经Service/Client调CC `addExamine` |
| CC `addExamine` | **当前不查询审核配置、不插入待审核记录**；组装变更日志（其中三方包装变更可能更新商品）、发送日志Kafka，更新旧主表步长，再填充/批量写新限购明细，返回“提交成功” |
| 普通与三方Controller `/addItemRestrict` | 各自前置isUnderReview，经各自Service/Client均调用同一CC `ItemRestrictApi.updateRestrict`；三方不是独立CC审核状态机 |
| CC `updateRestrict` | 按审核类型3、isNeedAudit=true、businessModel在application_scope内查询配置；命中才写PENDING_REVIEW，否则调旧`addItemRestrict` |
| `/item/restrictRecord`新明细 | 校验输入、填充商品、校验数量与重复区域类型后直接batchAdd；无审核配置或isUnderReview分支，但存在提交后ES日志，不能称“无变更日志” |

`isUnderReview` 仅按类型、商品及PENDING_REVIEW查count，不是锁。`audit`对待审记录先更新审核状态，仅通过分支执行`controlSalesChange`；后者读取**审核请求qo.afterInfo**并调旧`addItemRestrict`。审核通过不自动迁移到新明细写入路径。

## 适用范围

上表明确入口的审核、写入与声明事务边界；Excel、批量和删除需按各自入口核验，不推广同一审核保证。

## 必要结果

| 条件 | 当前结果 |
|---|---|
| `/add`传自营/合营 | 返回改用新新增接口的提示 |
| `/add`三方且没有待审 | addExamine直接更新步长与新明细；配置开启也不在该方法创建审核 |
| `/addItemRestrict`且配置命中 | 创建待审，暂不走addItemRestrict |
| 审核通过 | 审核状态与旧限购/客户DB写入位于声明事务；消息结果另行验证 |
| 新明细成功 | DB更新后注册日志、活动品、主表/ES与位图同步回调 |

### 配置依赖

| 配置 Key | 源码默认值 | 生效条件 | 影响 | 证据引用 |
|---|---|---|---|---|
| `item_change_audit_cfg(change_type=3,is_need_audit,application_scope)` | 无匹配记录时count为0，返回false | updateRestrict调用isExamine | 决定该编辑入口是否待审；不控制当前addExamine或新明细 | `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/change/service/ItemChangeAuditCfgApiImpl.java#ItemChangeAuditCfgApiImpl#isExamine` |

配置表实际内容未验证。

## 验证案例

必要结果中的五组为源码推导预期，未执行环境测试；具体场景列于生命周期验证矩阵。

## 异常与补偿

`audit`、`updateRestrict`、`addExamine`、`addItemRestrict`与新明细声明@Transactional(rollbackFor=Exception.class)。审核与本地旧限购DB抛异常可回滚的前提是事务代理生效；不能推导跨消息原子性。`addExamine`在DB完成前调用putChangeLogToES，该实现直接Kafka send且不等待结果；后续写库异常不能撤回已发日志。fillRestrictRecordDTOList/batchAdd的业务返回在addExamine未完整检查。

## 当前代码风险

前置待审查询有竞态；addExamine与updateRestrict审核语义不同；审核回调仍写旧模型；日志可先于DB提交；业务失败Response不能等同抛异常回滚。是否需要统一管控须责任人确认，本轮只修文档。

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/change/service/ItemChangeAuditApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/change/service/ItemChangeAuditCfgApiImpl.java#ItemChangeAuditCfgApiImpl#isExamine`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/change/service/ItemChangeLogApiImpl.java#ItemChangeLogApiImpl#putChangeLogToES`
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/config/enums/ChangeAuditCfgEnum.java`
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemRestrictController.java`
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/third/store/controller/ItemThirdRestrictController.java`
- `item2/jzt-item-web/jzt-item-app/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictService.java#ItemRestrictService#addExamine`
- `item2/jzt-item-web/jzt-item-app/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictService.java#ItemRestrictService#updateRestrict`
- `item2/jzt-item-web/jzt-item-app/src/main/java/com/jzt/zhcai/item/third/store/service/ItemThirdRestrictService.java#ItemThirdRestrictService#updateRestrict`
- `item2/jzt-item-web/jzt-item-infras/src/main/java/com/jzt/zhcai/item/store/remote/ItemRestrictDubboApiClient.java#ItemRestrictDubboApiClient#addExamine`
- `item2/jzt-item-web/jzt-item-infras/src/main/java/com/jzt/zhcai/item/store/remote/ItemRestrictDubboApiClient.java#ItemRestrictDubboApiClient#updateRestrict`
- `item2/jzt-item-web/jzt-item-infras/src/main/java/com/jzt/zhcai/item/third/store/remote/ItemThirdRestrictDubboApiClient.java#ItemThirdRestrictDubboApiClient#updateRestrict`
- `item2/jzt-item-web/jzt-item-infras/src/main/java/com/jzt/zhcai/item/third/change/remote/ItemThirdChangeAuditDubboApiClient.java#ItemThirdChangeAuditDubboApiClient#isUnderReview`
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemRestrictRecordController.java`
- `item2/jzt-item-web/jzt-item-app/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictRecordService.java#ItemRestrictRecordService#batchAddRestrictRecord`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictRecordApiImpl.java#ItemRestrictRecordApiImpl#batchAddRestrictRecord`

## 来源与冲突

- 当前源码优先；旧文档中的统一审核、全部客户变更日志与统一复制保证已按入口修正。
- 未提供业务人员确认；源码边界不等于业务意图已认可。历史内容与审校保留于版本历史及治理基线。

## 维护信息

- 审校者：Codex；依据：当前源码；最后核验：2026-09-19。
- 维护 Owner / Reviewer 待确认，本轮审校者不替代责任人。
- 关联规则：PR-AUDIT-001、PR-CUST-001、PR-SYNC-001、PR-QUOTA-001。
