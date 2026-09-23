# JOURNEY-02 价格与库存变更分支及投影边界

库存和价格变更可以影响同一个商品，但当前证据不支持把它们编成“同一条消息 → 同一个锁 → 统一递增版本 → 统一 ES8 投影”的固定链路。下面保留两条分支的阶段连接与后续导航。

## 阶段导航

| 分支 | 可维护入口 | 核验点 |
|---|---|---|
| AMS 多仓及默认仓写入 | [INV-STOCK-001](../inventory/rules/INV-STOCK-001.md) | 库存 E01/E02 的先后、两个锁、版本比较与旧库同步条件 |
| 展示库存 | [INV-STOCK-002](../inventory/rules/INV-STOCK-002.md) | 库存展示格式不等于订单预占扣减或防超卖 |
| 成本变动下架 | [PRICE-011](../price/rules/PRICE-011.md) | 价格 E03/E04 的比较结果、B2B 下架与通知条件 |
| 下架写入与投影 | [上下架](../shelf-status/README.md)、[集成一致性](../integration-consistency/README.md) | 继续按实际入口核查 DB、MQ、Redis、ES；不承诺毫秒级一致 |

## 异常与补偿边界

库存两段锁都使用 `tryLock(10, 5, TimeUnit.SECONDS)`。catch 会记录错误和指标，外层仍可能返回成功；未获锁也不等于此方法已自动重试。多仓 `amsStorage` 注册事务提交后发送库存事件，默认仓方法中的同类发送块目前为注释。事务代理、发送及消费结果要另行核验。

价格消费者正常路径先下架调用再通知；捕获异常后按实际消费次数判断是否重新抛出，异常重消费次数恰为 5 时只走日志处理（判断为 ==，并非 >=）。不能把这一消息处理上限扩展成库存锁的补偿策略。核查通知还要看采购 ID 与 HR 员工 ID 是否存在。

原文将物理库存减安全数公式、统一版本比较、5 次锁重试、死信告警和最终投影组合成同一保证，迁移后以明确分支及外部边界替代；历史记录保留于 Git。

## 编排契约

下列契约是阶段连接的唯一结构化来源；规则事实通过引用读取。`active` 表示当前维护范围；是否已核验与发布仍由连接审校、依赖规则及发布基线共同判定。

```journey
{
  "schema_version": 1,
  "status": "active",
  "reviewer": "待确认",
  "journey_id": "JOURNEY-02",
  "title": "价格与库存变更分支及投影边界",
  "owner": "待确认",
  "scope": "AMS 库存处理与核算成本价变更消费是两条独立分支；本契约不把两者串成同一事件或统一版本锁。",
  "entry": "库存：amsChangeItemDetailStorage；价格：CostAccountingPriceRealChangeListener.onMessage",
  "completion": "分别确认当前方法内写入调用、条件下架调用与通知调用的顺序；Redis/ES/通知实际送达另行验证。",
  "boundaries": [
    "未读取任何环境配置或中间件，无法证明实际开关值、事务代理是否生效及投影完成时延。",
    "库存多仓路径与默认仓路径有不同锁、表和条件；没有统一的 5 次锁失败重试或 DLQ 保证。",
    "价格下架调用与通知不是同一已证明的跨系统事务；前台生效需要核查后续链路。"
  ],
  "steps": [
    {
      "id": "ams",
      "title": "AMS 库存入口"
    },
    {
      "id": "warehouse",
      "title": "先处理多仓 AMS 路径"
    },
    {
      "id": "default",
      "title": "默认仓条件处理"
    },
    {
      "id": "cost",
      "title": "核算成本价消息比较"
    },
    {
      "id": "shelf",
      "title": "调用 B2B 下架"
    },
    {
      "id": "notice",
      "title": "条件发送采购通知"
    }
  ],
  "edges": [
    {
      "id": "JOURNEY-02-E01",
      "from": "ams",
      "to": "warehouse",
      "kind": "sync",
      "condition": "进入 amsChangeItemDetailStorage",
      "completion": "先调用 amsStorage；该调用正常返回后，外层继续检查默认仓配置。",
      "rules": [
        "inventory/INV-STOCK-001"
      ],
      "evidence": [
        "item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/storage/service/ItemStorageApiImpl.java#ItemStorageApiImpl#amsChangeItemDetailStorage",
        "item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/storage/service/ItemStorageApiImpl.java#ItemStorageApiImpl#amsStorage"
      ],
      "exception_boundary": "多仓内部catch记录并返回，调用返回不证明多仓写成功；外层事务代理实际生效未验证。",
      "compensation_boundary": "本连接不承诺回滚全部多仓或自动重试，需根据日志和实际仓数据复核。"
    },
    {
      "id": "JOURNEY-02-E02",
      "from": "warehouse",
      "to": "default",
      "kind": "sync",
      "condition": "已配置默认仓且消息仓等于默认仓、商品存在、tryLock 成功；旧版本不大于传入版本",
      "completion": "调用 itemStorageAmsMapper.insertOrUpdate；仅两个旧库同步开关都为真才调用 itemStorageMapper.insertOrUpdate。相等版本并不被此条件跳过。",
      "rules": [
        "inventory/INV-STOCK-001"
      ],
      "evidence": [
        "item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/storage/service/ItemStorageApiImpl.java#ItemStorageApiImpl#amsChangeItemDetailStorage"
      ],
      "exception_boundary": "锁、配置、商品、版本可导致提前返回；try内异常记录后可返回成功；MQ块当前注释。",
      "compensation_boundary": "没有此入口失败后必然重试的证据；恢复需指定仓、版本、开关与运行日志重新判断。"
    },
    {
      "id": "JOURNEY-02-E03",
      "from": "cost",
      "to": "shelf",
      "kind": "sync",
      "condition": "getCompareCostAccountAndSalePriceMap 返回非空 dtoMap",
      "completion": "以命中的商品 ID 调用 updateItemShelfStatus；请求限定 btwob/B2B、TAKE_DOWN 和成本倒挂原因。",
      "rules": [
        "price/PRICE-011"
      ],
      "evidence": [
        "jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/CostAccountingPriceRealChangeListener.java#CostAccountingPriceRealChangeListener#onMessage",
        "jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/CostAccountingPriceRealChangeListener.java#CostAccountingPriceRealChangeListener#updateItemShelfStatus"
      ],
      "exception_boundary": "比较或下架调用抛异常进入消费catch；不检查下架Response便可能继续后续通知。",
      "compensation_boundary": "消费者异常重试边界以PRICE-011为准；下架返回不能证明ES/Redis等投影完成。"
    },
    {
      "id": "JOURNEY-02-E04",
      "from": "shelf",
      "to": "notice",
      "kind": "sync",
      "condition": "updateItemShelfStatus 正常返回且 dtoMap 非空",
      "completion": "继续调用 sendMessage；实际通知仅在采购人员及 HR 映射等条件满足时发起，方法调用不证明通知已送达。",
      "rules": [
        "price/PRICE-011"
      ],
      "evidence": [
        "jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/CostAccountingPriceRealChangeListener.java#CostAccountingPriceRealChangeListener#onMessage",
        "jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/CostAccountingPriceRealChangeListener.java#CostAccountingPriceRealChangeListener#sendMessage"
      ],
      "exception_boundary": "人员条件不足跳过；通知异常进入消费者异常处理，实际收件与去重未验证。",
      "compensation_boundary": "本连接没有通知与下架共同事务；重试可能重复此前侧效应，不承诺自动回滚。"
    }
  ]
}
```

## 连接图

箭头只表示契约列明的条件连接；各独立入口之间没有隐含先后。

```mermaid
flowchart TD
  ams["AMS 库存入口"]
  warehouse["先处理多仓 AMS 路径"]
  default["默认仓条件处理"]
  cost["核算成本价消息比较"]
  shelf["调用 B2B 下架"]
  notice["条件发送采购通知"]
  ams -->|"JOURNEY-02-E01 · sync · 进入 amsChangeItemDetailStorage"| warehouse
  warehouse -->|"JOURNEY-02-E02 · sync · 已配置默认仓且消息仓等于默认仓、商品存在、tryLock 成功；旧版本不大于传入版本"| default
  cost -->|"JOURNEY-02-E03 · sync · getCompareCostAccountAndSalePriceMap 返回非空 dtoMap"| shelf
  shelf -->|"JOURNEY-02-E04 · sync · updateItemShelfStatus 正常返回且 dtoMap 非空"| notice
```
