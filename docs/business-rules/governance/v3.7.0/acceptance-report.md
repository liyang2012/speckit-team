# Business Wiki v3.7.0 验收报告

验收日期：2026-09-20。范围：business-wiki 技能、知识库及当前源码／配置声明。

**源码与文档治理验收通过：18 个能力、146 张规则卡、3 条旅程的 10 条连接均已独立审校并经正式 release 发布；当前未审校 Gap 为 0。** 检索评测另行列示，不能用治理通过或任一命中率替代全部查询表现。

## 已交付的能力

- 原问题与同义词扩展分离；唯一明确能力优先有效主命中；原问题明确点名多个能力时各保留合格候选，并区分结果截断与缺少合格候选；原问题和规则事实正文参与检索，业务概述与准确源码术语同步维护；弱导航独立输出，即使主结果为空也不将弱候选升格。三条已知错误路由保留原预期，成本倒挂按真实触发条件拆分，模糊原问保留歧义。
- 配置依赖贯穿规则模板、facts 与排障输出；兼容现有配置表，源码默认值和实际环境值分开。方法块指纹用于变化定位，整文件语义审校保护保留；测试生成只交付脚手架。
- 旅程保持现有路径和编号，独立维护连接、Mermaid、审校历史、事实及发布基线；支持只读 journey 与独立推荐，以及按旅程 diff/audit/validate/release。相关依赖恢复后仍需复核连接，无关规则变化不使连接失效。
- Gap、候选和风险重审保留历史；退出当前扫描的 Gap／候选归档。风险文案纠正后的来源迁移需显式源码复核，保持同一风险编号并保留旧审校记录，不能借迁移关闭仍成立的风险。18 个能力的风险队列已建立。未知责任保持未配置。

## 验收结果

| 检查 | 结果及边界 |
|---|---|
| 源码审校 | 146 张规则、10 条连接于 2026-09-19 完成审校；FQ-CACHE-001、PR-QUOTA-001、MED-007/009、IC-COMPEN-001、IC-ESPROJ-001、POOL-COUNT-001、PRICE-013/014 与 SS-SHELF-001/003 的遗漏／误写／业务主题于 2026-09-20 局部复核并保留原历史，其余日期不刷新；待复核 0。范围是已维护规则与连接，不能推导为七仓每个代码分支均已覆盖。 |
| 全库校验 | 18 能力 + 3 旅程通过；额外精确重算 facts、coverage、已启用候选队列、Gap、风险、已启用影响索引和根索引；未单设候选队列的能力由 Gap 队列承载候选审校；当前没有剩余的证据基线映射、规则生命周期或验证案例缺口。 |
| 原始 Gap | 365／365 保留原 ID、描述、处置和依据；未审校 0。当前扫描为 428 项，其中 332 项继续开放，两种统计口径分开。 |
| 配置声明 | 24 张卡、37 项；环境实际值全部 null，runtime_verification=unverified。 |
| 技能回归 | 407／407 脚本测试通过；原基线 318 项基础上覆盖域外同义词、直接标识符、弱候选、运行意图、旅程漂移／到期／错误引用、预检失败和无变化发布等。 |
| 只读与无变化 | 10 条实际查询／审计命令执行前后，技能与知识库文件内容及修改时间不变；21 个资产重复正式 release 未改变基线或语义审校记录。 |
| 业务测试 | 知识库现有 552 个验证场景。本轮执行的 Java／业务集成／运行验证为 0；场景定义、生成脚手架、脚本测试均不等于业务覆盖。 |
| GitNexus | 七仓索引因仅涉及协作说明的 HEAD 提交再次刷新（业务源码／配置未变），最终 status 与 group 结果见 2026-09-20 附件；group 精确同步 15,567 contracts、7,916 cross-links，4,662 未匹配、1,320 降级连接；本次跳过 wildcard 匹配。Java 索引包含 PDG；跨仓图只作定位，结论打开当前源码核验。 |

GitNexus 仍报告流程截断、CC 两个超 512KB 文件跳过，以及部分仓库 embedding 容量限制；相关核心实现已直接阅读。索引和 group 无结果不能证明不存在依赖，未将这些限制包装为完整代码图。

## 查询评测

评测集 136 题。以下只统计主 rules，弱候选和旅程导航不补计分母或命中。

| 维度 | 结果 |
|---|---|
| 主能力路由 | 124/124 (100.00%) |
| 默认 Top3 任一期望规则命中 | 124/124 (100.00%) |
| 显式指定首条规则的案例（8 题） | 8/8 (100.00%) |
| 无结果拒答 | 9/9 (100.00%) |
| 状态符合预期 | 136/136 (100.00%) |
| 分组问题完整覆盖 | 3/3 (100.00%) |
| 指定跨能力覆盖 | 3/3 (100.00%) |
| 源码／运行证据边界 | 8/8 (100.00%) |

| 规则命中深度 | 任一期望规则命中率 |
|---|---:|
| Top 1 | 89.52% |
| Top 3 | 100.00% |
| Top 5 | 100.00% |
| Top 10 | 100.00% |

| 分组深度 | 整题全部必要组覆盖率（3题） | 必要规则组命中率（6组） |
|---|---:|---:|
| Top 1 | 0.00% | 50.00% |
| Top 3 | 100.00% | 100.00% |
| Top 5 | 100.00% | 100.00% |
| Top 10 | 100.00% | 100.00% |

剩余 0 题未达到全部预期；默认查询门槛通过：True。 所有本次案例通过；适用边界见下。

原“医保商品和普通商品的上下架规则有什么不一样”缺少可证明差异的已维护事实；原 MED-006 预期实为区域消息投影，已保留原题、旧预期及源码审定过程，要求通用上下架入口导航并继续源码核验，不能据此宣称差异已回答。另新增“医保价展示＋上下架入口”的简短和明确入口两个正向完整覆盖案例；所有实际失败继续逐题报告，不因弱导航存在就计为完整。完整覆盖只针对 3 道分组题、合计 6 个必要规则组，不证明跨能力问答普遍完整；整题覆盖率与组级命中率分别统计。评测输入和真实主／弱输出投影均有留存；见 [预期审定依据](../../query-eval-expectation-review.md) 与 [逐题源码复核](query-expectation-source-review.json)。

## 当前文档一致性补核

最后逐项对照已审规则、README、生命周期和验证矩阵，修正限购审核入口、已删除合同、单侧日期与八字段投影，PRICE-014事务及提交前发消息边界，准入日期标记与资质分流、失败重提顺序，库存追加入口、主数据消息角色，以及商品池、集成、字典、任务、资质和活动关系补偿摘要。保留原文与修订依据，未执行的矩阵场景明确标识，未批量刷新未变规则的语义日期。

## Gap 与风险剩余项

| 原始 365 项处置 | 数量 | 含义 |
|---|---:|---|
| deferred | 202 | 已审阅并分类，剩余独立入口或外部证据不足；继续待核验 |
| confirmed | 46 | 静态事实、风险或边界仍存在，不计作关闭 |
| promoted | 61 | 限定的候选范围已进入经审校规则，不等于整个模块完成 |
| dismissed | 22 | 有依据的重复、范围外或误报 |
| resolved | 34 | 相应文档、导航、审查或证据映射缺口已修复 |

正式风险队列共有 134 条记录：132 条 identified、2 条 resolved。这里是治理记录数量，包含历史与聚合记录，不能视作去重后的线上故障数量。两条 resolved 均是有源码依据的文档误报纠正（首营三年门禁、活动关系 Redis 序列化），不是生产代码修复。

原始与当前队列有 185 个相同的能力／Gap-ID 组合；180 个原始条目已不在当前扫描，243 个当前条目为新增。退出扫描的旧项仍保留在原始台账，不据此自动计作关闭。

仍需明确的业务意图和证据包括：成本变更只调用 B2B 下架是否符合渠道要求；Web 旧限购接口与当前 CC 契约差异；部分消息 Response 未检查／异常吞掉；医保类型混合消费、部分批次刷新与投影边界；供货、运费、预售、支付及 ERP 外部链路的未覆盖入口。每项具体证据、责任缺口与复核条件保存在能力队列和原始 Gap 台账，不能通过删除队列或刷新指纹关闭。

未确认的 Owner／Reviewer 均保留待确认。原 README 中 36 条责任声明另存历史；本轮实际审校执行者 Codex 不替代业务维护责任人。环境实际配置、DB/Redis/ES 投影、消息投递、补偿最终效果和外部服务行为未验证。未连接中间件、未操作业务数据、未修改生产代码。

## 发布记录

所有能力先发布，再发布依赖它们的旅程。深度扫描指南也统一为真实审校、风险同步后正式 release，移除绕过发布预检的直接 snapshot 示例。已修正重复发布删掉根索引 routing/governance 字段的问题，发布与全量索引共用字段投影并有专门回归。能力 release 不是原子回滚：QC 的歧义重载曾在快照阶段被拒，实查版本未推进，随后补充发布前锚点检查并纠正证据；新增映射发布后逐项确认实际基线，再关闭映射 Gap。供应等新增导航候选出现时重新审校，未绕过门禁。收尾同步曾因队列更新时间改变引起额外 revision，已保留实际发布历史，并修正无内容变化同步不改文件或日期；三类队列的跨日期回归已通过。

| 能力 | 规则数 | 最终 revision |
|---|---:|---:|
| [category-brand-tag](../../category-brand-tag/README.md) | 6 | 13 |
| [engineering-support](../../engineering-support/README.md) | 6 | 14 |
| [front-query-operations](../../front-query-operations/README.md) | 6 | 17 |
| [integration-consistency](../../integration-consistency/README.md) | 6 | 19 |
| [inventory](../../inventory/README.md) | 6 | 14 |
| [medical-insurance](../../medical-insurance/README.md) | 10 | 11 |
| [multiple-code](../../multiple-code/README.md) | 16 | 36 |
| [price](../../price/README.md) | 23 | 25 |
| [product-admission](../../product-admission/README.md) | 10 | 34 |
| [product-change-audit](../../product-change-audit/README.md) | 5 | 13 |
| [product-master-data](../../product-master-data/README.md) | 8 | 16 |
| [product-pool](../../product-pool/README.md) | 5 | 9 |
| [purchase-restriction](../../purchase-restriction/README.md) | 7 | 39 |
| [qualification-compliance](../../qualification-compliance/README.md) | 6 | 15 |
| [risk-control](../../risk-control/README.md) | 6 | 16 |
| [sales-restriction](../../sales-restriction/README.md) | 6 | 13 |
| [shelf-status](../../shelf-status/README.md) | 8 | 18 |
| [supply-procurement](../../supply-procurement/README.md) | 6 | 13 |

三条旅程最终均为 revision 1：

- [商品准入与开售阶段导航](../../journeys/journey-product-admission.md)：2 条连接。
- [价格与库存变更分支](../../journeys/journey-price-inventory-sync.md)：4 条连接。
- [可售状态装配与下单前边界](../../journeys/journey-order-pre-validation.md)：4 条连接。

## 交付入口

- [技能使用指南](../../../../.agents/skills/business-wiki/USAGE-GUIDE.md) · [v3.7.0 变更说明](../../../../.agents/skills/business-wiki/log/v3.7.0.md)
- [业务知识库首页](../../README.md) · [全景展示](../../wiki-visualizer.html) · [治理大盘](../../global-wiki-dashboard.md)
- [原始基线](baseline.json) · [原始 365 Gap 台账](original-gap-ledger.json) · [验收摘要](acceptance-summary.json) · [遗留项与复核条件](remaining-items.json)
- [导航源码纠错](navigation-source-corrections.json) · [限购矩阵同步](purchase-matrix-residual-source-review.json) · [集成与商品池导航复核](navigation-residual-source-review.json) · [价格与准入等复核](residual-capability-source-review.json) · [其他能力摘要复核](residual-secondary-source-review.json)
- [精确派生检查](strict-checks.json) · [全库校验](validation.json) · [审校队列](audit.json)
- [脚本测试日志](script-tests.log) · [查询评测原始结果](query-evaluation.json) · [逐题真实输出](query-case-results.json) · [执行与输入校验](query-evaluation-run.json) · [评测复现脚本](reproduce-evaluation.py) · [最终输入指纹](final-input-manifest.json) · [只读验证](readonly-check.json) · [无变化发布](noop-release-check.json)
- [最终正式发布](settled-releases.json) · [旅程发布](journey-releases.json) · [收尾文档修正发布](late-releases.json) · [证据映射闭环](resolved-evidence-mappings.json) · [9月19日索引状态](index-status-final.json) · [9月20日最终索引复验](index-final-20260920-summary.json) · [责任声明核验](responsibilities.json)
