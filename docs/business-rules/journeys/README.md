# 商品域跨能力旅程与阶段导航

旅程组合已有规则，并单独核验阶段之间的调用、触发与完成条件。规则卡保留业务事实，旅程不复制另一套规则。目录中的文档既能提供跨能力导航，也明确哪些连接已有源码依据、哪些仍属于外部边界。

## 旅程索引

| 编号 | 文档 | 当前契约范围 | 不应推导的结果 |
|---|---|---|---|
| JOURNEY-01 | [商品准入与开售阶段导航](journey-product-admission.md) | 三方批量匹配结果处理、特药失败分支 | 首营审核到全渠道开售是同一个已证明状态机 |
| JOURNEY-02 | [价格与库存变更分支](journey-price-inventory-sync.md) | AMS 多仓/默认仓处理，以及独立成本价消息的下架/通知调用 | 库存与价格共用一个锁、统一版本号，或投影必定毫秒级一致 |
| JOURNEY-03 | [商品可售状态装配与下单前边界](journey-order-pre-validation.md) | 商品商圈、自营限定、普通限销和活动品限制的状态装配 | 全部前台与订单接口执行相同六道门禁，或已完成库存预占 |

源码可定位不等于连接已经完成独立审校。查询命令实时检查各连接、依赖规则、到期情况和发布基线；不得根据此索引表宣称发布通过。

## 查询与治理

在工作区根执行：

```bash
python3 -B .agents/skills/business-wiki/scripts/wiki_cli.py journey journey-product-admission --json
python3 -B .agents/skills/business-wiki/scripts/wiki_cli.py diff --journey journey-product-admission
python3 -B .agents/skills/business-wiki/scripts/wiki_cli.py audit --all
python3 -B .agents/skills/business-wiki/scripts/wiki_cli.py validate --all
```

以上命令只读，不生成索引，不清除待复核状态。`--all` 分别报告业务能力与旅程数量，不能把 18 个能力通过当成 3 条旅程也通过。

旅程 Markdown 中的 `journey` 契约块声明阶段、连接、规则引用和证据；`review.json` 保存连接审校与历史，`.wiki-state.json` 保存发布基线与历史。关联规则确认只证明节点事实，连接仍须通过 prepare、实际核验、mark 和 release。工作流详见 [旅程治理说明](../../../.agents/skills/business-wiki/references/journey-governance.md)。

## 排查顺序

- “申码已处理但前台看不到”：沿旅程 01 的阶段导航核对申码结果、门店商品、上下架写入与实际投影，不把申码返回成功视为全链路完成。
- “库存或价格更新未反映到前台”：先确定属于 AMS 库存分支还是成本价分支，再查相应表、开关、消息和投影，不能沿不存在的统一链路排查。
- “该客户不能买”：确认具体查询或订单入口；旅程 03 可解释 CC 可售状态装配，订单扣减、资质服务和其他渠道需要各自证据。

2026-09-19 迁移时保留了阶段导航，撤回没有可定位依据的统一时序、假规则编号和补偿脚本。原文可从 Git 历史追溯；不会将旧文档日期或底层规则确认自动转换成旅程确认。
