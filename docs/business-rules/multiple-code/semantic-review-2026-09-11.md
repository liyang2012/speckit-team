# 一品多码语义审校记录（2026-09-11）

以下正文保留 2026-09-11 当时的审校状态：针对已接受的 revision 29 基线，14 条规则完成源码逐项核验，2 条删除规则因历史口径冲突待确认，当时尚未发布新快照。2026-09-12 的后续处理见文末，不再把当时的阻塞作为当前状态。规则卡的语义核验日期与 `.wiki-state.json` 的快照日期分别维护。

## 已完成的核验

详细变化、逐项结论、源码证据及其指纹保存在 [review.json](review.json) 对应规则的结构化报告中；旧审校记录保留在 history 中。

| 规则 | 本次结论 |
|---|---|
| MC-ACT-001、MC-ACT-002 | 修正消息入口门禁、原品缺失时提前返回、事务前查询异常、结果消息发送条件和非事务异常边界。 |
| MC-SHELF-001 | 区分事务内复制上下架记录与非事务末尾 autoOnShelf 校验；记录 Handler 忽略返回值、门禁及下游更新返回结果未被核验的边界。 |
| MC-SYNC-001、MC-SYNC-002 | 目标来自 Redis 正向 Set；校正 Handler 阶段顺序、遇异常时的链路行为及同步枚举数量。 |
| MC-RESTRICT-001、MC-CONS-001 | 核对新旧限购投影、三方分支、广播、front runtime 与 ES/订单投影；删除已失效的原品缺失必然 NPE 描述。 |
| MC-COMP-001 | 校正补偿维度和异常/重放边界。 |
| MC-COMP-002、MC-ENTRY-001、MC-LIMIT-001、MC-SELF-001、MC-THIRD-001、MC-SOLD-001 | 核验现有规则及事务、顺序、异常边界，保留业务结论。 |

生命周期正文和验证矩阵同步修正，并补充活动标签缺失的 lambda 返回边界、上架调用返回值被忽略的案例。

## 删除口径冲突：2026-09-11 待确认记录

- 历史口径：[MC-DEL-001](rules/MC-DEL-001.md) 记载“逻辑删除后 Redis 正向关系 Set 成员保留”，并引用 2026-07-29 人工确认。
- 当前源码：[deleteRedisActiveRelation](../../../jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/service/impl/ItemStoreInfoActiveMinApiImpl.java) 对 `ITEM_ORIGINAL_ACTIVE_RELATION + originalItemStoreId` 执行 `sRem`；删除 `ITEM_ACTIVE_ORIGINAL_RELATION + activeItemStoreId` 的代码被注释。因此源码意图是移除正向成员、保留反向 Key。
- 序列化判断：创建路径使用 GenericFastJsonRedisSerializer，删除路径手动双层 JSON 序列化。历史“序列化层级不一致”已被驳回；本次不能据此推断 SREM 无效，也不能把“反向 Key 保留”解释成“正向 Set 成员保留”。
- 影响范围：MC-DEL-001、MC-DEL-002、创建/删除/补偿生命周期、MC-V-008 及关联历史风险记录。
- 待确认处理：按当前源码修正正反向关系的表述，保留原人工口径及本次纠错原因。确认前不更新这两条规则的语义审校结论，不接受新基线。

## 验证边界

本次为当前源码静态审校和 Wiki 结构/索引校验，未执行 Java 运行测试、生产请求、Redis 实测或 DB/ES/MQ 投影验收。规则审校通过不等于运行环境最终一致性已验证。

新增代码证据已写入规则卡；发布前尚未进入 revision 29 的证据映射，相关覆盖缺口保留待发布状态。周期抽查仍应返回上述两条删除规则，而不是用刷新指纹消除待审校项。

## 2026-09-12 后续处理

- 本次收口开始时，能力已接受 revision 30，快照生成日期为 2026-09-12；两条删除规则在 `review.json` 中均记录 `semantic_verified_at=2026-09-12`。其余 14 条仍保留 2026-09-11 的语义核验日期。当天只读 audit 无待抽查项，能力级结构、审校、覆盖率、Gap、候选、风险及影响索引检查通过；这些结果说明旧“未发布”提示已过期。
- 本轮再次通过 GitNexus `context` 和当前源码核对删除路径。逻辑删除对正向 Set 执行 SREM，反向 Key 的删除语句被注释；创建时已生成的 JSON 字符串再经 `GenericFastJsonRedisSerializer` 序列化，删除时手动二次 JSON 序列化。历史“创建/删除序列化层级不同”已被驳回；不能据此继续解释为“软删保留正向成员”。
- 清理 `MC-DEL-002`、创建/删除/补偿生命周期和历史冲突摘要中的同一旧引用，保留 `refreshRedisActiveRelation` 在 DB 查询为空时直接返回、不清理旧 Key 的当前源码事实。两条删除规则重新按 prepare/mark 记录本轮实际核验，旧记录留在 history。
- 本轮仅处理文档与治理状态，不修改业务源码，不执行 Redis、DB、ES、MQ 或 Job。SREM 发起调用、序列化路径一致及本地发布通过，不代表某次环境执行中成员已移除或所有投影最终一致；删除链异常与补偿结果仍须实查。
- 本轮命令、GitNexus 结果、结构化审校和发布结果保存在 [治理证据目录](../../governance/2026-09-12-dev2/evidence/multiple-code/)。后续基线以 `.wiki-state.json` 和该目录实际发布结果为准。
