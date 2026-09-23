# SR-LIMIT-001 限销校验优先级：白名单 > 禁销 > 专销

## 状态

有效（当前源码范围）；2026-09-19 核验。环境配置、DB/ES 投影结果及页面行为未执行运行验证。

## 规则

`checkLimitSale` 对已装配的商品 DTO 执行普通限销判定：先匹配白名单；未命中再判断禁销；仍未命中再判断专销。白名单仅跳过本方法的禁销/专销，不推翻商圈、集团内码、好药师等前置门禁。

`initItemInfo` 只有 `effectiveStatus=1` 才进入普通限销；自营商品在此前还会校验集团内码、好药师限销。客户对象为空时直接返回；客户匹配资料全空时 `checkIsLimitSale` 会置为非控销并返回。`saleType=1/2` 分别读取 B2B/智药通字段。

### 门禁决策表

| 白名单 | 禁销命中 | 专销条件 | 本方法结果 |
|---|---|---|---|
| 命中 | 任意 | 任意 | 跳过普通禁销/专销，保持进入方法前的状态 |
| 未命中 | 命中 | 任意 | `isLimitSale=true`，状态 2 或 7，停止专销判断 |
| 未命中 | 未命中 | 配置专销且客户命中 | `isLimitSale=false`，状态 1 |
| 未命中 | 未命中 | 配置专销且客户未命中 | `isLimitSale=true`，状态 2 或 7 |
| 未命中 | 未命中 | 无专销 | 不增加普通限销阻断 |

状态 2/7 取决于对应禁销或专销**完整字符串是否含任一 `1-`**，不是只看本次命中的单条记录。

## 适用范围

- 包含：门店商品运行时限销校验（`checkLimitSale`）、限销类型优先级判定
- 排除：集团内码限销校验（`checkLimitBloc`）、好药师限销校验（`checkLimitHys`）属于独立校验方法

## 必要结果

| 表面 | 必须成立的结果 |
|---|---|
| 商品 DTO | 按当前渠道字段判定，记录 isLimitSale、effectiveStatus 和原因；本规则不单独证明可下单 |

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/limitSale/service/ItemLimitSaleEsHandler.java#checkLimitSale`：普通白名单、禁销、专销顺序
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/limitSale/service/ItemLimitSaleEsHandler.java#checkIsLimitSale`：客户匹配及空资料分支
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/limitSale/service/ItemLimitSaleEsHandler.java#fillData`：展示状态聚合
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/limitSale/service/ItemLimitSaleEsHandler.java#initItemInfo`：前置门禁及条件调用
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/limitSale/service/ItemLimitSaleEsHandler.java`：配置声明、filterLimit装配与异常边界
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/limitSale/Enum/LimitTypeEnum.java`：1/2/3类型

### 配置依赖

| 配置 Key | 源码默认值 | 生效条件 | 影响 | 证据引用 |
|---|---|---|---|---|
| `versionFlag.itemDetailNewVersionFlag` | `false` | `filterLimit` 加载商品时 | 开启后先读 Redis 商品及限销数据，再对未命中项查 ES；不改变普通限销优先级 | `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/limitSale/service/ItemLimitSaleEsHandler.java` |
| `es.itemStoreSearch.index` | 未声明（注入表达式无默认值） | `filterLimit` / `getItemLimitSaleStatus` 查 ES | 指定读取的商品索引，实际配置值未验证 | `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/limitSale/service/ItemLimitSaleEsHandler.java` |

`item_detail_cache.redis_seconds` 虽有注入，但该文件使用它的缓存写入语句已注释，不能声称它控制当前限销结果 TTL。`itemRestrict.totalEnabled` 不属于本证据中的普通限销判定开关。运行生效值均未验证。

## 验证案例

- **前提**：进入普通限销前状态为 1，客户同时命中白名单和禁销
- **动作**：调用 checkLimitSale
- **结果**：跳过普通禁销和专销；不能据此越过其他业务门禁

- **前提**：未命中白名单，客户命中禁销且完整禁销串包含任一 1-
- **动作**：执行判定
- **结果**：状态为 7；全部 0- 时为 2

- **前提**：initItemInfo 已被集团内码限销置为状态 2
- **动作**：继续装配
- **结果**：不进入普通限销，普通白名单不能恢复状态

## 异常与补偿

`checkLimitSale` 是 DTO 计算，无 DB 事务、ES 查询或异常捕获。`filterLimit` 负责外部加载：部分 Redis 解析/回写异常被捕获，ES 查询及其他计算异常并非统一放行。不得将空客户分支解释为任意异常默认可买。外部数据恢复是否足以修复须按实际投影及请求验证。

## 当前代码风险

客户匹配资料为空时存在跳过普通限销的分支；格式错误的字段可能在 `trimStr` / 匹配中抛错。数据装配和外部投影状态未验证，不能保证实时门禁。

## 来源与冲突

- 代码行为：优先级链（白名单 > 禁销 > 专销）在 `ItemLimitSaleEsHandler.checkLimitSale` 中核验。
- 业务人员口径：未提供额外口径。
- 需求或设计文档：未找到独立需求文档。
- 冲突：无。

## 维护信息

- 最后核验：2026-09-19
- 关联规则：`SR-LIMIT-002`（五种规则维度）、`SR-LIMIT-003`（展示控制）
- 关联需求：无
