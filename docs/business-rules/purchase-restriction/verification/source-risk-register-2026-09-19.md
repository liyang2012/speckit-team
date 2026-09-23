# 限购源码风险跟踪

2026-09-19：19项历史风险重新审查并保留history，新增7项按现行规则聚合的风险。全部identified、责任人待指定；没有把文档修正、静态规则或未执行case当运行验证。各项可以包含多条明确分支，需按关联矩阵逐条安排验证；旧重复ID保留追溯。原resolved/accepted记录的依据不足以证明当前范围已关闭/已接受，原值保留在history。

<a id="risk-bulk-cust-relation-not-replacement"></a>

## RISK-BULK-CUST-RELATION-NOT-REPLACEMENT 旧批量减少客户关系仍会残留

- 分类：历史风险复核；状态identified；Owner/Reviewer待指定。
- 规则：[PR-CUST-001](../rules/PR-CUST-001.md)；验证预期见[lifecycle-cases.md](lifecycle-cases.md)，本轮未执行。
- 处置：已实读未删除旧集合与REPLACE，文档修正不修业务源码。 当前结论见PR-CUST-001与91条未执行矩阵；文档/证据已修正，未改业务源码，运行未验证，Owner/Reviewer待指定。
- 后续：指定责任人，选取该规则矩阵中的正常/异常/部分完成输入，先设计无外部副作用的隔离验证；实际投影和配置需要独立授权下的运行证据。本轮不改业务实现。

<a id="risk-bulk-order-query-fail-open"></a>

## RISK-BULK-ORDER-QUERY-FAIL-OPEN 订单查询失败后批量采购可能放行

- 分类：历史风险复核；状态identified；Owner/Reviewer待指定。
- 规则：[PR-CHANNEL-001](../rules/PR-CHANNEL-001.md)；验证预期见[lifecycle-cases.md](lifecycle-cases.md)，本轮未执行。
- 处置：OrderFacade空/null返回，getCustCartNum默认统计；真实订单与当前依赖行为未验。 当前结论见PR-CHANNEL-001与91条未执行矩阵；文档/证据已修正，未改业务源码，运行未验证，Owner/Reviewer待指定。
- 后续：指定责任人，选取该规则矩阵中的正常/异常/部分完成输入，先设计无外部副作用的隔离验证；实际投影和配置需要独立授权下的运行证据。本轮不改业务实现。

<a id="risk-bulk-procurement-import-policy"></a>

## RISK-BULK-PROCUREMENT-IMPORT-POLICY 批量采购导入与额度政策待确认

- 分类：历史风险复核；状态identified；Owner/Reviewer待指定。
- 规则：[PR-CHANNEL-001](../rules/PR-CHANNEL-001.md)；验证预期见[lifecycle-cases.md](lifecycle-cases.md)，本轮未执行。
- 处置：编码/订单号与名称/自定义路径不同；仅日月且>=拒绝，需要责任人确认一致性意图。 当前结论见PR-CHANNEL-001与91条未执行矩阵；文档/证据已修正，未改业务源码，运行未验证，Owner/Reviewer待指定。
- 后续：指定责任人，选取该规则矩阵中的正常/异常/部分完成输入，先设计无外部副作用的隔离验证；实际投影和配置需要独立授权下的运行证据。本轮不改业务实现。

<a id="risk-has-restricted-init-one-way"></a>

## RISK-HAS-RESTRICTED-INIT-ONE-WAY has初始化单向且不覆盖仅时间段额度

- 分类：历史风险复核；状态identified；Owner/Reviewer待指定。
- 规则：[PR-SYNC-001](../rules/PR-SYNC-001.md)；验证预期见[lifecycle-cases.md](lifecycle-cases.md)，本轮未执行。
- 处置：CC七字段扫描只设1，Consumer修复仅Kafka不写DB。 当前结论见PR-SYNC-001与91条未执行矩阵；文档/证据已修正，未改业务源码，运行未验证，Owner/Reviewer待指定。
- 后续：指定责任人，选取该规则矩阵中的正常/异常/部分完成输入，先设计无外部副作用的隔离验证；实际投影和配置需要独立授权下的运行证据。本轮不改业务实现。

<a id="risk-has-restricted-retry-compensation"></a>

## RISK-HAS-RESTRICTED-RETRY-COMPENSATION Has消费恰3次停止抛出后的补偿待验

- 分类：历史风险复核；状态identified；Owner/Reviewer待指定。
- 规则：[PR-SYNC-001](../rules/PR-SYNC-001.md)；验证预期见[lifecycle-cases.md](lifecycle-cases.md)，本轮未执行。
- 处置：八字段批量写库后外围通知可能中断；重放与广播补偿未运行。 当前结论见PR-SYNC-001与91条未执行矩阵；文档/证据已修正，未改业务源码，运行未验证，Owner/Reviewer待指定。
- 后续：指定责任人，选取该规则矩阵中的正常/异常/部分完成输入，先设计无外部副作用的隔离验证；实际投影和配置需要独立授权下的运行证据。本轮不改业务实现。

<a id="risk-restrict-active-cover-projection"></a>

## RISK-RESTRICT-ACTIVE-COVER-PROJECTION 三方活动品旧客户关系先删后返回

- 分类：历史风险复核；状态identified；Owner/Reviewer待指定。
- 规则：[PR-CUST-001](../rules/PR-CUST-001.md)；验证预期见[lifecycle-cases.md](lifecycle-cases.md)，本轮未执行。
- 处置：已读当前常规updateDBItemRestrict，不再是旧isCover条件；三方判断前已删关系，未恢复保证。 当前结论见PR-CUST-001与91条未执行矩阵；文档/证据已修正，未改业务源码，运行未验证，Owner/Reviewer待指定。
- 后续：指定责任人，选取该规则矩阵中的正常/异常/部分完成输入，先设计无外部副作用的隔离验证；实际投影和配置需要独立授权下的运行证据。本轮不改业务实现。

<a id="risk-restrict-audit-precheck-race"></a>

## RISK-RESTRICT-AUDIT-PRECHECK-RACE 前置待审count检查非原子

- 分类：历史风险复核；状态identified；Owner/Reviewer待指定。
- 规则：[PR-AUDIT-001](../rules/PR-AUDIT-001.md)；验证预期见[lifecycle-cases.md](lifecycle-cases.md)，本轮未执行。
- 处置：待审查询无锁，addExamine和updateRestrict实际审核差异已写清，竞态未修。 当前结论见PR-AUDIT-001与91条未执行矩阵；文档/证据已修正，未改业务源码，运行未验证，Owner/Reviewer待指定。
- 后续：指定责任人，选取该规则矩阵中的正常/异常/部分完成输入，先设计无外部副作用的隔离验证；实际投影和配置需要独立授权下的运行证据。本轮不改业务实现。

<a id="risk-restrict-cust-api-bypass-projection"></a>

## RISK-RESTRICT-CUST-API-BYPASS-PROJECTION 独立客户API投影完整性未保证

- 分类：历史风险复核；状态identified；Owner/Reviewer待指定。
- 规则：[PR-CUST-001](../rules/PR-CUST-001.md)；验证预期见[lifecycle-cases.md](lifecycle-cases.md)，本轮未执行。
- 处置：该路径关系写入不能证明日志/消息/活动品完成，外部实际使用未验。 当前结论见PR-CUST-001与91条未执行矩阵；文档/证据已修正，未改业务源码，运行未验证，Owner/Reviewer待指定。
- 后续：指定责任人，选取该规则矩阵中的正常/异常/部分完成输入，先设计无外部副作用的隔离验证；实际投影和配置需要独立授权下的运行证据。本轮不改业务实现。

<a id="risk-restrict-customer-over500-fallback"></a>

## RISK-RESTRICT-CUSTOMER-OVER500-FALLBACK 客户明细500行投影及查询边界

- 分类：历史风险复核；状态identified；Owner/Reviewer待指定。
- 规则：[PR-CUST-001](../rules/PR-CUST-001.md)；验证预期见[lifecycle-cases.md](lifecycle-cases.md)，本轮未执行。
- 处置：阈值按行不去重且不滤日期/维度，不能沿用旧关系表回查承诺。 当前结论见PR-CUST-001与91条未执行矩阵；文档/证据已修正，未改业务源码，运行未验证，Owner/Reviewer待指定。
- 后续：指定责任人，选取该规则矩阵中的正常/异常/部分完成输入，先设计无外部副作用的隔离验证；实际投影和配置需要独立授权下的运行证据。本轮不改业务实现。

<a id="risk-restrict-es-delete-stale"></a>

## RISK-RESTRICT-ES-DELETE-STALE 旧表无行时ES旧限购字段残留

- 分类：历史风险复核；状态identified；Owner/Reviewer待指定。
- 规则：[PR-SYNC-001](../rules/PR-SYNC-001.md)；验证预期见[lifecycle-cases.md](lifecycle-cases.md)，本轮未执行。
- 处置：SyncRestrictToEs空数据直接返回，未补字段清除。 当前结论见PR-SYNC-001与91条未执行矩阵；文档/证据已修正，未改业务源码，运行未验证，Owner/Reviewer待指定。
- 后续：指定责任人，选取该规则矩阵中的正常/异常/部分完成输入，先设计无外部副作用的隔离验证；实际投影和配置需要独立授权下的运行证据。本轮不改业务实现。

<a id="risk-restrict-es-full-resend-hidden-failure"></a>

## RISK-RESTRICT-ES-FULL-RESEND-HIDDEN-FAILURE 异步全量ES重发吞异常

- 分类：历史风险复核；状态identified；Owner/Reviewer待指定。
- 规则：[PR-SYNC-001](../rules/PR-SYNC-001.md)；验证预期见[lifecycle-cases.md](lifecycle-cases.md)，本轮未执行。
- 处置：SyncTask500游标扫描且catch日志，方法返回不证明重发完成。 当前结论见PR-SYNC-001与91条未执行矩阵；文档/证据已修正，未改业务源码，运行未验证，Owner/Reviewer待指定。
- 后续：指定责任人，选取该规则矩阵中的正常/异常/部分完成输入，先设计无外部副作用的隔离验证；实际投影和配置需要独立授权下的运行证据。本轮不改业务实现。

<a id="risk-restrict-order-event-before-commit"></a>

## RISK-RESTRICT-ORDER-EVENT-BEFORE-COMMIT 历史订单事务风险的当前运行边界待验

- 分类：历史风险复核；状态identified；Owner/Reviewer待指定。
- 规则：[PR-AUDIT-001](../rules/PR-AUDIT-001.md)；验证预期见[lifecycle-cases.md](lifecycle-cases.md)，本轮未执行。
- 处置：旧resolved仅以未执行矩阵case作证且说明仍称事务前发送，不能沿用为本轮关闭证明；当前Has注册在afterCommit，addExamine日志Kafka仍可先于DB，保留历史resolved并按当前源边界重开跟踪，未声称旧缺陷仍存在。 当前结论见PR-AUDIT-001与91条未执行矩阵；文档/证据已修正，未改业务源码，运行未验证，Owner/Reviewer待指定。
- 后续：指定责任人，选取该规则矩阵中的正常/异常/部分完成输入，先设计无外部副作用的隔离验证；实际投影和配置需要独立授权下的运行证据。本轮不改业务实现。

<a id="risk-restrict-record-delete-runtime-stale"></a>

## RISK-RESTRICT-RECORD-DELETE-RUNTIME-STALE 删除已发runtime通知，部分完成仍可能

- 分类：历史风险复核；状态identified；Owner/Reviewer待指定。
- 规则：[PR-SYNC-001](../rules/PR-SYNC-001.md)；验证预期见[lifecycle-cases.md](lifecycle-cases.md)，本轮未执行。
- 处置：旧不刷新描述已失效；现有删除后日志/通知顺序无整体事务，DB已删而消息中断风险仍在。 当前结论见PR-SYNC-001与91条未执行矩阵；文档/证据已修正，未改业务源码，运行未验证，Owner/Reviewer待指定。
- 后续：指定责任人，选取该规则矩阵中的正常/异常/部分完成输入，先设计无外部副作用的隔离验证；实际投影和配置需要独立授权下的运行证据。本轮不改业务实现。

<a id="risk-restrict-record-edit-partial-commit"></a>

## RISK-RESTRICT-RECORD-EDIT-PARTIAL-COMMIT 编辑DB事务已存在，提交后通知可中断

- 分类：历史风险复核；状态identified；Owner/Reviewer待指定。
- 规则：[PR-SYNC-001](../rules/PR-SYNC-001.md)；验证预期见[lifecycle-cases.md](lifecycle-cases.md)，本轮未执行。
- 处置：旧无DB事务说法已纠正；afterCommit日志→active→Has→runtime逐步调用，源码风险是通知部分完成。 当前结论见PR-SYNC-001与91条未执行矩阵；文档/证据已修正，未改业务源码，运行未验证，Owner/Reviewer待指定。
- 后续：指定责任人，选取该规则矩阵中的正常/异常/部分完成输入，先设计无外部副作用的隔离验证；实际投影和配置需要独立授权下的运行证据。本轮不改业务实现。

<a id="risk-restrict-repair-scope-misleading"></a>

## RISK-RESTRICT-REPAIR-SCOPE-MISLEADING 按商品修复范围和运行完成未验

- 分类：历史风险复核；状态identified；Owner/Reviewer待指定。
- 规则：[PR-SYNC-001](../rules/PR-SYNC-001.md)；验证预期见[lifecycle-cases.md](lifecycle-cases.md)，本轮未执行。
- 处置：文档已明确只传入商品，不是全量；实际ES与必要DB/订单结果需单独确认。 当前结论见PR-SYNC-001与91条未执行矩阵；文档/证据已修正，未改业务源码，运行未验证，Owner/Reviewer待指定。
- 后续：指定责任人，选取该规则矩阵中的正常/异常/部分完成输入，先设计无外部副作用的隔离验证；实际投影和配置需要独立授权下的运行证据。本轮不改业务实现。

<a id="risk-shared-bitmap-concurrent-read-write"></a>

## RISK-SHARED-BITMAP-CONCURRENT-READ-WRITE Bitmap现有读写锁，真实并发和实例收敛未验

- 分类：历史风险复核；状态identified；Owner/Reviewer待指定。
- 规则：[PR-SYNC-001](../rules/PR-SYNC-001.md)；验证预期见[lifecycle-cases.md](lifecycle-cases.md)，本轮未执行。
- 处置：旧无锁风险文本过时，当前锁与单State发布已确认；历史局部测试不等同本轮性能或运行验收。 当前结论见PR-SYNC-001与91条未执行矩阵；文档/证据已修正，未改业务源码，运行未验证，Owner/Reviewer待指定。
- 后续：指定责任人，选取该规则矩阵中的正常/异常/部分完成输入，先设计无外部副作用的隔离验证；实际投影和配置需要独立授权下的运行证据。本轮不改业务实现。

<a id="risk-shopping-mall-deprecated-null-response"></a>

## RISK-SHOPPING-MALL-DEPRECATED-NULL-RESPONSE 购物中心历史重复登记对应当前合同缺口

- 分类：历史风险复核；状态identified；Owner/Reviewer待指定。
- 规则：[PR-CHANNEL-001](../rules/PR-CHANNEL-001.md)；验证预期见[lifecycle-cases.md](lifecycle-cases.md)，本轮未执行。
- 处置：与shopping-mall-null-contract同一链路保留两个历史ID；原accepted以未指派Owner登记且事实变更，改为identified，未代业务接受新合同缺口。 当前结论见PR-CHANNEL-001与91条未执行矩阵；文档/证据已修正，未改业务源码，运行未验证，Owner/Reviewer待指定。
- 后续：指定责任人，选取该规则矩阵中的正常/异常/部分完成输入，先设计无外部副作用的隔离验证；实际投影和配置需要独立授权下的运行证据。本轮不改业务实现。

<a id="risk-shopping-mall-null-contract"></a>

## RISK-SHOPPING-MALL-NULL-CONTRACT 购物中心Web残留调用与CC合同缺失

- 分类：历史风险复核；状态identified；Owner/Reviewer待指定。
- 规则：[PR-CHANNEL-001](../rules/PR-CHANNEL-001.md)；验证预期见[lifecycle-cases.md](lifecycle-cases.md)，本轮未执行。
- 处置：CC当前方法已删除不是返回null，Web仍调用且解引用；依赖版本和部署使用未验证。 当前结论见PR-CHANNEL-001与91条未执行矩阵；文档/证据已修正，未改业务源码，运行未验证，Owner/Reviewer待指定。
- 后续：指定责任人，选取该规则矩阵中的正常/异常/部分完成输入，先设计无外部副作用的隔离验证；实际投影和配置需要独立授权下的运行证据。本轮不改业务实现。

<a id="risk-third-big-type-cache-dependency"></a>

## RISK-THIRD-BIG-TYPE-CACHE-DEPENDENCY 三方大类编码映射缓存缺失

- 分类：历史风险复核；状态identified；Owner/Reviewer待指定。
- 规则：[PR-THIRD-001](../rules/PR-THIRD-001.md)；验证预期见[lifecycle-cases.md](lifecycle-cases.md)，本轮未执行。
- 处置：当前大类编码映射小类编码/名称，flatMap缺列表可异常，不是中文转大类。 当前结论见PR-THIRD-001与91条未执行矩阵；文档/证据已修正，未改业务源码，运行未验证，Owner/Reviewer待指定。
- 后续：指定责任人，选取该规则矩阵中的正常/异常/部分完成输入，先设计无外部副作用的隔离验证；实际投影和配置需要独立授权下的运行证据。本轮不改业务实现。

<a id="risk-current-step-contract-boundaries"></a>

## RISK-CURRENT-STEP-CONTRACT-BOUNDARIES 步长可变输入、空特殊列表及库存状态证据

- 分类：本轮现行风险；状态identified；Owner/Reviewer待指定。
- 规则：[PR-STEP-001](../rules/PR-STEP-001.md)；验证预期见[lifecycle-cases.md](lifecycle-cases.md)，本轮未执行。
- 处置：CC直接步长接口会改输入对象；CC和front minUnit提前return细节不同。front组装catch可能返回部分更新商品。旧DTO特殊列表为null时front Dubbo直接new ArrayList可抛出异常，是否遇到该输入需验证。原“库存不足必设8”需重新定位实际状态计算链；不继续用已缩成委派的旧类作证据。 具体待验证场景见PR-STEP-001及本轮矩阵，原44 Gap处置ledger保留映射。业务源码未修改，运行未验证，责任待指定。
- 后续：指定责任人，选取该规则矩阵中的正常/异常/部分完成输入，先设计无外部副作用的隔离验证；实际投影和配置需要独立授权下的运行证据。本轮不改业务实现。

<a id="risk-current-channel-failure-contracts"></a>

## RISK-CURRENT-CHANNEL-FAILURE-CONTRACTS 采购失败降级与旧购物中心合同

- 分类：本轮现行风险；状态identified；Owner/Reviewer待指定。
- 规则：[PR-CHANNEL-001](../rules/PR-CHANNEL-001.md)；验证预期见[lifecycle-cases.md](lifecycle-cases.md)，本轮未执行。
- 处置：采购只检查两数量且特殊总量未消费；会员/限购/订单依赖失败可能放行。Web空响应日志和getData可空指针。旧购物中心跨仓合同需核对依赖版本，不能从本轮静态审查宣称编译或部署已成功。 具体待验证场景见PR-CHANNEL-001及本轮矩阵，原44 Gap处置ledger保留映射。业务源码未修改，运行未验证，责任待指定。
- 后续：指定责任人，选取该规则矩阵中的正常/异常/部分完成输入，先设计无外部副作用的隔离验证；实际投影和配置需要独立授权下的运行证据。本轮不改业务实现。

<a id="risk-current-audit-entry-transaction-boundaries"></a>

## RISK-CURRENT-AUDIT-ENTRY-TRANSACTION-BOUNDARIES 审核入口差异、待审竞态、日志先于DB

- 分类：本轮现行风险；状态identified；Owner/Reviewer待指定。
- 规则：[PR-AUDIT-001](../rules/PR-AUDIT-001.md)；验证预期见[lifecycle-cases.md](lifecycle-cases.md)，本轮未执行。
- 处置：前置待审查询有竞态；addExamine与updateRestrict审核语义不同；审核回调仍写旧模型；日志可先于DB提交；业务失败Response不能等同抛异常回滚。是否需要统一管控须责任人确认，本轮只修文档。 具体待验证场景见PR-AUDIT-001及本轮矩阵，原44 Gap处置ledger保留映射。业务源码未修改，运行未验证，责任待指定。
- 后续：指定责任人，选取该规则矩阵中的正常/异常/部分完成输入，先设计无外部副作用的隔离验证；实际投影和配置需要独立授权下的运行证据。本轮不改业务实现。

<a id="risk-current-third-ratio-and-conversion-boundaries"></a>

## RISK-CURRENT-THIRD-RATIO-AND-CONVERSION-BOUNDARIES 三方字段映射和外部系数跨系统部分完成

- 分类：本轮现行风险；状态identified；Owner/Reviewer待指定。
- 规则：[PR-THIRD-001](../rules/PR-THIRD-001.md)；验证预期见[lifecycle-cases.md](lifecycle-cases.md)，本轮未执行。
- 处置：三方批量未清非选中字段、映射缺失、首条无序、外部失败未充分检查及跨系统部分提交；本地updateItemRatio日志可声称小数变更却未写该字段；ERP先删旧后资格过滤与系数重算覆盖不足。开放平台实现与实际环境行为未验证。 具体待验证场景见PR-THIRD-001及本轮矩阵，原44 Gap处置ledger保留映射。业务源码未修改，运行未验证，责任待指定。
- 后续：指定责任人，选取该规则矩阵中的正常/异常/部分完成输入，先设计无外部副作用的隔离验证；实际投影和配置需要独立授权下的运行证据。本轮不改业务实现。

<a id="risk-current-customer-trace-and-projection-boundaries"></a>

## RISK-CURRENT-CUSTOMER-TRACE-AND-PROJECTION-BOUNDARIES 客户差集、批量残留、投影范围和活动三方先删

- 分类：本轮现行风险；状态identified；Owner/Reviewer待指定。
- 规则：[PR-CUST-001](../rules/PR-CUST-001.md)；验证预期见[lifecycle-cases.md](lifecycle-cases.md)，本轮未执行。
- 处置：before缺失导致追踪不全；旧批量减少客户残留；500阈值按记录且未去重；新明细客户投影未按维度/日期过滤；常规活动品客户关系在三方判断前已经删除；front聚合companyInfo空可能异常。业务影响需指定输入与运行证据验证，责任待确认。 具体待验证场景见PR-CUST-001及本轮矩阵，原44 Gap处置ledger保留映射。业务源码未修改，运行未验证，责任待指定。
- 后续：指定责任人，选取该规则矩阵中的正常/异常/部分完成输入，先设计无外部副作用的隔离验证；实际投影和配置需要独立授权下的运行证据。本轮不改业务实现。

<a id="risk-current-sync-runtime-compensation-boundaries"></a>

## RISK-CURRENT-SYNC-RUNTIME-COMPENSATION-BOUNDARIES 消息中断、ERP重算、到期范围及runtime更新边界

- 分类：本轮现行风险；状态identified；Owner/Reviewer待指定。
- 规则：[PR-SYNC-001](../rules/PR-SYNC-001.md)；验证预期见[lifecycle-cases.md](lifecycle-cases.md)，本轮未执行。
- 处置：afterCommit通知链可中断；无事务删除与ERP系数重算可部分完成；事件等版本覆盖与并发无锁；到期任务未限制ERP source；初始化缺失；同ID增量跳过；has修复不写DB；旧表为空ES不清空；导单系数周期总量未重算。均为源码风险或运行待核验，未关闭。 具体待验证场景见PR-SYNC-001及本轮矩阵，原44 Gap处置ledger保留映射。业务源码未修改，运行未验证，责任待指定。
- 后续：指定责任人，选取该规则矩阵中的正常/异常/部分完成输入，先设计无外部副作用的隔离验证；实际投影和配置需要独立授权下的运行证据。本轮不改业务实现。

<a id="risk-current-quota-date-and-query-boundaries"></a>

## RISK-CURRENT-QUOTA-DATE-AND-QUERY-BOUNDARIES 日期历史意图冲突与查询投影差异

- 分类：本轮现行风险；状态identified；Owner/Reviewer待指定。
- 规则：[PR-QUOTA-001](../rules/PR-QUOTA-001.md)；验证预期见[lifecycle-cases.md](lifecycle-cases.md)，本轮未执行。
- 处置：历史双日期要求与当前单侧放行不一致，保持待确认业务意图/源码风险。HasRestricted用数据库日期，查询用北京日期；投影第一条范围无ORDER BY，不能保证稳定选择。runtime/DB失败空视图可能被消费者当无限购，跨渠道见PR-CHANNEL-001。 具体待验证场景见PR-QUOTA-001及本轮矩阵，原44 Gap处置ledger保留映射。业务源码未修改，运行未验证，责任待指定。
- 后续：指定责任人，选取该规则矩阵中的正常/异常/部分完成输入，先设计无外部副作用的隔离验证；实际投影和配置需要独立授权下的运行证据。本轮不改业务实现。
