# 注册证审核解除不可售：活动品通知修复

## 范围与规则

- 请求：修复 `POST /unqualified/audit/AuditLicense` 解除原品注册证不可售后，漏通知活动品的问题。
- 仓库：`item2/jzt-item-cc`；修改 `ItemRegistrationUnqualifiedAuditApiImpl#forbidRedis`，共用回调同时覆盖人工审核与 OCR 自动审核成功。
- 规则：`QC-CERT-002`、`MC-SYNC-001`；案例：`QC-V-041/042`、`MC-V-048/049/050`。
- 原品删除范围、失败/无匹配返回、审核返回合同保持原样。回调在 `afterCommit` 中改为公共不可售通知入口；每个原品同时刷新自身缓存并调用活动品同步，追踪标识 `registrationAuditSuccess`。
- 活动品沿用已有聚合消息，按 DB 后 Redis 的顺序执行；DB 为按原品剩余不可售记录全量重建，不是只清理 `non_sale_type=2`，不保证强制可售或上架。
- 本轮当前源码与获准修复方向一致，未修改无关的证照签章、接口返回和活动品投影实现。

## 验证结果

`ItemRegistrationUnqualifiedAuditForbidSyncTest`：6 项隔离测试全部通过。

| 场景 | 验证内容 |
|---|---|
| 单品解除 | 真实执行 `auditSuccess`，只删 type=2；提交前无消息，提交后原品消息和活动品消息各一次 |
| 批量解除 | 所有匹配记录被处理；多个记录对应同一原品时，通知按原品去重；每个原品的消息 ID 正确 |
| 回滚 | 已注册提交回调，但触发回滚完成后两类消息均未发送 |
| 批量无匹配 | 保持提前返回，不删不可售、不通知 |
| 审核记录缺失 | 真实调用 `AuditLicense`，返回原错误，不注册同步 |
| 证照缺失 | 真实调用 `AuditLicense`，返回原错误，不注册同步 |

测试真实执行审核成功后置逻辑、`ItemStoreForbidApiImpl#syncForbidToRedisByItemStoreIds` 和 `MultipleCodeSyncApiImpl#syncActiveItemStoreForbidRecord`；仅 Mapper 与 MQ 发送器 mock。断言原品消息 `opType=3`、原品与活动品消息的目标原品 ID、活动品 types 严格为先 DB 后 Redis。事务使用 Spring 同步回调工具模拟提交/回滚，无 Spring Boot 上下文、DB、Redis、MQ 或电子首营访问。自动审核共享回调经源码复核，本轮未执行完整 OCR 流程。

### 构建边界

常规命令（JDK 11 + 外部 Gradle 6.7）：

```bash
JAVA_HOME=/Library/Java/JavaVirtualMachines/jdk-11.jdk/Contents/Home /Users/liyang/dev/gradle/gradle-6.7/bin/gradle :jzt-item-server:test --offline --tests 'com.jzt.zhcai.item.registration.service.ItemRegistrationUnqualifiedAuditForbidSyncTest'
```

常规构建未通过：当前 HEAD 的 `ItemStoreInfoV2ApiImpl` 第 1647/1673 行重复声明完全相同的 `loadYjjItemBase4Search(List<YjjItemBase4SearchDTO>, int)`。该文件未被本次修改。

为运行回归，在 `/tmp/registration-forbid-sync-check/` 中生成该文件的临时副本，断言两段方法文本一致后仅去掉第二份；临时 Gradle task 使用当前 server 全部生产源码（仅此无关文件替换为临时副本）编译到独立输出，再编译、运行这一个测试类。client/infra 使用已构建依赖。不修改仓库构建配置或原文件。因此结果是隔离回归通过，不是当前仓库完整构建通过。

```bash
JAVA_HOME=/Library/Java/JavaVirtualMachines/jdk-11.jdk/Contents/Home /Users/liyang/dev/gradle/gradle-6.7/bin/gradle --offline -I /tmp/registration-forbid-sync-check/focused.gradle :jzt-item-server:testRegistrationForbid
```

报告：`item2/jzt-item-cc/jzt-item-server/build/reports/tests/registration-forbid-sync/index.html`；同目录保留 JUnit XML、运行日志和临时任务定义。

## 静态检查与未验证项

- `git diff --check` 通过；两个能力 `validate_business_rules.py --skip-wiki-state` 通过。
- GitNexus 修改前 impact 为 LOW，直接调用方为 `auditSuccess` 和 `autoAuditLicense`；当前源码确认四处调用覆盖两类成功路径的单品/批量分支。
- CC `gitnexus analyze --pdg` 完成；`detect_changes(scope=all)` 定位到本次回调/依赖字段等 5 个变更符号。分析器仍跳过超过默认大小的两个既有大文件，索引不能替代运行验证。
- Wiki 正文和验证矩阵已同步；未做整个规则历史正文的全量语义重审/正式发布，`MC-SYNC-001`、`QC-CERT-002` 保留 `needs_recheck`，不刷新日期或指纹冒充发布通过。
- FAT/生产部署、关系缓存、真实事务、活动品 DB/Redis、外围投影和 MQ 重试均未验证，未执行历史数据补偿。

运行验收应选择原品关联两个活动品的样本，核对提交后 `registrationAuditSuccess` 聚合消息及 DB/Redis；再检查原品仍有平台不可售的样本不被误恢复可售。Redis 正向关系集合为空时，聚合生产者不发消息，需区分无活动关系与关系缓存缺失。
