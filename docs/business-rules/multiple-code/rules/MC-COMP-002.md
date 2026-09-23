# MC-COMP-002 Redis 原品活动品关系可显式重建

## 状态

有效，但能力范围有限。

## 规则

Redis 原品到活动品关系异常时，服务按非空原品列表查询活动关系，对查询返回的每个原品删除 `ITEM_ORIGINAL_ACTIVE_RELATION + originalItemStoreId` 后重建集合；查询未显式排除逻辑删除关系。直接调用服务且列表为空时不加原品条件，会查询全部关系。XXL-Job适配入口只在参数解析为非空列表时调用服务，空参数/空列表不调用但报告成功。

## 适用范围

原品到活动品 Redis 集合修复。其他业务缓存和活动品到原品反向关系不应默认由该方法修复。

## 必要投影

指定原品的 Redis 集合内容应与活动关系表查询结果一致。

## 代码证据

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/xxljob/handle/XxlJobHandler.java`：`refreshRedisActiveRelationJobHandler`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/service/impl/ItemStoreInfoActiveMinApiImpl.java`：`refreshRedisActiveRelation`
- Redis Key：`ITEM_ORIGINAL_ACTIVE_RELATION`

## 验证案例

- **Given** 一个原品在 DB 中有两个活动关系，但 Redis 集合只有一个。
- **When** 对该原品执行关系修复 Job。
- **Then** 旧集合被删除并按 DB 结果重建为两个关系元素。

## 异常与补偿

DB 查询整体为空时直接返回；部分原品无记录也不会进入分组删除，不清理这些原品的现有Redis Key。删除后逐个SADD非原子，异常可能留下缺失/部分集合。若目标是清理 DB 已无关系但 Redis 有残留的场景，当前行为与目标可能冲突，必须提请确认。

## 来源与冲突

- 代码行为：查询为空直接返回、非空先删后建已核验。
- 业务人员口径：本轮未提供新增口径。
- 需求文档：未发现对空结果清理的明确要求。
- 冲突：空 DB 是否应删除 Redis 残留属于待业务确认的潜在风险，不在本轮擅自修改。

## 维护信息

- 最后核验：2026-09-21（Codex增量源码审校；具体范围见本轮报告；未执行业务/运行验收）
- 关联规则：`MC-CONS-001`
- Job：`refreshRedisActiveRelationJobHandler`
