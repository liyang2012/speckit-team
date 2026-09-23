# PR-THIRD-001 三方入口、导入与两条导单系数路径

## 状态

有效。最后核验：2026-09-19（Codex 当前源码审校；未执行业务运行验收）。

## 规则

三方有独立Controller，但不能说所有三方额度均为type+count：单笔addRestrict接收分列额度；批量/Excel可使用type+count映射到日/周/月数量，代码只设置选中字段，不保证清空其它字段。三方独立Controller之外，普通ItemRestrictController.add也仅接受businessModel=3；审核差异见PR-AUDIT-001。

三方批量custBigTypeNo是大类编码集合，通过缓存映射为小类编码/名称，并非将中文直接转成大类编码；缓存缺失大类对应列表时flatMap可异常。Excel上传按businessModel字符串3选择5000上限，其余1000；校验和有效行导入可能部分成功。三方getThirdRecordInfoByItemStoreId取SQL普通维度1、restrict_type2、未删除记录的第一条，没有ORDER BY，不代表全量明细或稳定唯一结果。

独立三方 itemRatioChange 在Controller校验请求businessModel=3和商品ID，空新系数用于本地比较时归1；先调用外部开放平台 com.jzt.zhcai.open.itemratio.api.ItemRatioApi 读旧系数，有变更且活动未结束则拒绝；准备旧价/库存/零售价后调用外部editItemRatio，再按返回值更新三方库存价格，最后调用本地updateItemRatio写包装和起购。外部接口实现不在本轮可核验证据中，不能把其合同与本地同名类汇聚。

本地 ItemRestrictApiImpl.updateItemRatio 校验的是请求businessModel，只更新大小包装数量/拆零、旧表startNum和数据库变更日志，日志发ES在事务内；导单系数和isDecimal仅比较/写日志，**不是由此方法写入**。原文“此方法更新系数、小数并保证价格库存ES一致”删除。多次外部调用与本地DB没有统一事务，空响应/失败响应/缺旧系数等可在途中异常；本地DTO默认1与外发VO原始null的差异不能假定外部等价处理。

另一路本地 ratio.ItemRatioApiImpl.batchEditItemRatio 通过事务Bean写本地ratio表与minUnit/startNum，随后ES日志及限购/库存Redis/外围消息；只在系数变化时通知ERP明细重算，与三方开放平台入口独立。重算当前仅orderCount和timeRangeCount，周期日周月未换算，见PR-SYNC-001。

ERP普通明细虽与三方系数同属导航，本身仅接受自营。Web dataXBatchAddRestrict接纳LS001/LS003、正数量以及role001客户单位/002区域类型/003类型；代码不处理注释中的005。无效类型/数量在非初始化时加入删除列表，未知role直接跳过；下游响应未检查。CC普通ERP按ERP主键维度1先删后校验自营，再orderCount除正系数FLOOR；总量入口对日周月及timeRangeCount初次换算。不能概括为“所有ERP额度自动随系数正确更新”。

## 适用范围

当前列明入口与当前源码；数据库、缓存、消息和下游投影的运行结果未验证。

## 必要结果

| 条件 | 当前结果 |
|---|---|
| 三方单笔与批量 | 单笔可分列；批量type映射仅覆盖选中字段 |
| 大类缓存缺失 | 小类flatMap可能异常，不保证成功转换 |
| 三方Excel 5001行 | 行数拒绝；允许行数不等于每行有效 |
| 仅调用本地updateItemRatio | 包装/起订/日志，不写系数或isDecimal |
| 三方外部编辑成功、本地失败 | 可能部分完成，逐系统回查 |
| ERP非自营/未知role | CC非自营不插新，Web未知role跳过；删旧顺序须单独核验 |

## 代码证据

- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/third/store/controller/ItemThirdRestrictController.java`
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemRestrictController.java#ItemRestrictController#addItemRestrict`
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/vo/ItemThirdLimitNumberExcelRes.java`
- `item2/jzt-item-web/jzt-item-app/src/main/java/com/jzt/zhcai/item/third/store/service/ItemThirdRestrictService.java`
- `item2/jzt-item-web/jzt-item-app/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictRecordService.java#ItemRestrictRecordService#dataXBatchAddRestrict`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictApiImpl.java#ItemRestrictApiImpl#updateItemRatio`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictRecordApiImpl.java#ItemRestrictRecordApiImpl#erpBatchAddRestrictRecord`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictRecordApiImpl.java#ItemRestrictRecordApiImpl#erpBatchAddTotalRestrictRecord`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictRecordApiImpl.java#ItemRestrictRecordApiImpl#getThirdRecordInfoByItemStoreId`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/store/ItemRestrictRecordMapper.xml`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/ratio/service/ItemRatioApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/ratio/service/ItemRatioService.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/ItemRatioSyncErpRestrictRecordListener.java`

## 验证案例

上述必要结果是源码推导的验证预期；验证矩阵见 `../verification/lifecycle-cases.md`，未执行。

## 异常与补偿

外部空/失败响应与中途异常需逐系统核验；保留字段未写、类型映射、周期重算遗漏风险；不把消息发送或旧描述当运行通过。

## 当前代码风险

三方批量未清非选中字段、映射缺失、首条无序、外部失败未充分检查及跨系统部分提交；本地updateItemRatio日志可声称小数变更却未写该字段；ERP先删旧后资格过滤与系数重算覆盖不足。开放平台实现与实际环境行为未验证。

## 来源与冲突

- 当前代码为本轮事实来源；业务人员口径未提供，不将未经确认的业务意图写成已满足要求。
- 文档旧描述不符处按当前实现修正；运行行为未验证。

## 维护信息

- 审校者：Codex；核验日期：2026-09-19；依据：当前源码。
- 责任 Owner / Reviewer：待指定；本轮审校者不替代维护责任人。
