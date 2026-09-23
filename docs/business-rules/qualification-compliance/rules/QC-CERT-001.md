# QC-CERT-001 注册证不合规检测与30天自动禁售

## 规则

注册证缺失检测将电子首营返回“无证”的食品/器械候选写入不合规记录，`forbid_sale_time` 设为记录当天加 30 天。写入前过滤已有缺证记录，不会每次扫描都重置其缓冲日期。到期候选由 Mapper 查询后交给 `handleAutoForbidSale` 重新检查证照：仍无证且仍属食品/器械才调用不可售批量更新并标记自动禁售。

这是缺证记录的缓冲规则，不是证照有效期倒计时、DZSY 注销通知或近效期预警规则。运行定时任务是否已执行、不可售下游是否同步完成需另取运行证据。

## 状态

已验证。基于 `RegistrationCheckApiImpl` 和 `RegistrationUnqualifiedRecordApiImpl` 代码确认。

## 适用范围

所有上架且分销渠道包含 `btwob` 的门店商品，按商品分类（`jspClassifyNo`）判定是否需要食品或医疗器械注册证。

| 分类 | 判定条件 | unqualified_type |
|---|---|---|
| 食品 | `jspClassifyNo` 匹配食品分类 | 1 |
| 医疗器械 | `jspClassifyNo` 匹配器械分类 | 2 |

食品类证照类型 ID 集合：`<16, 22, 432, 433>`
医疗器械类证照类型 ID 集合：`<9, 12>`

## 必要结果

| 表面 | 源码动作 |
|---|---|
| 不合规记录 | 新缺证商品批量 REPLACE，forbid_sale_time=当天+30天；已有记录先排除 |
| 三方标记 | 插入后调用 updateLackRegistration(...,1)；不以调用返回证明 ES 已可见 |
| 到期处理 | 复核仍缺证且类别为食品/器械，调用 batchUpdateItemStoreForbid，再更新 is_auto_banned |
| 恢复检查 | 已有证或类别不再适用时，删除缺证/对应不可售记录并通知缓存同步 |

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/registration/service/RegistrationUnqualifiedRecordApiImpl.java#registrationCheck`：事务内检测、去重与新增缓冲日期
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/registration/service/RegistrationCheckApiImpl.java#handleAutoForbidSale`：到期候选复核与禁售调用
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/registration/service/RegistrationCheckApiImpl.java#autoRemoveItemRegCheck`：恢复条件
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/salesapply/service/ApplyToSYApiImpl.java#verifyLicenseIsExist`：HTTP code/data 转布尔结果
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/registration/RegistrationUnqualifiedRecordMapper.xml`：REPLACE 与到期 SQL

### 门禁决策表

| 场景 | 当前动作 |
|---|---|
| 新缺证且未有记录 | 新增记录并设置 30 天后日期 |
| 已有缺证记录 | 新增前排除，不自动续期 |
| 到期后仍缺证且食品/器械 | 调用不可售更新并标记自动禁售 |
| 已有证或经营简码不再适用 | 恢复扫描清理相应记录 |
| 证照临期、过期或平台注销 | 不由此表推断处置，需另外规则依据 |

## 验证案例

| 场景 | 预期 |
|---|---|
| 上架食品类商品无注册证 | 生成 unqualified_type=1 的不合规记录 |
| 30 天内上传注册证并审核通过 | 不合规记录被软删除，不触发禁售 |
| 30 天后仍无注册证 | 自动禁售，is_auto_banned=1 |
| 商品分类变更为非食品/非器械 | 下次扫描时自动移除不合规记录 |
| 恢复扫描发现已有证照 | 清理缺证和对应不可售记录，通知同步 |

## 异常与补偿

电子首营包装方法在可解析响应 code 非 200 或 data 非 true 时返回 false，因此不能承诺“接口不可用就跳过”。HTTP/解析抛异常会向上传播；registrationCheck 有事务注解，但外部 ES 操作不随 DB 回滚。普通到期查询只选当天日期，按经营模式查询则选到期且未删除/未自动禁售记录，应由实际调度入口确定补扫范围。未验证外部服务或运行调度。

## 当前代码风险

电子首营包装器把非200响应转换为false，调用方按缺证处理；外部失败与真实缺证未在该返回合同中区分。实际误禁售是否发生未验证。

## 来源与冲突

来源为 `RegistrationCheckApiImpl` 代码行为，与 `item_registration_unqualified_record` 表结构一致。未发现与业务人员口径的冲突。

## 维护信息

- 创建时间：2026-06
- 最后验证：2026-09-19
- 验证方式：代码审查
