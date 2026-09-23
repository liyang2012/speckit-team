# 医保缓存、区域投影与展示

## 触发条件与入口

缓存消息：按首条type与消息内容覆盖缓存；区域消息：查当前DB区域→构造Kafka更新；前台按缓存3/2/1选取首个匹配。两个定时入口的覆盖范围与失败返回分开验收。

## 核心业务对象

医保类型、baseNo、itemStoreId、medicalId、地区记录集合，以及所需DB/Redis/消息/展示投影。黑名单为独立配置对象，不修改医保配置行。

## 正常处理过程

### MED-005

缓存前缀为 cache:MEDICAL_INSURANCE_SETTING_CACHE:<type>:<baseNo或itemStoreId>。CC setMedicalInsuranceCache 根据页面提交列表写缓存；type3外层有商品ID时del+set该列表（空列表也可写[]），外层无ID时按子项商品ID分组；其他type空列表只del，非空del+set。

ItemMedicalRedisAndEsListener 按消息首条type选择整个批次维度，按商品ID或baseNo分组，然后每key del+set消息中的该组JSON；不会为缓存再查完整DB。普通导入发送输入列表，V2/覆盖导入重查完整商品type数据，时间补发发送筛选后的分页记录，不能假设所有生产者都提供完整组。

setMedicalInsuranceCaches(Integer) 当前为空实现；全量init只补区域ES，时间补发可触发缓存消费者但仍有组完整性前提。前台按缓存读取，没有本方法内DB兜底。

### MED-006

ItemMedicalAreaListener 按type和商品ID/baseNo查询未删除医保记录，Mapper GROUP_CONCAT合并effective_region；再查询未删除受影响门店商品。type1/2/3分别设置yibaoBaseArea/yibaoStoreBaseArea/yibaoItemArea，分号替换逗号；没有对应配置时设置字符串“null”，不是JSON null。构造esAction=update、esId为商品ID、esIndex取es.itemStoreSearch.index后调用KafkaTopic.JZZC_ITEM_YIBAO。

KafkaTemplate.send未等待返回Future或检查异步确认；本地调用完成不证明Kafka持久化或下游ES更新。缓存消费者在写Redis前逐条发区域事件两轮，共2N次，不仅type3如此。空白消息直接返回；JSON空数组在get(0)抛异常。

两个Rocket消费者仅在异常且reconsumeTimes==16时记录告警并不再抛出，其余计数抛RuntimeException；不是以>=16判断，也不能凭代码保证中间件恰好投递16次。

### MED-007

fillMedicalInsurancePrice 为每个商品按3→2→1顺序读取缓存，命中黑名单时只读取type3。每类按列表顺序寻找effectiveRegion分号拆分后精确包含province或city的记录；不是startsWith。一旦该商品已有命中就跳过低优先级缓存，因此取首个匹配，不能称为叠加多个价格。

命中后设置isMedicalInsurance=true、medicalPayprice、分类及中文分类；配置type1展示medicalInsuranceType=1/国家医保，配置2或3展示2/医保。未命中不会在这个方法重置false或清空传入DTO旧值。

checkMedicalBlack先处理空storeId和缓存对象；店铺类型列表非空时，businessModel空按1，3匹配类型3、1/2匹配类型1，或storeIds包含当前店铺即黑名单。只跳过平台/国家缓存，不删除DB或type3。

### MED-010

initMedicalInsuranceCacheJobHandler 调用initMedicalInsuranceCache：查询is_delete=0的记录数，每页1000按medical_id读取，逐条sendMq发medical_area_to_es。名字含“缓存”但不写Redis、不调用缓存消息消费者；只能作为区域ES重新通知入口。单条异常继续，方法外层也catch日志不抛，因此内部查询或发送失败后Job仍可能handleSuccess。

batchSendMedicalInsuranceByTimeJobHandler 的另一路按可选type、update_time起止日和is_delete=0筛选，以medical_id排序每页500，把非空页JSON发medical_info_to_redis_and_es。参数JSON解析失败只warn，保留未赋值条件继续，可能扩大到全部类型/时间。主查询/发送异常包装RuntimeException，Job记录失败并再抛；没有续传检查点。

每页是符合筛选条件的记录集合，未按缓存身份补齐；未限定type可能同页多类型，而消费者只用首条type。重跑可以重复覆盖，不能无条件称为安全完整的缓存修复。

## 状态变化与必要结果

要声明缓存与DB一致，必须验证消息中每个身份的记录集合完整，及各批次顺序和类型；只看到写key成功不足以证明一致。

静态核验到字段组装和Kafka发送调用；Kafka确认、下游ES内容及字符串null的查询兼容须另取运行证据。

验收应检查优先级、精确地区匹配和输入DTO初始值；黑名单过滤是展示读取条件，不是医保配置删除或医保结算判定。

全量任务观察区域消息和最终ES；时间任务同时核验每个缓存key集合完整、单批type一致及Redis/ES结果。Job成功只代表对应异常边界下返回。

## 失败表现

pipeline不是DB/Redis/MQ分布式事务。消费者先两轮区域消息后缓存，缓存成功后活动品同步异常仅warn；Redis阶段异常进入消费者重试边界。

区域处理失败可触发上述重投；早期已发送Kafka/区域事件无法被消费异常撤销。重复消息和顺序对真实ES投影的影响未验证。

只读缓存并修改传入DTO，无数据库事务。方法catch整个过程后只记录日志，发生异常可保留原值或部分已填值；无本方法内DB回退或自动重试。

无统一事务或全量一致快照。init异常吞掉；时间任务非参数解析的失败外抛，先前页已发送不能撤销。清空/删除记录不在is_delete=0扫描内，不能由重扫承诺清理所有旧key。

## 重试与补偿

只有具体消费者或任务定义的重试范围成立；消息发送返回和Job成功不替代下游完成。运行环境、消费者启停、Kafka确认、ES最终字段未验证。

## 并发、顺序与幂等

时间筛选或500行分页可把同一身份的记录分开，消费者用局部组覆盖完整缓存；普通输入列表也须核对是否完整。重发相同部分批次不会补回缺失记录。

缓存消费者未校验非空数组和全批类型一致：[]直接异常，混合类型会用首条type错误组织后续记录和区域事件；重复区域发送增加重复投递。

未命中/缓存异常不会清空旧展示字段；需要调用方保证DTO初值并结合实际请求核验，不能把未命中推断为false。

init可吞内部失败并让Job成功；时间参数错误不拒绝且可能扩大范围，分页/混合类型会触发MED-005/006的缓存覆盖问题。运行补偿必须先核对范围和完整组。

## 关联规则

`MED-005`, `MED-006`, `MED-007`, `MED-010`

## 代码证据

- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/medicalInsurance/service/impl/ItemMedicalStoreBlackSettingDubboImpl.java`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/store/service/impl/ItemStoreInfoMergeServerImpl.java`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/medicalInsurance/ItemMedicalInsuranceSettingMapper.xml`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/common/xxljob/handler/XxlJobHandler.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/medicalInsurance/service/ItemMedicalInsuranceSettingApiImpl.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/ItemMedicalAreaListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/ItemMedicalRedisAndEsListener.java`
- `jzt-item-consumer/src/main/resources/mapper/medicalInsurance/ItemMedicalInsuranceSettingMapper.xml`

## 验证案例

见 verification/lifecycle-cases.md。2026-09-19为当前源码审校，未重跑历史Java测试或连接中间件。
