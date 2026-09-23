# 限销与销售控制验证矩阵

以下是待执行的业务案例，不是已运行的测试结果；源码核验记录见 review.json。环境配置、消息、DB/ES与页面效果本轮未验证。

| 编号 | 场景 | 关联规则 | 前提 | 动作 | 观察点 | 结果 |
|---|---|---|---|---|---|---|
| SR-V-001 | 配置客户单位禁销（B2B 渠道） | `SR-LIMIT-002` `SR-LIMIT-005` | B2B 渠道 | 配置禁销 | item_store_limit_sale 和 ES | item_store_limit_sale 写入，ES reject_yjj_to 字段更新 |
| SR-V-002 | 客户匹配禁销规则（is_show=0） | `SR-LIMIT-001` `SR-LIMIT-003` | is_show=0 | checkLimitSale | effectiveStatus=2 | effectiveStatus=2，商品不可见 |
| SR-V-003 | 客户匹配禁销规则（is_show=1） | `SR-LIMIT-003` | is_show=1 | checkLimitSale | effectiveStatus=7 | effectiveStatus=7，商品可见不可买，展示业务员联系方式 |
| SR-V-004 | 客户在白名单中 | `SR-LIMIT-001` | 客户在白名单 | checkLimitSale | 允许购买 | 跳过普通禁销/专销；前置状态不被覆盖 |
| SR-V-005 | ERP 同步 LS002 集团内码禁销 | `SR-LIMIT-004` | LS002 集团内码 | ERP 同步 | item_bloc_limit_sale 和 ES | item_bloc_limit_sale 写入，ES reject_bloc 更新 |
| SR-V-006 | 活动品客户大类禁销配置 | `SR-LIMIT-006` | 客户大类映射 | 配置禁销 | item_active_limit | item_active_limit 写入，展开为客户小类，构造cust_type投影；前台结果另验 |
| SR-V-007 | 白名单 + 禁销同时命中 | `SR-LIMIT-001` | 同时命中白名单和禁销 | checkLimitSale | 白名单优先 | 白名单仅在普通限销内优先 |
| SR-V-008 | 专销规则 + 客户不在专销范围 | `SR-LIMIT-001` | 客户不在专销范围 | checkLimitSale | effectiveStatus=2 或 7 | effectiveStatus=2 或 7 |
| SR-V-009 | B2B 禁销 + 智药通不限销 | `SR-LIMIT-005` | B2B 渠道限销 | 智药通查询 | 智药通正常展示 | B2B 限销生效，智药通正常展示 |
| SR-V-010 | 区域+类型组合规则（type=5） | `SR-LIMIT-002` | type=5 组合规则 | checkLimitSale | 组合命中 | 同时匹配区域和类型才生效 |
| SR-V-011 | 限销有效期过期 | `SR-LIMIT-002` | start_time/end_time 外 | checkLimitSale | 规则不生效 | Consumer重建时过滤过期记录；已有ES投影是否及时移除另验 |
| SR-V-012 | 标签限销客户标签变更 | `SR-LIMIT-002` | 客户标签变更 | 重新检测 | 限销状态变化 | 客户标签更新后限销状态变化 |
| SR-V-013 | DB 写入但 MQ 发送失败 | - | MQ 发送失败 | 检查一致性 | ES 与 DB 不一致 | ES 字段与 DB 不一致，需核对实际失败和适用补偿入口，不能假定已补偿 |
| SR-V-014 | 批量保存大量限销规则 | `SR-LIMIT-002` | 大量规则 | 批量保存 | Handler 分发 | 策略模式 Handler 按类型分发处理 |
| SR-V-015 | 限销变更 -> ES 同步 | - | 限销已变更 | 同步链路 | RocketMQ -> Consumer -> Kafka -> ES | RocketMQ -> Consumer -> Kafka -> ES 全链路完成 |
| SR-V-016 | 好药师限销定时同步 | - | 外部数据变更 | 定时同步 | DB -> RocketMQ -> ES | 外部数据 -> DB -> RocketMQ -> ES |
| SR-V-017 | ERP 控销数据定时同步 | `SR-LIMIT-004` | ERP 数据变更 | 定时同步 | ScheduleController -> DB + ES | ScheduleController -> erpExclusiveOrNoSale -> DB + ES |
| SR-V-018 | 限销触发禁止库存共享 | - | 上级限销限制 | 触发共享限制 | item_no_share_stock | 上级限销限制 -> item_no_share_stock 写入 |

| SR-V-019 | 混合展示前缀 | `SR-LIMIT-003` | 命中0-且同串有1- | checkLimitSale | DTO | 状态7，按完整串聚合 |
| SR-V-020 | 智药通展示前缀 | `SR-LIMIT-005` | 两渠道is_show=1 | initRejectAndOnly | token | B2B为1-，智药通为0- |
| SR-V-021 | 活动关系缺失 | `SR-LIMIT-006` | DB写入1行但无活动关系 | addOrUpdate | Kafka与响应 | updateEs跳过，不以true认定投影完成 |
| SR-V-022 | 前置门禁阻断 | `SR-LIMIT-001` | 自营集团内码已置2且普通白名单命中 | initItemInfo | 调用顺序 | 不进入普通限销，仍保留2 |
