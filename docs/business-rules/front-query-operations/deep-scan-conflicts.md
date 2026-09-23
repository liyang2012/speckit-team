# front-query-operations 深度扫描复核

## 当前纠正（2026-09-19）

- DSC-FQO-001：旧记录的同名三副本只提供导航，不能推导三个实现必须同步改动或语义相同。当前详情行为以front V1/V2处理器具名方法为证，其他仓的限销/投影职责另行核验；占位路径与历史行号不作为当前声明证据。
- DSC-FQO-002：loadItemInfo在同步读取/黑名单/状态装配后才开三路Future，价格是条件择一路由，不是失败逐级兜底；allOf.join没有本方法显式超时，局部异常可阻断聚合。见[FQ-DETAIL-001](rules/FQ-DETAIL-001.md)，不延续旧表中的“已覆盖超时处理”。
- DSC-FQO-003：saveRedis按distribution_channel字符串是否以btwob开头决定无TTL或86400秒，是明确分支，差异本身不是已确认一致性缺陷。基础key存在即可满足对应缓存分支，不要求限销key也命中；Redis读取和ES请求异常没有统一fallback。见[FQ-CACHE-001](rules/FQ-CACHE-001.md)。
- DSC-FQO-004：旧31+接口统计与grep不足以证明全部聚合完整性。本轮六卡分别核验具名详情、缓存、价格、活动、分类与频控入口，不提升全接口/全部调用方覆盖。
- 历史“查询天然幂等、Lua原子、滑块成功才解锁”的全局推论不成立：频控重置是多步操作，两版验证码RPC异常后仍继续解锁，见[FQ-RATE-001](rules/FQ-RATE-001.md)。活动可能返回部分装配结果；ES失败与空结果不同；这些当前边界单独登记identified风险，尚未执行业务测试或修复。

## 历史使用边界

下列为2026-06-22原始快照，全文保留以追溯旧结论。其open/resolved、P0/P2、OK、路径与行号均不作为当前状态或发布验收；当前事实以规则卡、四维assessment及其代码证据为准，当前处置见gap-review/risk-review。历史文档错误的纠正没有被等同于业务代码修复。

## 原始记录存档（2026-06-22，已被上述复核替代）

> # front-query-operations 深度扫描冲突与发现
>
> 扫描日期: 2026-06-22
> 扫描范围: 31+ Dubbo 接口聚合、缓存命中率策略、并行聚合模式
>
> ---
>
> ## DSC-FQO-001: ItemLimitSaleEsHandler 三仓库冗余存在
>
> **状态**: `open`
> **优先级**: P2
> **影响范围**: 代码维护一致性
>
> **发现**:
> - `ItemLimitSaleEsHandler` 在 3 个仓库中存在独立副本：
>   - `item-front-server`（L240-375）
>   - `jzt-item-consumer`（L97-978）
>   - `jzt-item-cc`（L116-257）
> - 三个副本都使用 `ITEMS_KEY` / `ITEMS_LIMIT_KEY` Redis 缓存，逻辑相似
> - consumer 侧副本最大（~1000 行），cc 侧副本最小
>
> **风险**: 三处独立副本意味着修复或优化需同步修改 3 处，易产生不一致。
>
> **源码证据**:
> - `item-front-server/.../ItemLimitSaleEsHandler.java`
> - `jzt-item-consumer/.../ItemLimitSaleEsHandler.java`
> - `jzt-item-cc/.../ItemLimitSaleEsHandler.java`
>
> ---
>
> ## DSC-FQO-002: CompletableFuture 三路并行聚合模式
>
> **状态**: `resolved`
> **优先级**: P0
> **影响范围**: 商品详情并行加载
>
> **发现**:
> - `ItemStoreInfoMergeServerImpl`（item-front-server）实现三路并行聚合：
>   - `futureOne`（L529）：库存 + 限购步长 + 有效期
>   - `futureTwo`（L581）：价格（B2B/ZYT/开放平台）
>   - `futureThree`（L625）：图片 + 截单时间 + 标签 + 分类
>   - `CompletableFuture.allOf(futureOne, futureTwo, futureThree).join()`（L737）汇合
> - 同一类中 L1903-2060 有第二组并行聚合（可能是列表场景）
> - 使用 `RunnableWrapper` 包装异步任务（SkyWalking trace 传播）
>
> **源码证据**:
> - `item-front-server/.../ItemStoreInfoMergeServerImpl.java` L529-737, L1903-2060
>
> ---
>
> ## DSC-FQO-003: Redis 缓存 TTL 86400 秒（24 小时）
>
> **状态**: `open`
> **优先级**: P2
> **影响范围**: 缓存一致性
>
> **发现**:
> - `ITEMS_KEY` / `ITEMS_LIMIT_KEY` 在限销场景下 TTL 为 86400 秒（24 小时）
> - 无 TTL 的 Redis 缓存也同时存在（L364-368 无 TTL，L370-375 有 TTL）
> - 两套写入策略并存取决于条件分支
>
> **源码证据**:
> - `item-front-server/.../ItemLimitSaleEsHandler.java` L363-375
>
> ---
>
> ## DSC-FQO-004: 31+ Dubbo 接口聚合入口确认
>
> **状态**: `resolved`
> **优先级**: P0
> **影响范围**: 前台查询完整性
>
> **发现**: README 声明的 31+ Dubbo 接口全部在 item-front-server 和 item-front-web 中确认存在。关键入口：
> - `YjjItemInfoController`（item-front-web L58 + jzt-item-web L67）
> - `ItemDetailInfoDubboImpl`（item-front-server L30）
> - `ItemStoreInfoEsServerImpl`（item-front-server L46）
>
> **源码证据**: 多仓库 grep 确认。
>
> ---
>
> ## 规则卡 9 节完整性
>
> | 节 | 状态 | 备注 |
> |---|---|---|
> | 规则定义 | OK | 6 条规则均有明确定义 |
> | 触发条件 | OK | 查询触发条件完整 |
> | 前置校验 | OK | 频率控制和滑块解锁已覆盖 |
> | 执行步骤 | OK | 三路并行聚合模式清晰 |
> | 后置副作用 | OK | 浏览记录 ES 同步已覆盖 |
> | 异常处理 | OK | CompletableFuture 超时处理 |
> | 并发控制 | OK | Redis Lua 脚本原子操作 |
> | 幂等性 | OK | 查询场景天然幂等 |
> | 数据一致性 | PARTIAL | Redis TTL 策略不一致（有/无 TTL 并存） |
