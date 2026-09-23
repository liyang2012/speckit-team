# QC-CERT-002 OCR自动审核与批准文号比对

## 规则

自营/合营补证调用 `autoAuditLicense`，对第一组证照图片逐张 OCR；任一识别值与非空 approvalNo 完全相等才进入电子首营提交。OCR 不匹配时生成待人工审核记录；authType=2 时先为签章中(4)，其他签署方式为待审核(0)，不是直接 FAIL(3)。OCR 匹配后电子首营明确返回 flag=false 才生成失败记录；成功分支按返回 baseNo 集合、同店与同批准文号清理缺证和对应不可售，再生成/更新审核记录。

三方补证不走上述 OCR 自动审核；手动签章先保持签章中。`signUrl` 或接口成功不代表签署、外部证照及可售投影已全部完成。

## 状态

已验证。基于 `ItemRegistrationUnqualifiedAuditApiImpl.autoAudit()` 代码确认。

## 适用范围

- 本卡覆盖 createAuditLicense/lockCreateAudit/autoAuditLicense 补证分流，以及 updateLicenseDetail 的审核入口边界。
- 自营/合营非手签在独立线程手动事务内执行自动审核；手签同步返回签署上下文。
- 三方进入人工审核路径，签章中的记录须等待后续签署推进。

## 必要结果

| 条件 | 当前动作 |
|---|---|
| OCR 不匹配 | 待人工审核或签章中，不直接标上传失败 |
| OCR 匹配且 DZSY flag=false | 资质 FAIL 并生成失败审核记录 |
| OCR 与 DZSY 成功 | 清理符合条件的缺证/不可售；生成或更新审核通过记录 |
| 清理不可售所在事务提交 | forbidRedis 的 afterCommit 通知原品与活动品同步 |
| 证照修改 isAudit=false | 调用免审核签署/推送路径；手签可返回链接，不能统称 MQ |

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/registration/service/ItemRegistrationUnqualifiedAuditApiImpl.java#lockCreateAudit`：三种经营模式、手签与异步线程事务
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/registration/service/ItemRegistrationUnqualifiedAuditApiImpl.java`：autoAuditLicense 两个重载均在本文件；二参重载委托三参实现，后者执行OCR、DZSY与审核状态分支。证据锚点回退整文件以避免重载歧义
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/registration/service/ItemRegistrationUnqualifiedAuditApiImpl.java#forbidRedis`：事务提交后通知
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/registration/service/ItemRegistrationUnqualifiedAuditApiImpl.java#updateLicenseDetail`：证照修改入口及 ItemException 回滚
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/salesapply/service/ApplyToSYApiImpl.java#getOcr`：OCR 返回码与 registerNo 提取

## 验证案例

| 场景 | 当前源码预期 |
|---|---|
| 自营/合营 OCR 不匹配，authType!=2 | 生成待人工审核记录 |
| OCR 不匹配，authType=2 | 生成签章中记录，签署链接不等于审核通过 |
| OCR 匹配，电子首营明确失败 | 生成 FAIL 记录，保留缺证处理边界 |
| OCR 匹配且电子首营成功 | 按同店、批准文号和返回基本码集合清理记录 |
| 事务回滚 | 不触发 forbidRedis.afterCommit |
| 三方补证 | 不走自营/合营 OCR 自动审核 |

## 异常与补偿

非手签异步自动审核捕获异常并回滚其线程事务、记录日志；主提交返回不能证明审核已通过。OCR 非成功响应通常得到空识别值后转人工；HTTP/解析异常由调用边界处理，不能统一写成 FAIL。清理不可售的通知在事务提交后调用 `ItemStoreForbidApi#syncForbidToRedisByItemStoreIds`；活动品 DB/MQ/Redis 的最终状态参见 MC-SYNC-001，并需运行验收。

## 来源与冲突

来源为 `ItemRegistrationUnqualifiedAuditApiImpl` 代码行为。三方商品不走自动审核是设计意图，与代码一致。

## 维护信息

- 创建时间：2026-06
- 最后验证：2026-09-19
- 验证方式：代码审查
