# 限购业务规则

2026-09-19由Codex逐卡核验当前源码。七卡覆盖购买额度、客户资格、步长、入口审核差异、渠道消费和同步；本轮未连接中间件，未宣称业务运行通过。限购与营销限销、专销、禁销分别治理。

证据以当前源码为准。修改行为前识别PR规则ID，重新核验相关调用链，同步规则卡、生命周期和验证矩阵；版本新鲜不替代语义核验。

## 维护责任

- Owner：待确认
- Reviewer：待确认
- 复核周期：`90` 天
- 升级路径：`出现限购超买、额度并发击穿或黑白名单失效时，升级至商品中心技术负责人与风控负责人`


责任核验（2026-09-19）：原登记团队未找到可核实的指派记录，保留在全库治理原始基线与责任核验清单；不将代理源码审校等同于团队责任确认。实际审校者见 review.json。
## 数据与查询合同

| 数据 | 当前职责 |
|---|---|
| item_restrict_record | 客户明细；普通及双空日期周期总量按七字段MIN，有日期总量逐条specialTotalRestrictList |
| item_restrict | 旧额度投影及startNum/minUnit来源；HasRestricted按八项非null聚合 |
| item_restrict_cust | 旧指定客户关系，批量REPLACE不是完整集合替换 |
| item_restrict_cust_change_record | 客户增删差集追踪；依赖输入before列表完整 |
| front runtime | 已应用开关下的本机快照；查询读锁，异常回退DB，双失败空视图 |

总量默认开关false。当前日期过滤允许单侧边界；历史“双日期必填”与当前源码不同，保留待确认风险。仅特殊命中也有兼容DTO；当前没有混合完整列表合同或CC旧版本路由。

## 业务入口与生命周期

| 入口 | 当前行为 |
|---|---|
| 普通/add（只接受三方） | 前置待审查询；addExamine直接写步长与新明细，不查询审核配置 |
| 普通/三方addItemRestrict | 独立Web链均到CC updateRestrict，由审核配置选择待审或旧写入 |
| /item/restrictRecord | 新明细直接写入，有提交后日志；非自营额外删除普通维度客户/标签明细 |
| ERP普通/总量明细 | 自营资格，先删旧再校验，分别换算；总量有事件时间过滤 |
| CC/front查询 | 新明细客户/关联/日期判定，补旧步长，特殊列表不参与包装计算 |
| 批量采购 | 指定导入路径且开关=2，仅比较日/月数量，等于上限也失败 |
| 三方导单系数 | 外部开放平台编辑→价库存→本地包装起购；与本地ratio批量写入分开 |
| Consumer投影 | 八项聚合→旧表→订单六字段+时间段列表/Kafka/ES重推；实际落地未验证 |
| runtime补偿 | 核心MQ广播全量或按商品关联ID增量；同ID有效记录增量跳过字段更新 |

详细顺序和异常见[生命周期](lifecycle/purchase-restriction.md)、[审核流程](lifecycle/purchase-restriction-audit.md)、[验证矩阵](verification/lifecycle-cases.md)。活动品规则另见[MC-RESTRICT-001](../multiple-code/rules/MC-RESTRICT-001.md)。

## 规则索引

| 规则 | 主题 |
|---|---|
| [PR-AUDIT-001](rules/PR-AUDIT-001.md) | 限购新增与编辑入口的审核差异 |
| [PR-CHANNEL-001](rules/PR-CHANNEL-001.md) | 限购各消费渠道与遗留合同边界 |
| [PR-CUST-001](rules/PR-CUST-001.md) | 限购客户关系、变更差集与新明细投影 |
| [PR-QUOTA-001](rules/PR-QUOTA-001.md) | 购买额度、客户范围与特殊总量 |
| [PR-STEP-001](rules/PR-STEP-001.md) | 起购、最小单位与当前步长合同 |
| [PR-SYNC-001](rules/PR-SYNC-001.md) | 限购写入、投影与修复边界 |
| [PR-THIRD-001](rules/PR-THIRD-001.md) | 三方入口、导入与两条导单系数路径 |

## 完成条件与证据边界

本轮文档治理以当前源码证据、四维审校、Gap处置、可解析配置/矩阵及派生一致性验收；不把源码默认值记为实际配置。原始文档和历史审校在治理基线及review历史保留。

真实业务完成仍须按入口核验DB、客户差集、订单Redis、ES、hasRestricted及每个runtime实例；存在活动品时核验其必要投影。消息发送、接口成功或Job结束均不足够。旧购物中心CC合同已删除而Web调用仍在；旧明细初始化任务已注释，不能作为可用补偿。源码风险保持开放，维护Owner/Reviewer待指定。

## 查询建议

从规则ID、item_restrict_record、specialTotalRestrictList、HasRestrictedListener、ItemRestrictRecordRuntimeBuilder及具体Web入口定位。需要补偿时先区分重发ES、修复hasRestricted投影、runtime全量和按商品增量，不能混用完成条件。
