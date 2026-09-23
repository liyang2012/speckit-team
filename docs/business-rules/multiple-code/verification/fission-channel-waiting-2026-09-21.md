# type2 裂变品渠道待上架修复

用户确认修复创建时的渠道状态：仅 isDuplicate=2 的目标商品，全部复制渠道统一 WAIT_PUT_ON=1，渠道 stopReason=0、stopReasonText为空串；旧活动品保持原逻辑。

## 实现与范围

Consumer `ItemStoreInfoActiveMinApiImpl#createDBItemStoreChannelStatusAndStopSaleLog` 在每个目标商品复制渠道前读取该目标主表类型，再重置 type2 渠道；每个目标增加一次主键读取，不是每条渠道一次。方法签名、Handler顺序、事务位置、MQ合同均不变。目标主表来自事务链前置主表Handler；无原渠道仍直接返回，目标主表未找到时保留历史复制路径。本次不补建缺失渠道，不操作存量数据。

共享方法直接影响 MC-SHELF-001；其余引用同一MinApi文件的规则按局部diff复核，未变方法的既有结论继续有效。主表初始历史原因与创建ES字段移除没有在此次修改；DataX监听渠道表→Web/CC汇总主表→主表变化发Kafka更新ES的运行结果未验证。CONF-002仅完成渠道部分，CONF-003未修改。

## 验证

- 修复前，已有 `ProductFissionCreationProjectionTest.clonedChannelsStartWaitingOnlyForFission` 运行失败：预期待上架1、实际3。
- 修复后，上述1项及新增 `ItemStoreInfoActiveChannelCreationTest` 的5项全部通过，共6项、0失败。
- 新测试真实运行Handler、MinApi及生成的MapStruct转换器，Mapper使用mock；验证type1/type2混合目标、多渠道、原品对象不变、缺省旧类型、原品无渠道、空目标、插入条数不符向Handler传播失败。
- 常规Gradle测试源集编译被既有 `TopRecommendProjectRuleRuntimeRefreshRocketServiceTest:104` 构造器不匹配阻断，已保留该失败。本轮使用临时init脚本只编译本次相关测试，不修改build.gradle、依赖、其他测试，不声明全量测试通过。
- Consumer主代码编译成功。没有启动Spring、连接DB/Redis/ES/MQ或执行DataX；真实事务回滚、消息时序及最终ES状态未验。

在 `jzt-item-consumer` 目录执行：

```bash
JAVA_HOME=/Library/Java/JavaVirtualMachines/jdk-11.jdk/Contents/Home /Users/liyang/dev/gradle/gradle-6.7/bin/gradle --offline --include-build ../item2/jzt-item-cc -I ../docs/business-rules/multiple-code/verification/evidence/fission-channel-waiting-2026-09-21/isolated-tests.gradle test --tests 'com.jzt.zhcai.item.batch.multiplecode.ProductFissionCreationProjectionTest.clonedChannelsStartWaitingOnlyForFission' --tests 'com.jzt.zhcai.item.batch.multiplecode.service.impl.ItemStoreInfoActiveChannelCreationTest'
```

JUnit结果与init脚本见 [evidence](evidence/fission-channel-waiting-2026-09-21/)。历史投影测试类的ES方法不在本次执行范围；其目标状态与当前源码的差异仍按CONF-002保留。
