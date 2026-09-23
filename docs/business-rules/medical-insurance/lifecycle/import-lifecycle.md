# 医保导入、差量保存与删除

## 触发条件与入口

Excel导入、页面差量编辑和删除是独立入口；导入校验后写DB，普通批量发输入列表，V2/覆盖导入发重查列表；差量在多次DB写后发区域MQ再写缓存。

## 核心业务对象

医保类型、baseNo、itemStoreId、medicalId、地区记录集合，以及所需DB/Redis/消息/展示投影。黑名单为独立配置对象，不修改医保配置行。

## 正常处理过程

### MED-001

枚举 1=国家医保、2=平台地方医保、3=店铺地方医保；4 是删除平台地方和店铺地方医保的组合请求值。缓存 type=3 按 itemStoreId，其余分支按 baseNo；区域消费者正常 type=1/2/3 分别写 yibaoBaseArea/yibaoStoreBaseArea/yibaoItemArea。

这些是正常请求约定，不能视为所有入口强制枚举校验。页面 saveOrupdateMedicalInsurance 只检查外层 type 非空；两个 QO 无取值范围校验注解。直接输入其他非空值可能进入保存及“非3按baseNo”缓存分支，不能承诺都会拒绝。type=4 删除 SQL 按 baseNo 同时逻辑删除2/3；不应据枚举推断其他查询中4的含义相同。

### MED-002

Excel 导入入口限制最多1000行，空地区补 Controller 固定省份编码列表。checkData 要求基本码存在；checkStoreData 支持显式商品ID或 ERP编码+出入库机构定位，显式ID分支才检查 isDuplicate==1 并拒绝拼团商品。

医保价和医保分类均可空；非空价格先匹配1～7位整数、可选1～2位小数，再检查非零和源码常量0.01～99999999.99，因此99999999.99虽等于比较上限却因8位整数被正则拒绝，常规可表示最大值9999999.99。非空分类须为“甲类/乙类”；有效地区须属于地区清单。lowerLimit/upperLimit/effectiveRegion 是 final 字段，不是运行配置中心参数。

页面 saveOrupdateMedicalInsurance 不调用这两个导入校验函数：检查外层列表、type非空，回填子项身份/type和默认地区，再做提交区域自身重复检查；不会复用上述价格、分类、存在性校验。@Validated 的两个 QO 没有这些约束注解，不能用注解名称补全业务门禁。

### MED-003

导入 checkData 对国家医保同baseNo在列表/已有数据重复直接拒绝；地方医保按两方向 startsWith 或相等检测区域交叉。店铺导入按商品ID检查区域交叉。页面编辑只检查当前提交组内区域交叉，不能把导入国家医保单行限制或查库去重概括为数据库约束。

店铺覆盖导入 saveBatchMedicalInsuranceWithOverride 先按商品ID集合和type查现有记录，再按 itemStoreId+type 分组，以分号拆分的新旧地区双向前缀比较；交叉则收集旧medicalId去重物理DELETE，然后插入整批新记录。插入成功后重新查询这些商品/type的当前完整记录发送 medical_info_to_redis_and_es。不会只发送新插入子集。

### MED-004

差量保存先按外层type/身份查现有记录：提交有medicalId的更新、无ID的插入，现有而未提交的ID删除；执行顺序是批量插入→批量更新→removeByIds→区域MQ→setMedicalInsuranceCache。空外层列表在CC直接返回null。removeByIds依赖BaseDO的@TableLogic逻辑删除，不能与覆盖导入的显式物理DELETE混用。

删除 batchDeleteByItem 明确UPDATE is_delete=1。type=4先查受影响店铺ID，再用一条SQL按baseNo删除2/3，删除type2基本码缓存及所查type3商品缓存，分别发送2/3区域消息；type=3另直接发活动品同步。删除影响行数不大于0返回失败。

普通 saveBatchMedicalInsurance 插入成功后发送输入列表；V2先收集商品ID和首个非空type，插入成功后重查商品/type当前记录发送。两种消息完整性不能互相替代。

## 状态变化与必要结果

分别核对类型、身份维度、DB 行和对应投影；配置类型与前台展示类型不同，前台国家显示1，地方两类统一显示2（见 MED-007）。

导入和页面编辑分别验收；空价格/分类不因这两项失败，其他身份及地区条件仍需成立。

成功时交叉旧记录删除、新记录写入；不交叉记录保留并进入重查消息。须单独验证投影，不由保存成功推断Redis/ES完成。

按具体阶段检查新增/更新/逻辑删除、Redis、区域消息与活动品通知；部分阶段失败不代表前面已写结果不存在。

## 失败表现

枚举类不提供请求校验或事务。保存/删除与异步投影不是跨系统原子操作；非法类型没有本轮确认的自动修复机制。

校验先于相应导入写库，页面防重锁在参数检查前。SYS 共用锁，SALE 按storeId，5秒 setIfAbsent失败返回业务失败；Redis异常默认返回true继续，不排队、不保证无重复；其他客户端类型不进入这两锁分支。

方法没有整体事务注解，删除、插入、消息发送按顺序执行。异常被捕获并返回失败；插入失败不会由本方法回滚先前物理删除。空输入失败；空区域列表compareAreaNew返回false。

差量保存和删除没有该类/方法整体事务。DB写入后MQ失败可阻断缓存；缓存异常不能回滚前面DB。删除的活动品调用在局部catch之外，异常可向外抛；null删除请求在if块外取type会NPE。

## 重试与补偿

只有具体消费者或任务定义的重试范围成立；消息发送返回和Job成功不替代下游完成。运行环境、消费者启停、Kafka确认、ES最终字段未验证。

## 并发、顺序与幂等

页面类型只判非空，未限定1/2/3，异常类型可落入非3通用分支；真实数据库约束与现存异常数据本轮未查验。

页面与导入校验不一致，5秒锁异常放行且不构成完整写入唯一性保证；需按真实入口评估不合规输入和重复写入，不能从导入测试推断页面校验。

覆盖导入先物理删除后插入，没有该入口整体事务；插入或消息阶段失败可留下已删除/已写入的部分结果，需要基于实际数据恢复。

差量多次写库与后续通知没有整体原子性；页面防重锁也不能替代事务，失败时必须按已执行阶段核对DB与投影。

## 关联规则

`MED-001`, `MED-002`, `MED-003`, `MED-004`

## 代码证据

- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/medicalInsurance/Enum/MedicalInsuranceTypeEnum.java`
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/medicalInsurance/qo/ItemMedicalInsuranceSettingQO.java`
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/medicalInsurance/qo/SaveOrUpdateMedicalInsuranceQO.java`
- `item2/jzt-item-cc/jzt-item-infra/src/main/java/com/jzt/zhcai/item/medicalInsurance/entity/ItemMedicalInsuranceSettingDO.java`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/medicalInsurance/ItemMedicalInsuranceSettingMapper.xml`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/medicalInsurance/service/ItemMedicalInsuranceSettingApiImpl.java`
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/medicalInsurance/controller/ItemMedicalInsuranceSettingController.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/ItemMedicalAreaListener.java`

## 验证案例

见 verification/lifecycle-cases.md。2026-09-19为当前源码审校，未重跑历史Java测试或连接中间件。
