# PRICE-003 ERP 新维护价同步与白名单管理

## 状态

有效。最后核验：2026-09-19（Codex 当前源码审校；未执行业务运行验收）。

## 规则

生产 realtime 配置 `NewPriceSchema.yml` 声明 JDBC cursor 调度，以及单位维护价表、其他类型维护价表、商品开放表的 Hermes 监听。商品表仅 INSERT/UPDATE，care 为 ITEM_STORE_ID、DISPLAY_UNIT、ITEM_RATIO；三个 Hermes 均 ignore_delete=true。Repo 按比例 > 0 时把维护价和补贴乘 ITEM_RATIO 并向上取到 5 位小数，最终 `replace into item_erp_new_price`。

全量 SQL 只读取未删除、已启用且未过截止日期记录；单位维护价增量按 PK 重读并携带状态/删除字段；其他类型限定 MANAGETYPE 3/4/5/6。因此全量重读与逻辑状态变更路径不同，物理删除事件被忽略，不能宣称自动清除所有旧价。

`saveErpNewPriceItemWhite` 按店铺先删白名单，再在入参非空时批量插入；有 rollbackFor 事务注解，但 catch 异常返回失败，未显式设置 rollbackOnly，不能保证删后插入异常必回滚。导入方法仅查询商品供选择，不直接保存。

`syncErpNewPriceStrategyToEs` 是独立逐条 MQ 增/删推送；`syncErpNewPriceFlagToItemES` 参数齐全才通过 JZZC_ITEM_EXT 发标记，storeId/itemStoreId 空时仍返回 true 但不发。时间范围 V2 最多 2000 商品，要求起止非空，不检查起止先后；返回有效价格区间而非变更日志。

## 适用范围

当前列明入口与当前源码；数据库、缓存、消息和下游投影的运行结果未验证。

## 必要结果

| 条件 | 当前结果 |
|---|---|
| 商品比例 > 0 | 价格/补贴乘比例并 ceil 到 5 位 |
| 物理删除 Hermes 事件 | 配置 ignore_delete=true，不自动证明目标清理 |
| 白名单先删后插发生异常 | catch 返回失败，存在已删未补的提交风险 |
| ES 标记 storeId 或 itemStoreId 缺失 | 返回 true，但不同步 |
| V2 商品 > 2000 或起止缺失 | 返回失败 |

## 代码证据

- `datax-item-erp/product/jzzc-prod-ali/realtime/item/erpNewPrice/newPrice/NewPriceSchema.yml`
- `datax-item-erp/product/jzzc-prod-ali/realtime/item/erpNewPrice/newPrice/NewPriceRepo.yml`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/pricestrategy/service/ErpNewPriceApiImpl.java`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/pricestrategy/ErpNewPriceMapper.xml`

## 验证案例

上述必要结果是源码推导的验证预期；验证矩阵见 `../verification/lifecycle-cases.md`，未执行。

## 异常与补偿

物理删除忽略、全量过滤导致旧目标清理不明；白名单异常返回失败，空flag参数返回true不发；没有实际队列/DB/ES读回证据，运行与补偿未验证。

## 当前代码风险

只审查本地生产配置与Java源码，未连接生产或其他环境。Cursor、队列清理与外部 Hermes 实现不构成已验证补偿；全量过滤已失效记录无法证明清理已有目标行。白名单 catch 事务边界保留风险。

## 来源与冲突

- 当前代码为本轮事实来源；业务人员口径未提供，不将未经确认的业务意图写成已满足要求。
- 文档旧描述不符处按当前实现修正；运行行为未验证。

## 维护信息

- 审校者：Codex；核验日期：2026-09-19；依据：当前源码。
- 责任 Owner / Reviewer：待指定；本轮审校者不替代维护责任人。
