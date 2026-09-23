# 聚合扩展补建空 QO 修复

用户在渠道初始化修复后授权修复第二项。影响规则为 MC-SYNC-001。

## 当前实现

`ItemStoreCreateApiImpl#aggMultiPleCodeHandle` 保持反射传 null 创建QO。`ItemStoreInfoActiveMinApiImpl#createOrUpdateDbItemStoreInfoExt` 对已有扩展仍保留其类型、活动ID和出入库机构；对缺失扩展分两条路径：

- 创建QO非空：归一创建类型一次，沿用QO的 isDuplicate、activeId、ioId、ioName。
- 创建QO为空（原品聚合）：按每个缺失扩展的目标商品ID查询主表，使用目标的 isDuplicate、activeId、ioId、ioName，其他属性复制原品扩展。目标主表不存在时抛ItemException，不用原品身份伪造扩展。

没有修改聚合types、价格规则过滤、MQ重试或事务边界。本方法仍非整体事务；数据库异常/目标缺失仍可能出现在其他行已更新之后，异常仍交由既有消息重试路径处理。真实运行验收与自动补偿成功不由单测证明。

## 测试结果

修复前新增6项测试中3项失败，真实反射聚合及混合已有/缺失扩展均复现NullPointerException。修复后6项全部通过：

1. 真实聚合入口以null QO补建type1/type2扩展，逐目标保留身份与机构，并继续执行下一项真实主表投影。
2. 已有扩展保留其身份，缺失扩展按目标主表补建。
3. 非空type2创建QO行为保持。
4. 旧创建QO缺省类型仍归一1。
5. 目标主表缺失时明确ItemException且不插入伪造记录。
6. 原品无扩展时保持无操作成功。

最终两项修复联合运行12项：渠道原有回归1项、新增渠道5项、扩展6项；0失败、0错误。被测Handler/聚合调度/MinApi/MapStruct转换器真实执行，Mapper及扩展服务mock，未访问真实中间件。

常规测试源集仍受既有首推测试构造器编译错误阻断，详情见[渠道修复记录](fission-channel-waiting-2026-09-21.md)。本轮用临时init限定测试源码，不改构建依赖、不删除或削弱既有测试；不声明整个模块测试通过。

Consumer目录执行：

```bash
JAVA_HOME=/Library/Java/JavaVirtualMachines/jdk-11.jdk/Contents/Home /Users/liyang/dev/gradle/gradle-6.7/bin/gradle --offline --include-build ../item2/jzt-item-cc -I ../docs/business-rules/multiple-code/verification/evidence/fission-extension-null-qo-2026-09-21/isolated-tests.gradle test --tests 'com.jzt.zhcai.item.batch.multiplecode.ProductFissionCreationProjectionTest.clonedChannelsStartWaitingOnlyForFission' --tests 'com.jzt.zhcai.item.batch.multiplecode.service.impl.ItemStoreInfoActiveChannelCreationTest' --tests 'com.jzt.zhcai.item.batch.multiplecode.service.impl.ItemStoreInfoActiveExtensionSyncTest'
```

JUnit XML与init脚本见[evidence](evidence/fission-extension-null-qo-2026-09-21/)。代码尚未部署，不处理历史缺失记录；后续聚合或按既有补偿入口重放才能触发补建。
