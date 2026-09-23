# PMD-MANU-001 三方厂家新增自动通过与按ID编辑

## 状态

有效。最后核验：2026-09-19。当前源码审校；运行行为未验证。

## 规则

thirdAddManufacture 的请求或厂家名称为空返回失败。无 manufactureId 时新增，manufacture_status=2，备注“系统自动审核（新品审核）”；有 ID 时按主键更新名称、拼音首字母编码及修改人/时间，不重新设置审核状态。manufacture_nm 和 manu_memory_code 均取拼音首字母。

getManufactureListForThird 用 Mapper UNION ALL 合并未删除 ERP 厂家与未删除且 status=2 的三方厂家；支持名称/编码模糊条件并分页，UNION ALL 不去重。

## 适用范围

仅本文命名入口和所列条件；其他入口、数据库物理约束及运行投影需要分别验证。

## 必要结果

新增检查自动审核字段；编辑检查原状态保持。列表展示只证明查询过滤，不证明申码全链完成。

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/dictitem/service/ManufactureDubboApiImpl.java`：本轮读取的当前实现。
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/dictitem/ItemThirdManufactureMapper.xml`：本轮读取的当前实现。

## 验证案例

见 `verification/lifecycle-cases.md` 中关联本规则的场景。案例是验收定义，本轮未执行业务请求或重跑历史业务测试。

## 异常与补偿

单次 Mapper 写入，没有此方法级整体事务/自动重试；数据库异常传播，更新行数未用来判定成功。

## 当前代码风险

该入口不查名称重复，查询 UNION ALL 不去重；是否有数据库约束及实际重复数据本轮未查库确认。

## 来源与冲突

- 代码行为：本轮逐段读取以上当前源码，具体规则、事务、顺序、异常核验见结构化审校报告。
- 业务人员口径：未新增确认；历史口径不覆盖本轮观测到的源码变化。
- 需求或设计文档：不代替当前实现。
- 冲突：旧文档与当前源码的差异已按本文更正；尚未取得运行证据。

## 维护信息

- 最后核验：2026-09-19
- 关联需求：未新增
