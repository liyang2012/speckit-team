# PR-CUST-001 限购客户关系、变更差集与新明细投影

## 状态

有效（当前源码范围）。最后核验：2026-09-19；Codex源码审校，环境与业务运行未验证。

## 规则

旧`addItemRestrict`更新时按restrictId删除旧客户关系再写输入关系，客户变更记录与主表位于同一声明事务。但变更记录只记**输入beforeCustIdList与新列表的差集**，不为全部保留客户重记“新增”；若before列表缺失，删除差集会漏记。空新列表可删除旧关系。实体将restrictId声明为@TableId；未读取物理表DDL，不据REPLACE推断唯一索引或真实幂等约束。

旧批量`batchUpdateItemRestrictAll`仍不删除旧客户集合（删除代码注释）；主事务后按每500条关系发MQ，消费者执行REPLACE、差集记录和后续ES同步。因此减少或清空输入客户不是完整集合替换。Web以`客户列表长度×商品列表长度 > maxNum`拒绝，默认10000，等于允许；该值是单次请求规模阈值，不是频率限流。

新`batchAddRestrictRecord`先按输入明细ID逻辑删除；对**非自营**商品额外查询删除历史普通维度(restrict_dimension=1)、客户单位/标签(type 1/3)明细。不能扩成删除所有总量维度。随后DTO强制普通维度、isRelationValid缺省1；当区域、客户大/小类及七项额度全空时只记清空日志、不新增。明细类型由输入/填充决定，不是所有新增必然RESTRICT_COMPANY。

`SyncRestrictToEsListener`客户范围读取`item_restrict_record`中未删且type=1的行，**SQL未限定维度、日期或开关**。阈值按返回记录数而非去重客户数：<500拼接custIds，>=500用空字符串，均标isCustRef=true；无记录标false，输出时空值转空字符串。Kafka发送不等待投影生效。

活动品旧客户复制需区分入口：createDBItemRestrict仅createQO非空时复制第一条原限购关联；常规updateDBItemRestrict先删活动品关系，再对三方原品直接返回，自营/合营才逐活动品复制。该方法无本地事务声明，不能声称所有复制失败仅影响独立事务或必然恢复。

总量关联资格两侧matcher当前相同：非dimension=2不受此附加门禁；总量isRelationValid=1放行，否则relationId=1/2被排除，null/0及其他非1/2值继续。它不替代客户类型、标签、区域的原匹配。front商品组装按storeId从storeCompanyList取relationId；companyInfo缺失时后续解引用仍可能异常，不补造会员RPC。

## 适用范围

旧客户表与新限购明细并存期间的实际写入、差集记录、关联资格和客户ES投影；额度归并/日期与订单消费另见PR-QUOTA-001/PR-SYNC-001。

## 必要结果

| 条件 | 当前结果 |
|---|---|
| 旧客户A/B/C改A/B且before完整 | 关系删旧写A/B；只记C删除，不重记A/B新增 |
| before缺失、新列表空 | 旧关系删除，删除追踪可能缺失 |
| 批量减少客户 | 未输入的旧关系不会由该方法清除 |
| 非自营新增新明细 | 额外删除普通维度type1/3；总量不属于该SQL删除范围 |
| 客户单位明细499/500行 | 499拼接ID；500写空字符串且isCustRef=true |
| 总量不允许关联、relationId=1或2 | 排除；null按非1/2分支继续 |

### 配置依赖

| 配置 Key | 源码默认值 | 生效条件 | 影响 | 证据引用 |
|---|---|---|---|---|
| `cache:ITEM_RESTRICT_CUST_RELATION_MAX_NUM` | 10000（Conv.NI解析默认） | Web批量请求客户列表非空 | 单次商品×客户数量阈值；不是QPS限流 | `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemRestrictController.java#ItemRestrictController#batchUpdateItemRestrictAll` |
| `es.itemStoreSearch.index` | 未声明默认值 | 客户范围消费者发送Kafka | 投影目标索引 | `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/SyncRestrictToEsListener.java` |

源码默认与实际环境值分开，后者未验证。

## 验证案例

必要结果六组为源码核验预期，未执行业务测试；历史020隔离测试记录仅代表当时范围，不作为当前全链路通过证据。

## 异常与补偿

单笔DB主表/关系/差集记录在声明事务内；提交后同步可失败且不撤回DB。批量关系消费者不声明跨写入/记录/消息共同事务，异常重消费次数恰为16只记日志，其余重新抛出。ES客户范围消费者也是==16边界，发送成功与实际ES更新分开。活动品先删后写存在中间失败窗口；不能以“消息重放”代替已定位补偿验证。

## 当前代码风险

before缺失导致追踪不全；旧批量减少客户残留；500阈值按记录且未去重；新明细客户投影未按维度/日期过滤；常规活动品客户关系在三方判断前已经删除；front聚合companyInfo空可能异常。业务影响需指定输入与运行证据验证，责任待确认。

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictCustApiImpl.java`
- `item2/jzt-item-cc/jzt-item-infra/src/main/java/com/jzt/zhcai/item/store/entity/ItemRestrictCustDO.java`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/store/ItemRestrictCustMapper.xml`
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemRestrictController.java#ItemRestrictController#batchUpdateItemRestrictAll`
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/base/constant/RedisKeyConstants.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictRecordApiImpl.java#ItemRestrictRecordApiImpl#batchAddRestrictRecord`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/store/ItemRestrictRecordMapper.xml`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/SyncRestrictToEsListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/SaveItemRestrictCustRelationListener.java`
- `jzt-item-consumer/src/main/resources/mapper/store/ItemRestrictRecordMapper.xml`
- `jzt-item-consumer/src/main/resources/mapper/store/ItemRestrictCustMapper.xml`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/service/impl/ItemStoreInfoActiveMinApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/restrict/ItemRestrictRecordMatcher.java#ItemRestrictRecordMatcher#matchesTotalRelation`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/restrict/runtime/ItemRestrictRecordMatcher.java#ItemRestrictRecordMatcher#matchesTotalRelation`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/store/service/impl/ItemStoreInfoServiceImpl.java#ItemStoreInfoServiceImpl#initRestrictInfo`

## 来源与冲突

- 当前源码优先；旧文档中的统一审核、全部客户变更日志与统一复制保证已按入口修正。
- 未提供业务人员确认；源码边界不等于业务意图已认可。历史内容与审校保留于版本历史及治理基线。

## 维护信息

- 审校者：Codex；依据：当前源码；最后核验：2026-09-19。
- 维护 Owner / Reviewer 待确认，本轮审校者不替代责任人。
- 关联规则：PR-AUDIT-001、PR-CUST-001、PR-SYNC-001、PR-QUOTA-001。
