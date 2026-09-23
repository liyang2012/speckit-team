# SR-LIMIT-004 集团内码限销 ERP 编码映射

## 状态

有效（当前源码范围）；2026-09-19 核验。环境配置、DB/ES 投影结果及页面行为未执行运行验证。

## 规则

`LimSellTypeEnum` 将 ERP `LS002`/`LS003` 对应为禁销/专销。实体 `ItemBlocLimitSaleDO.limSellType` 仍保存 ERP 字符串，不能宣称 DB 一律转换为数字 1/2。

`ItemBlocLimitSaleListener.blocProcessor` 根据事件取受影响的自营商品，读取集团限销，按 ERP 字符串分组，将 `custId` 拼为 `reject_bloc` / `only_bloc`，空集合写字符串 `null`，通过 Kafka `jzzc-item-limit` 投影。

消费该字段时 `checkLimitBloc` 比较客户 `custNm`；先禁销，未禁销再专销。自营且前序状态正常时才从 `initItemInfo` 调用；该 DTO 判定不重新按 bloc_id/prod_no 查库。

## 适用范围

- 包含：集团内码限销（`item_bloc_limit_sale`）配置、ERP 编码映射、ES 字段构建
- 排除：普通限销规则（属于 SR-LIMIT-001/002/003）、好药师限销（属于独立校验）

## 必要结果

| 表面 | 必须成立的结果 |
|---|---|
| 源记录 | 保留ERP限销类型及客户内码 |
| 投影消息 | 以LS002/LS003分组构造reject_bloc/only_bloc；ES应用未验证 |
| DTO | 禁销命中/专销未命中为状态2 |

## 代码证据

- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/limitSale/Enum/LimSellTypeEnum.java`：ERP/平台类型映射
- `item2/jzt-item-cc/jzt-item-infra/src/main/java/com/jzt/zhcai/item/limitSale/entity/ItemBlocLimitSaleDO.java`：ERP字符串字段
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/limitSale/Enum/LimSellTypeEnum.java`：Consumer筛选枚举
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/ItemBlocLimitSaleListener.java`：事件、筛选、Kafka发送、16次边界
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/limitSale/service/ItemLimitSaleEsHandler.java#checkLimitBloc`：禁销先于专销
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/limitSale/service/ItemLimitSaleEsHandler.java#checkIsLimitBloc`：客户内码匹配
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/limitSale/service/ItemLimitSaleEsHandler.java#initItemInfo`：自营及正常状态门禁
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/kafka/KafkaTopic.java`：topic声明

## 验证案例

- **前提**：ERP 同步 LS002 记录到 `item_bloc_limit_sale`
- **动作**：Consumer 处理 MQ 消息
- **结果**：ES `reject_bloc` 字段包含该客户

- **前提**：前台查询匹配集团内码禁销的商品
- **动作**：`checkLimitBloc` 校验
- **结果**：effectiveStatus 设置为限销状态

## 异常与补偿

监听器捕获异常后，reconsumeTimes等于16时只记录，否则抛异常请求重试；Kafka send 未等待结果。本证据不证明外部定时覆盖或端到端重试成功，无法承诺投影最终一致。

## 当前代码风险

配置/消息/ES的实际状态未验证；达到代码重试边界后无本地补偿实现。责任待指定，复核需目标商品、ERP限销记录、消息与ES字段。

## 来源与冲突

- 代码行为：ERP 编码映射和 ES 字段构建在 `LimSellTypeEnum` 和 `ItemBlocLimitSaleListener` 中核验。
- 业务人员口径：未提供额外口径。
- 需求或设计文档：未找到独立需求文档。
- 冲突：无。

## 维护信息

- 最后核验：2026-09-19
- 关联规则：`SR-LIMIT-001`（校验优先级）
- 关联需求：无
