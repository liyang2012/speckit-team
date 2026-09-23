# SR-LIMIT-002 限销五种规则维度

## 状态

有效（当前源码范围）；2026-09-19 核验。环境配置、DB/ES 投影结果及页面行为未执行运行验证。

## 规则

后台 `LimitRuleTypeEnum` 定义五种普通限销维度；渠道和集团内码不是额外的 `limit_rule_type`。

| limit_rule_type | 维度 | 编码来源 | 投影 token |
|---|---|---|---|
| 1 | 客户单位 | limit_rule_no | `<isShow>-cust_no:<编码>` |
| 2 | 客户区域 | limit_rule_no | `<isShow>-cust_area:<区域>` |
| 3 | 客户类型 | limit_rule_no | `<isShow>-cust_type:<类型>` |
| 4 | 客户标签 | limit_rule_no | `<isShow>-cust_label_no:<标签>` |
| 5 | 客户区域+类型 | limit_rule_no + area_type_code | `<isShow>-cust_area_type:<区域>_<类型>` |

`builderEsLimitInfoMap` 取当前生效时间范围内的商品及标签限销，再按类型聚合。`initRejectAndOnly` 对缺类型/编码/渠道的条目跳过；B2B 保留 is_show，智药通强制 `0-`。Consumer 的共用 `CustTypeEnum` 还定义 6/7，但本卡五维来自后台规则枚举，不宣称共用枚举只有五项。

### 门禁决策表

| 输入 | 处理 |
|---|---|
| type=5，区域01，area_type_code=A | 生成 cust_area_type:01_A |
| 缺少渠道/匹配编码/可识别客户类型 | 跳过该 token |
| B2B，is_show=1 | token 以 1- 开头 |
| 智药通，is_show=1 | token 仍以 0- 开头 |
| 生效期不含当前构建时间 | 不纳入本次商品/标签查询结果 |

## 适用范围

- 包含：限销规则维度定义、ES 字段格式构建、策略模式 Handler 分发
- 排除：具体校验优先级（属于 SR-LIMIT-001）、展示控制行为（属于 SR-LIMIT-003）

## 必要结果

| 表面 | 必须成立的结果 |
|---|---|
| DB `item_store_limit_sale` | `limit_rule_type` 和 `limit_rule_no` 与配置意图一致 |
| ES 字段 | 按维度格式正确构建 `reject_*_to` / `only_*_to` / `white_*_to` |

## 代码证据

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/ItemLimitSaleListener.java`：构建、时间过滤、渠道token、重试及逐商品catch
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/limitSale/Enum/LimitRuleTypeEnum.java`：后台五维定义
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/config/enums/CustTypeEnum.java`：token名称
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/limitSale/service/ItemStoreLimitSaleApiImpl.java#batchSaveItemStoreLimitSale`：批量写入顺序
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/limitSale/service/ItemStoreLimitSaleApiImpl.java#batchSaveItemStoreLimitSaleSendMQ`：大批量异步构建入口

### 配置依赖

| 配置 Key | 源码默认值 | 生效条件 | 影响 | 证据引用 |
|---|---|---|---|---|
| `es.itemStoreSearch.index` | 未声明（注入表达式无默认值） | Consumer 构建 Kafka 更新消息 | 设置目标 esIndex，不证明消息已落 ES | `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/ItemLimitSaleListener.java` |

运行生效值与投影结果未验证。

## 验证案例

- **前提**：配置 limit_rule_type=1（客户单位）的禁销规则
- **动作**：以匹配的客户查询前台商品
- **结果**：商品被限销，ES 字段包含 `<isShow>-cust_no:<companyId>`

- **前提**：配置 limit_rule_type=5（区域+类型）的白名单规则
- **动作**：以匹配的客户查询前台商品
- **结果**：白名单生效，允许购买

## 异常与补偿

批量入口的 `@Transactional` 当前为注释；不能声称单条独立事务或异常互不影响。小批量先可能删旧记录并发删除事件，再分批保存和发送插入事件；商品>100、客户>500或组合数>2000转大批量消息构建入口。Consumer 外层异常在 reconsumeTimes=16 时记录后返回，否则抛出；逐商品投影调用另有 catch 后记录，Kafka send 未等待结果。重试不能保证所有投影完成。

## 当前代码风险

批量 DB 操作与消息投影无已证实的统一原子边界；逐商品 catch 和未等待 Kafka 结果可能留下缺口。恢复需核对 DB 生效记录、消费日志和 ES 字段，本轮未执行运行验证。

## 来源与冲突

- 代码行为：五种维度定义和 ES 字段格式在 `LimitRuleTypeEnum` 和 `ItemLimitSaleListener` 中核验。
- 业务人员口径：未提供额外口径。
- 需求或设计文档：未找到独立需求文档。
- 冲突：无。

## 维护信息

- 最后核验：2026-09-19
- 关联规则：`SR-LIMIT-001`（校验优先级）、`SR-LIMIT-005`（渠道独立维护）
- 关联需求：无
