# 医保黑名单指定记录维护与内存刷新

## 触发条件与入口

指定ids逻辑删除→插入→手工commit→广播；前台启动时加载，运行监听是否启动需另验；消费刷新异常仅日志。

## 核心业务对象

医保类型、baseNo、itemStoreId、medicalId、地区记录集合，以及所需DB/Redis/消息/展示投影。黑名单为独立配置对象，不修改医保配置行。

## 正常处理过程

### MED-008

saveItemMedicalStoreBlackSetting 手工开启本地事务，仅删除请求ids指定记录，再插入提交集合，commit成功后调用Rabbit广播；不是清空全表后替换。deleteBatchIds继承BaseMapper，实体继承BaseDO，其当前本地依赖的isDelete有@TableLogic，因此属于逻辑删除；历史验证矩阵已有同一说明，本轮再次核对依赖字节码和测试定义，没有重跑集成测试。

前台静态final DTO在定义时已new；@PostConstruct执行load，查询DB按largeCategory=2收集storeIds、=1收集storeModelTypes，无数据则各空列表。getMap直接返回；getList仅在ObjectUtil.isEmpty(整个DTO)时调用load，不能宣称内部列表为空就自动重新加载。

广播handler声明autoStartup="false"，收到后调用load，异常被catch并日志返回；是否另有运行方式启动监听器未验证。

## 状态变化与必要结果

分别验证提交的DB行、Rabbit实际投递、各前台实例监听状态与内存列表。数据库提交成功不能替代广播和多实例刷新验证。

## 失败表现

删除/插入/commit在手工事务try内，异常rollback并抛ItemException；广播在提交后的try外，发送失败不会回滚DB。消费刷新异常被吞，不由该handler自动请求重投。

## 重试与补偿

只有具体消费者或任务定义的重试范围成立；消息发送返回和Job成功不替代下游完成。运行环境、消费者启停、Kafka确认、ES最终字段未验证。

## 并发、顺序与幂等

数据库提交后广播可失败且消费刷新异常不抛；源码监听器默认不自动启动，运行启动状态未知。内存为空列表也没有所声称的惰性重载兜底。

## 关联规则

`MED-008`

## 代码证据

- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/application/mq/handler/ItemMedicalStoreBlackSettingToLocalHandler.java`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/medicalInsurance/service/impl/ItemMedicalStoreBlackSettingDubboImpl.java`
- `item2/jzt-item-cc/gradle.properties`
- `item2/jzt-item-cc/jzt-item-infra/build.gradle`
- `item2/jzt-item-cc/jzt-item-infra/src/main/java/com/jzt/zhcai/item/medicalInsurance/entity/ItemMedicalStoreBlackSettingDO.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/common/mq/service/ItemMedicalStoreBlackSettingToLocalService.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/medicalInsurance/service/ItemMedicalStoreBlackSettingApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/test/java/com/jzt/zhcai/item/medicalInsurance/service/ItemMedicalStoreBlackSettingApiImplIntegrationTest.java`

## 验证案例

见 verification/lifecycle-cases.md。2026-09-19为当前源码审校，未重跑历史Java测试或连接中间件。
