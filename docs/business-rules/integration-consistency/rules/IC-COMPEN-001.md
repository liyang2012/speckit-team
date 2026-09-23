# IC-COMPEN-001 XXL-Job 修复任务适配与定时缓存刷新边界

## 状态

有效（当前源码/配置范围）。最后核验：2026-09-20（任务适配方法与参数类型局部复核，其余未变化源码结论沿用2026-09-19审校）。运行行为未验证。

## 规则

本卡提供 XXL-Job 补偿修复任务与定时缓存刷新的具名源码入口导航，不是全部任务清单。任务声明、处理类型、实际调度与补偿完成分别验证。

Consumer XxlJobHandler.itemCommonJobHandler读取非空参数、解析为ItemStoreInfoJobReq后调用itemCommonJobApi.exeItemCommonJob；空参数或解析结果为空也可能走handleSuccess。ItemCommonJobHandleTypeEnum是任务类型导航，包含22个枚举项；其中8为上下架一致性检查、9为增量检查、10为修复，不能合并成type=8自动修复。

CC initMedicalInsuranceCacheJobHandler尝试调用医保缓存初始化，正常报告成功，catch报告失败。CommonMemoryCacheApiImpl.jobTaxClassifyMemoryList声明cron=0 0 0/24 * * ?，仅在初始化latch已完成后清空税务分类内存并重新调用远端加载。这些入口能定位补偿/刷新候选，不能证明每类MQ丢失都有对应修复、分页统一20000页或线上调度已经启用。

## 适用范围

只核验具名XXL适配方法、枚举定义及一个@Scheduled样例；其余任务名称保留为导航，不自动承诺投影重建效果。

## 必要结果

按本卡入口、条件、顺序与异常路径处理；声明发送、配置、任务入口与外围交付分别验证。

## 代码证据

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/xxljob/handle/XxlJobHandler.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/store/enums/ItemCommonJobHandleTypeEnum.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/common/xxljob/handler/XxlJobHandler.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/commonCache/service/CommonMemoryCacheApiImpl.java`

## 验证案例

见 [生命周期验证矩阵](../verification/lifecycle-cases.md)。本轮源码/配置审校，未执行业务测试或中间件操作。

## 异常与补偿

XXL异常报告失败不等于自动重试，空参数报告成功不等于修复；税务刷新失败可能留下空缓存，实际调度、失败告警和恢复需运行核验。

## 当前代码风险

XXL异常报告失败不等于自动重试，空参数报告成功不等于修复；税务刷新失败可能留下空缓存，实际调度、失败告警和恢复需运行核验。

## 来源与冲突

GitNexus导航与当前源码/配置；历史全局一致性与运行承诺已纠正。保留原证据和审校历史，未提供外围运行/业务人员口径。

## 维护信息

- 最后核验：2026-09-20（局部复核范围见状态）
- 关联规则：无
- 关联需求：无
