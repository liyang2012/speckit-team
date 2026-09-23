# 标签分类新增三级检查与标签回收延期与动态标签SQL、集合运算与发布边界

## 入口与处理过程

`CB-TAG-001`：分类全局名称查重，新建才level<=3；回收条件expired_time而非recycle_time；30天后备份硬删。 回收先限销延期再在线支付延期再过期标记与关系；归档主表备份→删→关系备份删除。

`CB-ACTIVE-001`：类型/组枚举核对，MIXED分支没有剔除旧元素，不能称严格交集；SQL V1/V2不同。 生成SQL→组结果→集合操作/排序→差集→关系事务→按时间/数量投影→coverCount/status；局部Service与MQ入口不同。

## 完成条件

源码分支和操作先后已核验；DB/Redis/ES及MQ外部结果须分别观察，不以返回值或消息发送充当投影成功。

## 失败与补偿

editTag声明事务，但延期/回收/备份硬删无整体声明；注释不是事务证据。 归档catch后继续游标且SQL无LIMIT；jobSyncPostpon吞异常；调度执行与Redis/ES运行边界未验证。

关系服务事务仅包删除/插入；CC发布事务后发MQ；Consumer状态和投影不属于该关系事务。 handle写ERROR仍rethrow，外层16仅日志；交集、无稳定排序/时间延迟风险保留，不说错误不重试。

## 代码证据

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/ItemActiveTagRelationInfoListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/activeTag/service/ItemActiveTagApiImpl.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/activeTag/service/ItemStoreActiveTagApiImpl.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/activeTag/service/ItemBaseActiveTagApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/activeTag/service/ItemActiveTagApiImpl.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/enums/ScheduleStatusEnum.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/enums/ActiveTagGroupTypeEnum.java`
- `item2/jzt-item-cc/jzt-item-infra/src/main/java/com/jzt/zhcai/item/activeTag/entity/ItemActiveTagRuleDO.java`
- `item2/jzt-item-cc/jzt-item-infra/src/main/java/com/jzt/zhcai/item/activeTag/entity/ItemActiveTagDO.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/tagclassify/service/TagClassifyApiImpl.java`
- `item2/jzt-item-cc/jzt-item-infra/src/main/java/com/jzt/zhcai/item/tagclassify/mapper/TagClassifyMapper.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/tag/service/TagInfoApiImpl.java`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/tag/TagInfoMapper.xml`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/itemtag/service/ItemTagRefApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/common/xxljob/handler/XxlJobHandler.java`

## 关联规则

- [CB-TAG-001](../rules/CB-TAG-001.md)
- [CB-ACTIVE-001](../rules/CB-ACTIVE-001.md)
