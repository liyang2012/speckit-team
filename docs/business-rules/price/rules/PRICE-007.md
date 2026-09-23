# PRICE-007 价格托管 CREATE / UPDATE / END

## 状态

有效。最后核验：2026-09-19（Codex 当前源码审校；未执行业务运行验收）。

## 规则

监听器校验事件与商品 ID，按商品取 Redis `setIfAbsent` 锁（值固定 LOCKED、5 秒），事务模板内先检查状态顺序，再读商品及经营模式。CREATE 要求没有有效托管、UPDATE/END 要求已有有效托管；CREATE/UPDATE 价格必须 > 0。自营低于正成本时拒绝，合营仅 warn，成本缺失/非正放行，三方跳过成本比较。

CREATE 保存托管记录后按经营模式处理，UPDATE 先改价格再改托管记录。自营建立 source=10、群体全国、长期到 2199-12-31 的价格策略主/明细；已有策略查询未过滤 is_delete，更新分支只改价格/更新时间，**不恢复逻辑删除状态**。合营/三方只 update 当前配置价格类型的现存价格行，不补插缺失行，然后重建 Redis 价格 hash。该类型来自配置，不能无条件写死 COMMON-PRICE。

END 逻辑删除托管；自营同时逻辑删除策略主/明细，三方开启 ERP 价格同步时在事务内发送价格同步标识消息。事务模板返回 true 后才通知比价中心；此推送内部 catch 只记日志。

## 适用范围

当前列明入口与当前源码；数据库、缓存、消息和下游投影的运行结果未验证。

## 必要结果

| 条件 | 当前结果 |
|---|---|
| CREATE 已有有效托管 / UPDATE 无有效托管 | 返回 false，消费不抛错重试 |
| 自营正成本且托管价低于成本 | 拒绝写入 |
| 合营低于成本 / 自营合营查不到正成本 | 前者 warn 后继续，后者直接放行 |
| 合营三方无对应价格行 | update 可能 0 行，不新建价格行 |
| 三方 END 且 ERP 同步标识为 1 | 事务内发送价格同步标识 MQ |
| 异常且重消费次数 >= 4 | 只记放弃日志，不继续抛出 |

## 代码证据

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/ItemPriceTrustListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/producer/ItemApplySendOpenPriceRocketService.java`

## 验证案例

上述必要结果是源码推导的验证预期；验证矩阵见 `../verification/lifecycle-cases.md`，未执行。

## 异常与补偿

业务校验返回false正常消费；异常重消费>=4只日志。锁租约/无token、再托管软删残留、缺策略NPE、缺价不插入、通知吞异常保留为源码风险；运行未验证。

## 当前代码风险

5 秒锁无续约且 finally 无所有者令牌比较直接 delete，超时重入可能删除他人锁。DB 事务不包含 Redis/MQ 原子提交；事务内 Redis 与三方 END 消息可能先于提交。自营重新托管命中已删除策略不恢复，END 缺策略还会解引用空记录。比价通知失败被吞，不能宣称重试必补偿。

## 来源与冲突

- 当前代码为本轮事实来源；业务人员口径未提供，不将未经确认的业务意图写成已满足要求。
- 文档旧描述不符处按当前实现修正；运行行为未验证。

## 维护信息

- 审校者：Codex；核验日期：2026-09-19；依据：当前源码。
- 责任 Owner / Reviewer：待指定；本轮审校者不替代维护责任人。

## 关键配置项

| 配置 Key | 源码默认值 | 生效条件 | 影响 | 证据引用 |
|---|---|---|---|---|
| third.memberPriceType | 未声明 | 合营/三方托管价格写入 | 指定更新的价格类型 | `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/ItemPriceTrustListener.java` |

以上仅为源码默认值，实际环境配置未验证。
