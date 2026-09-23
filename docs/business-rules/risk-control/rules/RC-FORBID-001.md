# RC-FORBID-001 不可售记录、原因初始化与全部标品ES V2查询

## 状态

有效；2026-09-19 按当前源码修正文档。运行结果未验证。

## 规则

non_sale_type=1是平台不可售，2是食品/注册证检测；forbid_record_type=1标品、2店铺商品。注册证检测何时触发由资质能力维护，不能在本卡把类型2等同于所有“临期/注销”判断。

batchReplaceItemStoreForbid在本地事务中写记录和日志，注册afterCommit后调用syncForbidToRedis；后者把标品扩到店铺商品，再发送STORAGE_ENABLED消息并调用活动品同步。syncForbidToRedisByItemStoreIds按ID取商品后发相同事件；方法名不能证明返回时Redis已写入。

`syncSpecialControlAndQualitySpecialJobHandler`是XXL任务声明，调用初始化入口；也有API可调用。未找到启动必跑的证据，不声称重启自动完成。初始化顺序为特管→质管，每批500：特管SQL选择未删除、原因“特殊管制药品”、商品维度且create_user=1的不可售记录；质管选择未删除special_type=1。两者均发送不能上架原因INSERT事件，非直接写Redis。方法有@Async声明，但同类内部调用不能据此认定实际异步执行；调度计划与执行结果未验证。

batchImportOnlyZytBuyData处理ERP店铺控销导入：01按集团内码匹配默认版本标品，02按商品编码+机构+库存组织匹配商品；deleteFlag=0补不可售，1删除相关原因记录。它并不独自证明智药通下单一定可购。

### 全部标品选择列表（只读）

当前Web `/item/storeForbid/listAllV2` 经Service→Dubbo Client→CC getItemStoreForbidListAllV2→ItemBaseInfoEs8SearchServiceImpl读取ES。`/listAll`仍走旧SQL方法，两个路径不可混写。

ES固定is_delete=0，base_no精确term；名称和厂家当前是原字段match_phrase，未使用.c_prefix_match子字段。非空条件AND，按item_id ASC，pageSize 1–1000，searchAfter非空须正数。读取pageSize+1判断hasNext，CC仅有下一页时以最后一条itemId产生nextSearchAfter；不返回创建人，也不在该路径写不可售记录。查询异常包装IllegalStateException，不回退SQL。

### 配置依赖

| 配置 Key | 源码默认值 | 生效条件 | 影响 | 证据引用 |
|---|---|---|---|---|
| `item.index.itemBaseInfo` | `item-base-info` | V2 ES8标品查询 | 指定读取索引；与旧SQL、禁售写入无关 | `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/base/service/ItemBaseInfoEs8SearchServiceImpl.java` |

环境实际索引配置与数据同步状态未验证。

## 适用范围

- 包含：本卡列明的方法、条件与源码声明的副作用。
- 排除：未连接的运行环境、外部系统真实生效和相邻能力的完整业务规则；引用相邻卡仅用于导航。

## 必要结果

源码检查须满足上列分支和执行顺序。涉及DB、Redis、ES、MQ时，应分别观察记录和投影；方法返回或消息发送不能代替端到端完成证明。本次只核验源码与文档，不报告这些运行结果已成立。

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/base/service/ItemStoreForbidApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/base/service/ItemBaseInfoEs8SearchServiceImpl.java`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/base/ItemStoreForbidRecordMapper.xml`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/special/ItemQualitySpecialGoodsMapper.xml`
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/base/controller/ItemStoreForbidController.java`
- `item2/jzt-item-web/jzt-item-app/src/main/java/com/jzt/zhcai/item/base/service/ItemStoreForbidService.java`
- `item2/jzt-item-web/jzt-item-infras/src/main/java/com/jzt/zhcai/item/base/remote/ItemStoreForbidDubboApiClient.java`
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/config/enums/ItemStoreForbidRecordEnum.java`
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/config/enums/ItemStoreForbidStatusEnum.java`

## 验证案例

见 [生命周期验证矩阵](../verification/lifecycle-cases.md) 中 `RC-FORBID-001` 的正常、边界和失败场景。矩阵是待执行案例，不是测试已通过的记录。

## 异常与补偿

afterCommit发送失败不会回滚已提交记录；初始化任务异常标记失败，没有凭此自动修复全部投影的保证。V2是独立只读路径，失败直接返回异常。

## 当前代码风险

控销导入deleteItemIdList分支加入了itemStoreId而非itemId，且分批lambda转换使用外层sellPushVos，可能重复处理整批；未修业务代码。初始化游标SQL没有ORDER BY，不能保证全量覆盖。责任待确认，需专用数据和运行证据复核。

## 来源与冲突

- 代码行为：以上源码逐段核验，GitNexus用于入口定位，当前文件确定事实。
- 业务人员口径：未提供；实际Owner/Reviewer仍待确认。
- 需求或设计：不覆盖当前实现事实。
- 修订：撤回旧文档中无源码支持的统一顺序、即时生效或重试保证。原正文和审校记录保存在v3.7.0基线及review历史；业务意图是否要求更强保证仍待确认。

## 维护信息

- 最后核验：2026-09-19
- 关联规则：`RC-RISK-001`, `RC-SPECIAL-001`, `RC-BLACK-001`, `RC-OUTBOUND-001`, `RC-INTEG-001`
- 关联需求：无
