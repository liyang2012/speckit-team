# PCA-AUDIT-001 同类型同商品待审查询与提交入口门禁

## 状态

有效。最后核验：2026-09-19。当前源码审校；运行行为未验证。

## 规则

isUnderReview 按 changeType、itemStoreId、approve_status=PENDING_REVIEW 查询计数并返回是否大于0；batchIsUnderReview 返回匹配商品ID去重列表。该方法只查询，并不自己阻断、加锁或插入。已核对价格与加购限购 Web 提交入口调用后返回“已有待审核数据，不能再添加数据”。

该查询与后续提交分离，不能由此证明数据库同类型商品永远只有一条待审记录。SYSTEM 不在PENDING条件内，但不能概括所有提交入口都自动排除某种业务。

## 适用范围

仅本文命名入口和所列条件；其他入口、数据库物理约束及运行投影需要分别验证。

## 必要结果

单次查询命中时，已核对的调用入口返回失败；并发唯一性须另有当前源码/约束证据。

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/change/service/ItemChangeAuditApiImpl.java`：本轮读取的当前实现。
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemStorePriceController.java`：本轮读取的当前实现。
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemRestrictController.java`：本轮读取的当前实现。

## 验证案例

见 `verification/lifecycle-cases.md` 中关联本规则的场景。案例是验收定义，本轮未执行业务请求或重跑历史业务测试。

## 异常与补偿

只读查询无互斥事务或CAS；查询异常传播。已有审核需按相应流程处理，不由该查询自动补偿。

## 当前代码风险

查询后提交存在竞争窗口；当前证据不足以声明所有入口或数据库唯一性保障，实际并发重复未运行验证。

## 来源与冲突

- 代码行为：本轮逐段读取以上当前源码，具体规则、事务、顺序、异常核验见结构化审校报告。
- 业务人员口径：未新增确认；历史口径不覆盖本轮观测到的源码变化。
- 需求或设计文档：不代替当前实现。
- 冲突：旧文档与当前源码的差异已按本文更正；尚未取得运行证据。

## 维护信息

- 最后核验：2026-09-19
- 关联需求：未新增
