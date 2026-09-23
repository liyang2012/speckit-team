# JOURNEY-03 商品可售状态装配与下单前边界

商品查询结果中的“可售”与订单最终提交有各自入口。本旅程保留前台排查需要的阶段导航，并把已经定位的状态装配连接单独登记，避免把不同能力的规则拼成未经证明的统一六道漏斗。

## 阶段导航

| 阶段 | 规则入口 | 边界 |
|---|---|---|
| 详情聚合与加载 | [FQ-DETAIL-001](../front-query-operations/rules/FQ-DETAIL-001.md) | 并行聚合和错误传播以详情实现为准，不代表订单提交 |
| 客户/商品资质、黑名单、特药 | [资质](../qualification-compliance/README.md)、[风控](../risk-control/README.md) | 不由规则目录顺序推导运行顺序 |
| 商品可售状态与普通限销 | [SR-LIMIT-001](../sales-restriction/rules/SR-LIMIT-001.md)、[集团内码](../sales-restriction/rules/SR-LIMIT-004.md)、[渠道](../sales-restriction/rules/SR-LIMIT-005.md) | E01–E03 逐条确认实际前置状态、短路及无客户返回路径 |
| 活动品客户类型禁销配置 | [SR-LIMIT-006](../sales-restriction/rules/SR-LIMIT-006.md) | SR-LIMIT-006描述配置及投影；E04独立核验已装配活动限制字段的调用条件，不宣称已证明两入口投影闭环 |
| 起订步长与额度 | [PR-STEP-001](../purchase-restriction/rules/PR-STEP-001.md)、[PR-QUOTA-001](../purchase-restriction/rules/PR-QUOTA-001.md) | 查询额度不证明订单已消费或锁定额度 |
| 库存与订单边界 | [库存能力](../inventory/README.md) | AMS 同步锁与展示库存不等同订单扣减锁；订单侧需额外证据 |

## 判定顺序与异常边界

普通限销白名单只影响 `checkLimitSale` 内的禁销、专销分支。`initItemInfo` 更早的商圈、集团内码、好药师等检查已经改变状态时，不会被该白名单推翻。普通限销之后还可能执行活动品限制。

`checkLimitSale` 接收已装配 DTO，本身不发起 ES 查询，也没有统一“异常放行”的 catch。加载数据、资格过滤和订单扣减属于其他实现，不能从这一方法推导其异常策略。

旧文档中的 PR-LIMIT-001/002 不存在，现按真实的步长与额度卡导航；原先未定位的订单校验服务、全局六门禁、Lua 原子扣减和固定 30 分钟释放不再作为事实。历史文本保留于 Git。

## 编排契约

下列契约是阶段连接的唯一结构化来源；规则事实通过引用读取。`active` 表示当前维护范围；是否已核验与发布仍由连接审校、依赖规则及发布基线共同判定。

```journey
{
  "schema_version": 1,
  "status": "active",
  "reviewer": "待确认",
  "journey_id": "JOURNEY-03",
  "title": "商品可售状态装配与下单前边界",
  "owner": "待确认",
  "scope": "CC ItemLimitSaleEsHandler 的 DTO 状态装配与普通限销调用顺序；订单服务的库存预占及最终提交不在当前证据范围。",
  "entry": "ItemLimitSaleEsHandler.initItemInfo",
  "completion": "返回装配后的 ItemStoreInfoDto；effectiveStatus、isOffSale 等字段表达当前商品查询结果，不能等同订单创建成功。",
  "boundaries": [
    "详情、列表、订单提交不是已证明同一套六道串行门禁；渠道和入口必须分别核验。",
    "证照、黑名单、特药、额度和库存的其他入口见相关能力；未把它们接成此方法实际调用链。",
    "未验证订单服务的 Redis/Lua 预占、订单令牌、30 分钟释放及业务运行结果。"
  ],
  "steps": [
    {
      "id": "base",
      "title": "转换 DTO 并处理既有可售条件"
    },
    {
      "id": "area",
      "title": "商品商圈与自营限定检查"
    },
    {
      "id": "ordinary",
      "title": "普通限销判定"
    },
    {
      "id": "white",
      "title": "普通限销返回（含无客户直接返回）"
    },
    {
      "id": "return",
      "title": "保留各门禁状态并返回 DTO"
    }
  ],
  "edges": [
    {
      "id": "JOURNEY-03-E01",
      "from": "base",
      "to": "area",
      "kind": "sync",
      "condition": "转换结果及 saleType 有效；证照、上下架、出入库机构和售卖时间处理后 effectiveStatus 仍为 1",
      "completion": "先 checkItemAreaTo；仅自营且状态仍为 1 才依次 checkLimitBloc、checkLimitHys。",
      "rules": [
        "sales-restriction/SR-LIMIT-001",
        "sales-restriction/SR-LIMIT-004"
      ],
      "evidence": [
        "item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/limitSale/service/ItemLimitSaleEsHandler.java#ItemLimitSaleEsHandler#initItemInfo"
      ],
      "exception_boundary": "转换返回空或前序状态变化会提前返回；当前方法无异常放行的总catch。",
      "compensation_boundary": "DTO状态装配无业务写补偿；外部加载或调用失败由各自入口核验。"
    },
    {
      "id": "JOURNEY-03-E02",
      "from": "area",
      "to": "ordinary",
      "kind": "sync",
      "condition": "前序检查后 effectiveStatus 仍为 1",
      "completion": "调用 checkLimitSale；前序已被阻断的商品不会因普通白名单而进入或解除前序限制。",
      "rules": [
        "sales-restriction/SR-LIMIT-001"
      ],
      "evidence": [
        "item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/limitSale/service/ItemLimitSaleEsHandler.java#ItemLimitSaleEsHandler#initItemInfo",
        "item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/limitSale/service/ItemLimitSaleEsHandler.java#ItemLimitSaleEsHandler#checkLimitSale"
      ],
      "exception_boundary": "状态非1不进入普通限销；异常不在此统一转允许购买。",
      "compensation_boundary": "普通白名单不能恢复此前被阻断状态；本连接不声明补偿操作。"
    },
    {
      "id": "JOURNEY-03-E03",
      "from": "ordinary",
      "to": "white",
      "kind": "sync",
      "condition": "进入 checkLimitSale；客户信息空直接返回，否则按 saleType 选择对应渠道字段",
      "completion": "客户非空时先匹配普通白名单，未命中再检查禁销，仍未命中才检查专销；完成或无客户返回后继续外层方法。",
      "rules": [
        "sales-restriction/SR-LIMIT-001",
        "sales-restriction/SR-LIMIT-005"
      ],
      "evidence": [
        "item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/limitSale/service/ItemLimitSaleEsHandler.java#ItemLimitSaleEsHandler#checkLimitSale"
      ],
      "exception_boundary": "客户信息空直接返回；白名单/禁销命中控制后续分支，渠道配置需单独确认。",
      "compensation_boundary": "仅修改装配对象，本连接无订单写入或自动补偿。"
    },
    {
      "id": "JOURNEY-03-E04",
      "from": "white",
      "to": "return",
      "kind": "sync",
      "condition": "普通限销返回后继续 initItemInfo",
      "completion": "仅 effectiveStatus 仍为 1 且为活动品才 checkLimitMarket，随后返回 DTO；不在该方法执行订单库存扣减。",
      "rules": [
        "sales-restriction/SR-LIMIT-006"
      ],
      "evidence": [
        "item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/limitSale/service/ItemLimitSaleEsHandler.java#ItemLimitSaleEsHandler#initItemInfo",
        "item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/limitSale/service/ItemLimitSaleEsHandler.java#ItemLimitSaleEsHandler#checkLimitMarket"
      ],
      "exception_boundary": "状态已变或不是活动品跳过活动限制；返回DTO不证明订单侧提交或预占。",
      "compensation_boundary": "无库存扣减、超时释放或订单补偿入口声明。"
    }
  ]
}
```

## 连接图

箭头只表示契约列明的条件连接；各独立入口之间没有隐含先后。

```mermaid
flowchart TD
  base["转换 DTO 并处理既有可售条件"]
  area["商品商圈与自营限定检查"]
  ordinary["普通限销判定"]
  white["普通限销返回（含无客户直接返回）"]
  return["保留各门禁状态并返回 DTO"]
  base -->|"JOURNEY-03-E01 · sync · 转换结果及 saleType 有效；证照、上下架、出入库机构和售卖时间处理后 effectiveStatus 仍为 1"| area
  area -->|"JOURNEY-03-E02 · sync · 前序检查后 effectiveStatus 仍为 1"| ordinary
  ordinary -->|"JOURNEY-03-E03 · sync · 进入 checkLimitSale；客户信息空直接返回，否则按 saleType 选择对应渠道字段"| white
  white -->|"JOURNEY-03-E04 · sync · 普通限销返回后继续 initItemInfo"| return
```
