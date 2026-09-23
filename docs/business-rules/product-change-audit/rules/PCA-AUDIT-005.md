# PCA-AUDIT-005 商品变更日志按经营模式和渠道过滤ES结果

## 状态

有效。最后核验：2026-09-19。当前源码审校；运行行为未验证。

## 规则

findItemChangeLogByItemStoreId先查门店经营模式，等于3才三方，未查到按非三方分支；实际pageItemChangeLogByCondition读取ES。三方过滤2/10/11/16/17/18/36/37，非三方过滤同集合中除18/36外的6项。checkValue不等于1时还排除change_content匹配“智药通”的日志，按change_create_time降序分页。

三方返回记录审核时间为空时以申请时间作为展示值；不是更新数据库。价格类型等过滤仅影响该查询展示，不代表日志没有保存或ES没有记录。

## 适用范围

仅本文命名入口和所列条件；其他入口、数据库物理约束及运行投影需要分别验证。

## 必要结果

结果与经营模式、类型、checkValue和ES当前投影一致；空查询结果不能证明没有业务变更。

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/change/service/ItemChangeLogApiImpl.java`：本轮读取的当前实现。
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/config/enums/ChangeAuditCfgEnum.java`：本轮读取的当前实现。

## 验证案例

见 `verification/lifecycle-cases.md` 中关联本规则的场景。案例是验收定义，本轮未执行业务请求或重跑历史业务测试。

## 异常与补偿

查询无写事务；ES异常捕获后返回failure500，外层转换未统一校验响应成功，不能承诺所有失败都有相同格式；无DB自动回退。

## 当前代码风险

仅确认当前静态查询逻辑，ES投影新鲜度与运行故障未验证。

## 来源与冲突

- 代码行为：本轮逐段读取以上当前源码，具体规则、事务、顺序、异常核验见结构化审校报告。
- 业务人员口径：未新增确认；历史口径不覆盖本轮观测到的源码变化。
- 需求或设计文档：不代替当前实现。
- 冲突：旧文档与当前源码的差异已按本文更正；尚未取得运行证据。

## 维护信息

- 最后核验：2026-09-19
- 关联需求：未新增
