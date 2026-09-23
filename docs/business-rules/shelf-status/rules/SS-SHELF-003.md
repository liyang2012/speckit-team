# SS-SHELF-003 单日下架限额及先校验后去重的边界

## 状态

有效；2026-09-20 局部复核首段业务主题，其余未变化源码结论沿用 2026-09-19 审校；运行效果未验证。

## 规则

单日商品下架有数量上限控制：供应商标识为空、请求开启下架计数且配置限额为正时，旧数量加本次请求数量超过上限就拒绝；该判断发生在商品去重之前。

Web 自营和三方 Dubbo client 的 updateShelfStatus 分别从公共服务 `item_take_down_num` 取首条值填入 qo.takeDownLimit，再设 isTakeDown=1 调用CC；公共服务异常被catch后仍继续调用。

CC `checkTakeDownLog`：supplierId 非空直接豁免；否则仅 isTakeDown=1 且 takeDownLimit>0 执行。以首个查得商品的storeId计当日旧数量，先判断“旧数量 + 请求IDs长度 > 上限”即拒绝；通过后才查询历史详情、Set合并IDs并保存去重计数及详情。因此重复商品并非在限额检查前去重，可能先被拒绝。

### 动态开关与配置依赖

| 配置 Key | 源码默认值 | 生效条件 | 影响 | 证据引用 |
|---|---|---|---|---|
| `item_take_down_num` | 未声明固定正数默认；未填入按 Conv.NI 判断 | isTakeDown=1、takeDownLimit>0、supplierId为空 | 单日数量限制；缺值/获取失败可不执行限额检查 | `item2/jzt-item-web/jzt-item-infras/src/main/java/com/jzt/zhcai/item/store/remote/ItemStoreInfoDubboApiClient.java`、`item2/jzt-item-web/jzt-item-infras/src/main/java/com/jzt/zhcai/item/third/store/remote/ItemThirdStoreInfoDubboApiClient.java`、`item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/third/store/service/ItemOperationThirdStoreInfoApiImpl.java` |

实际运行字典值未读取。

## 适用范围

仅满足参数条件的此下架计数入口；自动/手动标签自身不是门禁，不能概括所有自动下架天然豁免。

## 必要结果

顺序按先拒绝检查后去重写日志核验；限额失败不写本步骤日志，但不保证整条调用先前副作用已回滚。

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/third/store/service/ItemOperationThirdStoreInfoApiImpl.java`
- `item2/jzt-item-web/jzt-item-infras/src/main/java/com/jzt/zhcai/item/store/remote/ItemStoreInfoDubboApiClient.java`
- `item2/jzt-item-web/jzt-item-infras/src/main/java/com/jzt/zhcai/item/third/store/remote/ItemThirdStoreInfoDubboApiClient.java`

## 验证案例

覆盖supplier非空、阈值缺失/0/负数、正阈值超额、当日重复IDs、同批重复IDs、并发两请求和字典调用失败。待运行。

## 异常与补偿

超额抛ItemException，上层写入包装RuntimeException；字典获取异常仅记录后继续。源码此处无锁或独立事务。

## 当前代码风险

先校验后去重可误拒绝；并发读计数再写和跨店铺请求只取首商品店铺均需验证，不声明严格全局限额。

## 来源与冲突

- 以当前源码为现状依据；未提供独立业务口径。
- 历史文档与实现不符处已纠正，原文保存在 v3.7.0 基线。源码风险保留，不据文档治理认定业务验收通过。

## 维护信息

- 最后核验：2026-09-20（局部复核范围见状态）
- 关联规则：`SS-SHELF-001`（校验与写入入口）
- 关联需求：无
