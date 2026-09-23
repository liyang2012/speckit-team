# PRICE-012 价格变更审核配置与均价、毛利率门槛

## 状态

有效；2026-09-19 当前源码审校，运行配置与业务运行未验证。

## 规则

`batchReplaceItemStorePrice` 读取价格变更审核配置：isNeedAudit=true、application_scope包含经营模式，按updateTime倒序取一条。自营在需要审核配置命中时直接进入待审核；合营再调用 `ItemChangeAuditCfgApiImpl.isExaminePriceChangeJoin` 判断。没有源码支持统一“绝对调价幅度20%”、免审白名单或此入口处理三方直接生效。

### 门禁决策表

| 场景 | 当前条件 | 结果 |
|---|---|---|
| 自营命中需审配置 | isAudit=true | 记录PENDING_REVIEW，updateStatus=1 |
| 自营未命中需审配置 | isAudit=false | 写变更日志并examinePrice，updateStatus=0 |
| 合营需审配置且两比例均未设置 | 新价非空且>0 | helper返回true，进入待审核 |
| 合营均价比例有值 | 均价>0且新价 > 均价×(1+averageRatio/100) | 进入待审核；等于上限不命中此项 |
| 合营毛利比例有值 | 成本字符串有值且(新价−成本)/新价 > grossProfitRatio/100 | 进入待审核；比较按4位HALF_UP计算 |
| 合营两项同时设置 | 任一条件超出 | 进入待审核；否则直接修改 |
| 合营新价null或<=0 | helper的前置分支 | 返回false；不等于整个外层入口允许非法价，Web另做校验 |
| 三方模式调用本入口 | 非自营且非合营 | 返回更改错误；三方独立入口不由本卡概括免审 |

findInfoJoin展示的建议价/上限是辅助计算；**最终判定证据是isExaminePriceChangeJoin**。均价项缺少有效均价时跳过；毛利项缺少成本时跳过。单商品合营调用传入dto.averageSellingPrice与返回info.costAccountingPrice，不能假定展示查询总会回填原DTO均价。

### 动态开关与配置依赖

| 配置 Key | 源码默认值 | 生效条件 | 影响 | 证据引用 |
|---|---|---|---|---|
| `item_change_audit_cfg.is_need_audit/application_scope` | 无硬编码开启默认；按查询是否命中 | 价格变更类型、需审核=true、模式匹配；取最近更新 | 启动自营审核或合营门槛判断 | `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemStorePriceApiImpl.java` |
| `item_change_audit_cfg.average_ratio` | 未设置；无固定20% | 合营需审且均价有效 | 严格大于均价比例上限时审核 | `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/change/service/ItemChangeAuditCfgApiImpl.java` |
| `item_change_audit_cfg.gross_profit_ratio` | 未设置；无固定20% | 合营需审且成本有值 | 新价毛利率严格大于配置比例时审核 | `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/change/service/ItemChangeAuditCfgApiImpl.java` |

本轮未读取实际数据库配置；源码默认与线上值不能等同。删除与此审核判定无直接证据的Redis价格开关、三方品牌/会员配置。

## 适用范围

自营/合营单商品调价及已核实的合营批量分支；不概括所有三方、ERP同步和其他调价入口。

## 必要结果

需审记录PENDING_REVIEW、updateStatus=1，不在该分支立即examinePrice；免审分支记录日志并执行价格写入。Web单商品入口在调用前检查已有待审数据；不能把它推定为所有直连Dubbo入口的并发防重保证。

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemStorePriceApiImpl.java`：batchReplaceItemStorePrice、自营/合营分支、findInfoJoin和examinePrice。
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/change/service/ItemChangeAuditCfgApiImpl.java`：isExaminePriceChangeJoin实际审核判定。
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemStorePriceController.java`：输入校验与已有待审检查。

## 验证案例

均价100/比例10%时110不命中、115命中；成本80/毛利20%时100不命中、105命中；双比例缺失但需审时进入审核；均价/成本缺失、自营审核开关、既有待审并发和批量部分处理分别验证。以上为源码导出的待执行场景，本轮未运行。

## 异常与补偿

单商品batchReplaceItemStorePrice和examinePrice有rollbackFor=Exception事务注解；examinePrice先DB写价/删除价，再依事务同步状态注册afterCommit或直接执行Redis及比价通知。合营批量方法没有同样事务注解，不能概括整批原子性。外部发送、缓存和投影完成度须运行验证。

## 当前代码风险

单商品合营参数来源、缺失均价/成本跳过比较、辅助展示上限计算在毛利比例100%时分母为0及批量无整体事务均应专项验证；固定20%和白名单描述是文档误写已纠正，业务实现未修改。

## 来源与冲突

- 当前源码决定现状；未提供独立业务意图口径。
- 原固定20%表、三方免审泛化和无关配置已纠正并保留原始治理基线。

## 维护信息

- 最后核验：2026-09-19（源码与文档治理，运行未验证）
- 关联规则：`PRICE-006`
- 关联需求：1063482、1063016（历史关联，非本次运行证据）
