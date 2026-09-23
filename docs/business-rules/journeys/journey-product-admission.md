# JOURNEY-01 商品准入与开售阶段导航：三方匹配结果处理

本旅程将可定位的源码连接与跨能力阶段导航放在一起。三方匹配结果处理已有明确调用顺序；后续能力须沿自己的入口和完成条件排查，不能把规则名称相似视为同一状态机。

## 阶段导航与范围

| 阶段 | 规则或生命周期入口 | 本文证据范围 |
|---|---|---|
| 三方去重与匹配 | [三方申码生命周期](../product-admission/lifecycle/third-apply-create.md)、[erpNo 去重](../product-admission/rules/PA-APPLY-004.md)、[匹配状态](../product-admission/rules/PA-APPLY-005.md) | 契约 E01 只确认批次内调用与返回顺序 |
| 特药拦截 | [PA-APPLY-007](../product-admission/rules/PA-APPLY-007.md) | E02 发生在行业库返回结果处理中，不意味着未发起匹配调用 |
| 资质证照 | [资质能力](../qualification-compliance/README.md) | 不推断成所有申码路径的统一前置事务 |
| 数据同步与主数据 | [集成一致性](../integration-consistency/README.md)、[商品主数据](../product-master-data/README.md) | 环境、源记录、DataX 任务和目标表需另查 |
| 商品池与上下架 | [商品池](../product-pool/README.md)、[上下架](../shelf-status/README.md) | 查询归属、可上架判定与上架写入分别核验 |
| 前台呈现 | [前台查询](../front-query-operations/README.md) | 搜索或详情可见性不能由申码方法正常返回推出 |

## 异常与验证边界

`fillThirdItemCreateInfo` 中没有局部 catch 把行业库异常转成已完成结果；正常执行时才继续处理并累加返回。该方法没有本地事务注解，也未承诺在这里保存申码记录。特药命中分支仅证明当前对象的失败状态和后续处理被跳过。

排查先按商品内码、店铺及具体入口找到所属阶段，再检查阶段自身 DB/消息/投影结果。原文的审核 48 小时告警、15 分钟补偿脚本及统一全渠道状态机没有可定位证据，迁移后不再作为操作指引。历史文本保留于 Git 版本历史。

## 编排契约

下列契约是阶段连接的唯一结构化来源；规则事实通过引用读取。`active` 表示当前维护范围；是否已核验与发布仍由连接审校、依赖规则及发布基线共同判定。

```journey
{
  "schema_version": 1,
  "status": "active",
  "reviewer": "待确认",
  "journey_id": "JOURNEY-01",
  "title": "商品准入与开售阶段导航：三方匹配结果处理",
  "owner": "待确认",
  "scope": "当前契约覆盖 CC 三方批量匹配与特药分支；准入后续阶段保留导航，未证明统一首营到开售串行流程。",
  "entry": "fillThirdItemCreateInfo 接收三方商品列表",
  "completion": "本方法返回填充后的 ThirdItemCreateQO 列表；不等于申码持久化、门店商品创建或上架成功。",
  "boundaries": [
    "行业库服务的实际返回、可用性与数据质量未进行运行验证。",
    "资质审批、DataX 同步、门店商品创建、商品池查询、上架和前台检索分别有独立入口；本旅程不建立未经证明的先后依赖。",
    "不提供未经定位的定向补偿脚本或审核超时告警承诺。"
  ],
  "steps": [
    {
      "id": "match",
      "title": "构建并调用行业库匹配"
    },
    {
      "id": "process",
      "title": "处理返回的匹配结果"
    },
    {
      "id": "reject",
      "title": "特药分支写入失败状态并跳过本条后续处理"
    }
  ],
  "edges": [
    {
      "id": "JOURNEY-01-E01",
      "from": "match",
      "to": "process",
      "kind": "sync",
      "condition": "每批最多 50 条；matchingIndustryLibraries 正常返回后",
      "completion": "thirdItemCreateQOListProcessor 处理同批返回结果，完成后加入返回列表。",
      "rules": [
        "product-admission/PA-APPLY-005"
      ],
      "evidence": [
        "item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/third/salesapply/service/ItemSalesApplyToThirdApiImpl.java#ItemSalesApplyToThirdApiImpl#fillThirdItemCreateInfo",
        "item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/third/salesapply/service/ItemSalesApplyToThirdApiImpl.java#ItemSalesApplyToThirdApiImpl#thirdItemCreateQOListProcessor"
      ],
      "exception_boundary": "行业库或处理器异常向外传播；已处理的输入对象可能已变更，不证明整批落库。",
      "compensation_boundary": "本连接无本地恢复入口；外部调用失败原因及重试须单独核验。"
    },
    {
      "id": "JOURNEY-01-E02",
      "from": "process",
      "to": "reject",
      "kind": "sync",
      "condition": "checkIsSpecialControlByApply 返回 true",
      "completion": "将当前 QO 设为 SUBMIT_FALSE，记录特药失败原因与异常条目，continue 跳过后续正常匹配结果处理；不在此边声称 DB 已写入。",
      "rules": [
        "product-admission/PA-APPLY-007"
      ],
      "evidence": [
        "item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/third/salesapply/service/ItemSalesApplyToThirdApiImpl.java#ItemSalesApplyToThirdApiImpl#thirdItemCreateQOListProcessor"
      ],
      "exception_boundary": "特药分支写失败状态并continue；只修改当前QO，不等于数据库已回写。",
      "compensation_boundary": "正常匹配结果被跳过；本连接未定义自动补偿或人工放行接口。"
    }
  ]
}
```

## 连接图

箭头只表示契约列明的条件连接；各独立入口之间没有隐含先后。

```mermaid
flowchart TD
  match["构建并调用行业库匹配"]
  process["处理返回的匹配结果"]
  reject["特药分支写入失败状态并跳过本条后续处理"]
  match -->|"JOURNEY-01-E01 · sync · 每批最多 50 条；matchingIndustryLibraries 正常返回后"| process
  process -->|"JOURNEY-01-E02 · sync · checkIsSpecialControlByApply 返回 true"| reject
```
