# CB-TAG-001 标签分类新增三级检查与标签回收延期

## 状态

有效；2026-09-19依据当前源码修正。运行效果未验证。

## 规则

TagClassifyApiImpl名称查重是按全表tag_classify_name查询，不带parent过滤；新增时由父level+1计算，>3拒绝，缺父或无父按1。编辑分支直接updateById，不重跑新增level检查；不能写成所有操作都强制最多三级。

TagInfoApiImpl.editTagInfo按店铺+标签名查重并增改，声明事务。V2增改还重置expiredTime为当前+90天和itemTime。postpone把指定标签延期90天、恢复过期关联、发送受影响商品同步事件；方法未声明同样事务。

回收入口tagRecycleHandler先给限销使用标签延期，再给在线支付使用标签延期，最后处理expired_time<当前且未删除、未过期的标签：is_delete/is_expired置1，recycle_time记录回收时刻，并处理关系及通知。recycle_time是结果，不是回收触发时间。

expiredTagDeleteHandler选择expired_time早于30天前且is_delete=1的记录，调用processExpiredTagDelete备份主表、物理删除主表、再备份及物理删除关系；不是“到期即硬删”。该被调方法没有@Transactional，不能凭注释认为备份删除原子。初始化入口按Mapper扫描标签并设90天，不应声称仅处理原值缺失的记录。XXL有三个任务声明，真实启用时间/频率未验证。

## 适用范围

- 包含：本卡明确列出的方法、配置声明和分支。
- 排除：其他同名服务的未读实现、外部运行状态、未指定的全局业务保证。

## 必要结果

本卡的分支、执行顺序及失败边界与源码一致；需要分别验证DB、缓存、消息和下游投影的实际结果。当前源码核验不代表运行验收完成。

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/tagclassify/service/TagClassifyApiImpl.java`
- `item2/jzt-item-cc/jzt-item-infra/src/main/java/com/jzt/zhcai/item/tagclassify/mapper/TagClassifyMapper.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/tag/service/TagInfoApiImpl.java`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/tag/TagInfoMapper.xml`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/itemtag/service/ItemTagRefApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/common/xxljob/handler/XxlJobHandler.java`

## 验证案例

见 [生命周期验证矩阵](../verification/lifecycle-cases.md) 的 `CB-TAG-001` 场景。未运行的业务案例不得记为已通过。

## 异常与补偿

归档每批异常捕获后继续推进游标，可能部分完成；expriedDeleteAllPage SQL未使用pageSize LIMIT。延期/回收/关系同步也非跨DB-MQ事务；jobSyncPostpon捕获异常仅记录，不能保证下次必补齐。

## 当前代码风险

归档每批异常捕获后继续推进游标，可能部分完成；expriedDeleteAllPage SQL未使用pageSize LIMIT。延期/回收/关系同步也非跨DB-MQ事务；jobSyncPostpon捕获异常仅记录，不能保证下次必补齐。 责任待确认；需要指定输入与对应状态/消息证据复核，不计作已解决。

## 来源与冲突

- 当前源码为实现依据，GitNexus仅定位；旧版超出实现的描述已修订。
- 原正文/审校记录保存在v3.7.0基线和review历史；未提供业务人员确认，代码风险是否需改变行为待确认。
- 中间件未连接，物理DDL未查验，部署配置和调度执行未验证。

## 维护信息

- 最后核验：2026-09-19
- 关联规则：`CB-BRAND-001`、`CB-SC-001`、`CB-DICT-001`、`CB-JSP-001`、`CB-ACTIVE-001`
- 关联需求：无
