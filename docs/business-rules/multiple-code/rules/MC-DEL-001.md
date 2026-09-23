# MC-DEL-001 逻辑删除按游标分批尝试处理未删除活动品

## 状态

有效。2026-09-12 复核删除与 Redis 关系序列化路径；运行环境投影结果未验证。

## 规则

活动整体逻辑删除时，系统按活动 ID 和类型查询全部未删除活动关系，每批最多 500 条，为每条设置 `isDelete = 1`、`activeState = 2`，并进入正常 `handActive` 删除链。循环上限取开始时count/500+1，按info_active_id推进；单条返回false不重试，不保证并发新增或失败项已全部处理。

## 适用范围

自营和三方 `DELETE_ACTIVITY(64)`。

## 必要投影

活动关系删除态、活动品业务数据的逻辑删除状态、Redis 正向关系 SREM 移除成员、ES 不再暴露、相关非事务数据同步。逻辑删除通过 `deleteRedisActiveRelation` 执行 `connection.sRem` 移除正向关系（`ITEM_ORIGINAL_ACTIVE_RELATION` Set）中的对应成员；而反向关系（`ITEM_ACTIVE_ORIGINAL_RELATION`）删除代码在源码中被注释保留。

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/fission/service/ProductFissionDubboServiceImpl.java`：专属删除事务及条件更新
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/fission/service/ProductFissionDeleteProjectionService.java`：提交后独立处理 Redis 与 Kafka
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/fission/service/ProductFissionRuleEsSyncService.java`：同商品规则锁包围提交与投影

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/self/service/impl/ItemStoreSelfCreateApiImpl.java`：`deleteAllActiveByActiveId`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/third/service/impl/ItemStoreThirdCreateApiImpl.java`：`deleteAllActiveByActiveId`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/mapper/ItemStoreInfoActiveMapper.java`：`countActiveInfosNoDeleted`、`getActiveInfosNoDeleted`
- `jzt-item-consumer/src/main/resources/mapper/multiplecode/ItemStoreInfoActiveMapper.xml`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/handle/redis/RedisItemStoreInfoActiveRelationHandler.java`：逻辑删除调用 `deleteRedisActiveRelation`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/service/impl/ItemStoreInfoActiveMinApiImpl.java`：`deleteRedisActiveRelation` 的 SREM 成员序列化与反向 Key 保留
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/redis/RedisConfigure.java`：`stringRedisTemplate` 的 `GenericFastJsonRedisSerializer` 覆盖（L147-153）
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/handle/MultipleCodeHandleService.java`：`tran` 的 DB 事务边界与 Redis/ES 后续阶段
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/handle/ConcreteHandlerConfig.java`：关系 Handler 位于事务调用链，Redis 操作不随 DB 回滚

## 验证案例

- **Given** 一个活动有 501 条未删除活动品关系。
- **When** 消费逻辑删除消息。
- **Then** 至少分两批遍历，在静态数据且每条处理成功的前提下，501条关系分两批进入删除处理；DB 关系进入删除态（`isDelete=1`、`activeState=2`），ES 更新删除标记；Redis 正向关系 Set 成员被 SREM 移除，反向 Key 保留。

## 异常与补偿

单条事务失败时 `handActive` 返回 `false`，调用循环不会主动抛错。创建和删除路径的 Redis 序列化层级一致（创建时 `stringRedisTemplate.opsForSet().add` 经过 `GenericFastJsonRedisSerializer` 双层包裹，删除时 `raw sRem` 手动双层 `JSON.toJSONString`），不能继续用序列化层级不一致解释成员残留。关系 Handler 捕获 Redis 异常并记录日志，调用方没有核验 SREM 返回的实际移除数；是否已删除须检查运行结果。该 Handler 虽在 DB 事务调用链中，Redis 操作不随 DB 回滚。`refreshRedisActiveRelation` 用于从 DB 重建 Redis 正向集合，DB 为空时不清理 Redis Key。

## 来源与冲突

- 代码行为：`deleteRedisActiveRelation` 中 `connection.sRem` 实际移除正向 Set 成员，反向 Key `connection.del` 被注释；分页大小、状态赋值、循环调用已核验。
- 业务人员口径纠错：历史口径（2026-07-29）曾记录“软删后保留正向关系”，与实际代码行为冲突。按“代码行为 > 业务人员口径”原则，以实际执行 SREM 移除正向成员为准。
- 需求文档：未发现冲突。
- ~~冲突：CONF-001 曾认为 SREM 序列化层级不匹配~~——已驳回。`stringRedisTemplate` 被 `RedisConfigure` 覆盖为 `GenericFastJsonRedisSerializer`，创建路径经过 serializer 后同样是双层序列化。

## 维护信息

- 最后核验：2026-09-22（Codex发布前增量源码审校；复核记录见 [发布收敛记录](../../../experiments/multiple-code-understanding/release-closure/README.md)；未执行真实中间件验收）
- 关联规则：`MC-DEL-002`、`MC-CONS-001`
- 消息类型：`64`

## 商品裂变专属删除边界（2026-09-21，本地实现）

上文描述旧活动整体删除；新 `/item/store/fission/delete` 不使用该链。CC `ProductFissionDubboServiceImpl#deleteProductFission` 持商品规则锁，在本地事务核对店铺、自营、type2、未删和状态1/2，再条件更新主表（影响行必须1）、软删关系及有效规则；任何竞争失败回滚，不释放规则配额。已删除商品先验归属再幂等返回。

提交后 `ProductFissionDeleteProjectionService#sync` 沿用历史删除逻辑：事务内取得关联记录的实际 activeId/activeType/activeItemStoreId，使用同一 DTO 双层 JSON 序列化并通过 raw SREM 精确移除正向成员，保留反向 Key；不扫描或重建 Set。继续发送 ES 删除/下架局部更新。提交后投影失败只记日志，不宣称回滚；未新增原品删除级联。

证据：`ProductFissionDubboServiceTest`、`ProductFissionDeleteTest`；数据库真实竞争/回滚、Redis serializer 实测和 ES下线仍待联验。
