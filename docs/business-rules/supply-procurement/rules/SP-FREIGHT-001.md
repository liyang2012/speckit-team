# SP-FREIGHT-001 运费维度、阶梯计算与前台内存刷新

## 状态

有效（具名源码范围）。最后核验2026-09-19；运行交付未验证。

## 规则

strategyType=1店铺/2商品，与shopType=1自定义商品/2冷藏/3大件/4全部商品是不同字段。实体注释中的shopType=5为保留，不是已启用的第五分支。FreightPayWayEnum的1每天首笔、2每笔是收费方式定义，本卡不据枚举证明所有订单实际计费调用。

CC queryFreight4ShoppingMall具名算法先按店铺/策略聚合数量和金额；包邮需区域匹配且总金额>=minCost、总数量>=minNum同时满足。否则选择区域定价：数量<=firstNum取firstCost；超过时取firstCost+ceil((数量-firstNum)/continueNum)*continueCost。不是固定“首件+(数量-1)*续件”；费用<=0也标FREE。其他前台V2算法未自动继承本结论。

CC新增/修改/删除策略后调用Rabbit fanout生产者，载荷为storeId。前台ItemStoreFreightStrateryToRedisFanoutHandler虽名字含Redis，实际调用syncItemStoreFreightStrateryToMemory，将DB查询结果放进进程静态ConcurrentMap，Redis写/删代码已注释。无策略也写空列表。ReadyEventListener先初始化内存再启动autoStartup=false的监听器；已有缓存无此处自动TTL。init及job可重新广播，job默认20分钟变更窗口是update_time筛选，不是每20分钟运行保证。

## 适用范围

CC三种CRUD、queryFreight4ShoppingMall及一个fanout→前台内存刷新连接；未验证Rabbit投递、所有实例启动状态或前台V2最终运费。

## 必要结果

写策略/关联后广播storeId；消费者再查DB替换本进程缓存。启动先初始化后启动监听；修改中的多次删除/插入发生在发送之前。

本地写入、消息发送、任务返回及外围投影分别取证；此卡不以正常返回替代业务完成。

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/freight/service/ItemStoreFreightStrategyApiImpl.java`
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/config/enums/FreightPayWayEnum.java`
- `item2/jzt-item-cc/jzt-item-infra/src/main/java/com/jzt/zhcai/item/freight/entity/ItemStoreFreightStrategyDO.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/common/mq/service/ItemStoreFreightStrateryToRedisFanoutService.java`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/application/mq/handler/ItemStoreFreightStrateryToRedisFanoutHandler.java`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/freight/service/impl/ItemStoreFreightStrategyServiceImpl.java`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/application/listener/ReadyEventListener.java`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/freight/ItemStoreFreightStrategyMapper.xml`

## 验证案例

见[生命周期验证矩阵](../verification/lifecycle-cases.md)。本轮为源码审校，未执行矩阵业务测试。

## 异常与补偿

add的@Transactional已注释，modify/delete无该注解，多表替换和广播不构成整体事务；batchReplace另有事务不能推广至所有直接CRUD入口。

生产发送异常可向外传播；前台handler catch仅记录并正常返回，不能承诺失败自动重试。启动初始化失败可使后续监听启动未执行；init/job是可定位重刷入口，实际调度与恢复结果未验证。

## 当前代码风险

生产发送异常可向外传播；前台handler catch仅记录并正常返回，不能承诺失败自动重试。启动初始化失败可使后续监听启动未执行；init/job是可定位重刷入口，实际调度与恢复结果未验证。

## 来源与冲突

当前源码优先；旧卡的全局顺序/事务/交付推论已纠正，旧审校历史和原声明证据保留。业务人员口径与运行证据未提供。

## 维护信息

- 最后核验：2026-09-19
- 关联规则：见生命周期页
- 关联需求：无
