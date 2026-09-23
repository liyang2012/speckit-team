# CB-JSP-001 经营范围校验的前台V2与Consumer边界

## 状态

有效；2026-09-19依据当前源码修正。运行效果未验证。

## 规则

校验使用调用方传入的许可/禁用集合，并非该方法自己按branch/store查询资质。

前台fillJspClassifyStatusV2先对每个商品校验平台范围，再在filterType=2且bindStoreIdList含当前店铺时校验店铺范围。默认filterType=1；未建采时不据此强制执行店铺层。许可匹配可用(经营简码或新分类编码)与组合简码；checkJspRange要求每个组合码均在其按2字符展开的祖先许可范围里。全部范围为空不通过；禁用范围任一码命中即可拒绝。

不满足许可、命中禁用疗效/剂型/管理类型/范围或不可经营类别时设effectiveStatus=11并填原因；许可通过不会自动把已有其他失败状态重置为可售。不可经营类别按配置的存储条件和简码：两者都配置时AND，单项时只判断该项。

Consumer同名fillJspClassifyStatus是另一实现：符合店铺条件时先检查店铺，失败会continue，再检查平台；未见前台V2的新分类编码fallback，且仍有冷链类别固定判断，不能宣称两端公式/次序一致。旧前台fillJspClassifyStatus已Deprecated，也不能混同V2。

CommonNameUpdateJspClassifyListener是相邻桥接：itemId存在则取通用名，commonName存在也再处理，二者并非互斥。实际Service从同通用名标品的挂网分类关系聚合，删旧后批量插入item_sale_classify_common_name，建立的是通用名→挂网分类，并非直接写经营简码。无标品或无分类关系时早返回，不能保证清掉旧桥接。

## 适用范围

- 包含：本卡明确列出的方法、配置声明和分支。
- 排除：其他同名服务的未读实现、外部运行状态、未指定的全局业务保证。

## 必要结果

本卡的分支、执行顺序及失败边界与源码一致；需要分别验证DB、缓存、消息和下游投影的实际结果。当前源码核验不代表运行验收完成。

## 代码证据

- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/jspclassify/service/impl/JspClassifyServiceImpl.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/service/JspClassifyDubboApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/common/rocketmq/consumer/core/CommonNameUpdateJspClassifyListener.java`
- `item2/jzt-item-cc/jzt-item-infra/src/main/java/com/jzt/zhcai/item/saleclassify/service/impl/SaleClassifyCommonNameServiceImpl.java`

## 验证案例

见 [生命周期验证矩阵](../verification/lifecycle-cases.md) 的 `CB-JSP-001` 场景。未运行的业务案例不得记为已通过。

## 异常与补偿

校验只填DTO，不是上架或下单事务。桥接删后插无整体事务；异常重消费恰为3时只记录，其他抛异常。两端差异、空数据早返回旧关系残留需业务意图和运行样本复核。

## 当前代码风险

校验只填DTO，不是上架或下单事务。桥接删后插无整体事务；异常重消费恰为3时只记录，其他抛异常。两端差异、空数据早返回旧关系残留需业务意图和运行样本复核。 责任待确认；需要指定输入与对应状态/消息证据复核，不计作已解决。

## 来源与冲突

- 当前源码为实现依据，GitNexus仅定位；旧版超出实现的描述已修订。
- 原正文/审校记录保存在v3.7.0基线和review历史；未提供业务人员确认，代码风险是否需改变行为待确认。
- 中间件未连接，物理DDL未查验，部署配置和调度执行未验证。

## 维护信息

- 最后核验：2026-09-19
- 关联规则：`CB-BRAND-001`、`CB-SC-001`、`CB-DICT-001`、`CB-TAG-001`、`CB-ACTIVE-001`
- 关联需求：无
