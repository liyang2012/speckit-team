# 一品多码活动品医保配置重建与身份改写

## 触发条件与入口

生产操作清单→活动品DB物理删除/重建→Redis按原品缓存重写商品ID→发活动品区域事件；本篇不把生产成功或事件顺序当作最终一致。

## 核心业务对象

医保类型、baseNo、itemStoreId、medicalId、地区记录集合，以及所需DB/Redis/消息/展示投影。黑名单为独立配置对象，不修改医保配置行。

## 正常处理过程

### MED-009

一品多码的医保配置联动由 CC syncActiveItemMedicalInsuranceSetting 生产顺序列表UPDATE_DB_ITEM_MEDICAL_INSURANCE_SETTING、UPDATE_REDIS_ITEM_MEDICAL_INSURANCE_SETTING；表示事件要求执行的操作，不证明已消费完成。consumer创建活动品医保时读取原品记录，逐活动品复制，重置medicalId、审计人/时间/version等字段后插入。

更新DB分支先解析活动品集合，物理删除这些活动品医保记录，再查原品；原品为空就返回，活动品保持清空，否则重新复制插入。活动品物理删除入口要求原品ID和活动品ID非空。这里按itemStoreId删除，不是医保type3单独SQL过滤。

更新Redis分支读取原品type3缓存，逐活动品把JSON记录的itemStoreId改成活动品ID，先del活动品key；仅原缓存非null才set（可为[]），随后逐活动品发送区域ES消息。因此内容不是字节相同复制。保存/缓存消费中的同步通知异常可被catch，但CC删除type3的同步调用不在同样catch内。

## 状态变化与必要结果

分别检查活动品DB记录、缓存内部身份及区域投影；原品缓存本身若不完整，复制不会自动恢复缺失记录。

## 失败表现

本文已读实现方法无统一DB/Redis事务，事件清单顺序不等于跨系统原子性；DB删除后重建、Redis删除后set可能部分完成。消费整体框架重试及运行最终状态仍需一品多码规则和运行证据。

## 重试与补偿

只有具体消费者或任务定义的重试范围成立；消息发送返回和Job成功不替代下游完成。运行环境、消费者启停、Kafka确认、ES最终字段未验证。

## 并发、顺序与幂等

活动品重建及缓存沿用原品当前状态，原品缓存不完整可传播；本轮未对聚合消费者全流程或失败后的最终一致性作运行验证。

## 关联规则

`MED-009`

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/medicalInsurance/service/ItemMedicalInsuranceSettingApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/multiplecode/MultipleCodeSyncApiImpl.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/ItemMedicalRedisAndEsListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/service/impl/ItemStoreInfoActiveMinApiImpl.java`
- `jzt-item-consumer/src/main/resources/mapper/medicalInsurance/ItemMedicalInsuranceSettingMapper.xml`

## 验证案例

见 verification/lifecycle-cases.md。2026-09-19为当前源码审校，未重跑历史Java测试或连接中间件。
