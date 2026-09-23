# B2B 上架集合一致性检查

## 入口与处理过程

2026-09-19 核验ItemShelfStatusCheckApiImpl和Mapper。checkItemShelfStatus对存在的商品比较三个“是否在B2B上架集合”结果，而非逐个比较所有shelfStatus值或全部渠道：

1. 主表：is_delete=0且distribution_channel LIKE 'btwob%'。
2. 渠道表：is_delete=0、distribution_channel='btwob'且channel_shelf_status=3。
3. ES：terms商品IDs且distribution_channel=btwob，from=0、size=2000，读取命中ID；没有在此分页。

主表与渠道集合不同记checkType=2；主表与ES不同记1，先写检查记录。isFix=true时调用fixItemShelfStatus：类型2递增B2B渠道version并把该类检查记录置删除；类型1按主表字段发送Kafka状态更新后把检查记录置删除。类型为空时两类都执行。

## 完成条件

查询返回true或检查记录被置删除不等于修复完成。须在消息投递/消费后再次读取DB与ES确认B2B集合一致；其他渠道、日志和完整状态值不属于此检查保证。

## 失败与补偿

ES查询catch异常后返回空集合，可能把查询失败识别为大量差异；2000条命中上限也可能制造假差异。修复逻辑没有等待消息回执或读后校验便删除检查记录。版本增加是否触发部署中的同步、Kafka最终消费及自动重试均未运行验证，不声明必然一致。

## 代码证据

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/shelfstatuscheck/api/impl/ItemShelfStatusCheckApiImpl.java`
- `jzt-item-consumer/src/main/resources/mapper/shelfstatuscheck/ItemShelfStatusCheckMapper.xml`

## 关联规则

- [SS-SHELF-001](../rules/SS-SHELF-001.md)
- [SS-SHELF-002](../rules/SS-SHELF-002.md)
