# QC-MED-001 医保三级类型与区域交叉去重

## 规则

医保价格配置按国家医保(type=1)、平台地方医保(type=2)、门店医保(type=3)三级类型维护。国家/平台地方按基本码、门店类型按 itemStoreId 隔离；导入对已有/本批记录查重，页面仅检查每个外层提交组内部的地区重叠；区域匹配使用 `startsWith` 前缀匹配。覆盖导入时先删除已有重叠区域再插入新数据。

## 状态

已验证。基于 `ItemMedicalInsuranceSettingApiImpl` 代码确认。

## 适用范围

医保价格配置按国家医保(type=1)、平台地方医保(type=2)、门店医保(type=3)三级类型维护。国家/平台地方按基本码、门店类型按 itemStoreId 隔离；导入对已有/本批记录查重，页面仅检查每个外层提交组内部的地区重叠。

| 类型 | 编码 | 缓存 Key 维度 | 已核验入口约束 |
|---|---|---|---|
| 国家医保 | 1 | baseNo | 导入 checkData 拒绝列表或已有数据中重复的 baseNo；页面编辑不复用此检查 |
| 平台地方医保 | 2 | baseNo | 区域不重叠 |
| 门店医保 | 3 | itemStoreId | 门店维度独立 |
| 组合删除 | 4 | - | 同时删除 type=2 和 3 |

## 必要结果

| 表面 | 必须成立的结果 |
|---|---|
| DB `item_medical_insurance_setting` | 按具体入口验收导入去重或页面提交组内去重；覆盖导入先删交叉旧记录再插入，不宣称数据库唯一性 |
| Redis 缓存 | 普通保存 pipeline 删除并重建，删除操作失效；覆盖导入发送另一路 MQ |
| ES | `ItemMedicalAreaEsEvent` 提供区域投影通知，Kafka确认与最终ES字段需独立运行证据 |
| 一品多码 | 店铺类型(3)的普通保存/删除发起活动品同步，不能推广到所有类型与导入入口 |

### 区域处理

- 区域匹配使用 `startsWith` 前缀匹配（如 "42" 与 "4201" 视为重叠）
- 默认区域：源码固定省级编码列表（`11;12;13;15;14;21;22;23;31;32;33;34;35;36;37;41;42;43;44;45;46;50;51;52;53;54;61;62;63;64;65;71;81;82`）
- 覆盖导入（`saveBatchMedicalInsuranceWithOverride`）：删除已有重叠区域后再插入

### 数据校验

| 校验项 | 规则 |
|---|---|
| 医保价格 | 导入允许为空；非空须正数、最多 7 位整数与 2 位小数，并在 0.01 至 99999999.99 比较界限内 |
| 医保分类 | 导入允许为空；非空输入须为甲类/乙类，随后转编码1/2 |
| 国家医保重复检查 | 导入 checkData 对 type=1 的列表内或已有 baseNo 重复直接拒绝，不是所有写入口或数据库约束 |
| Excel 导入行数 | <= 1000 行 |

页面 `saveOrupdateMedicalInsurance` 检查外层列表和 type 非空，回填子项身份/type/默认地区，再做每个提交组内的区域重复检查；不调用导入的 `checkData/checkStoreData`，没有同样的价格、分类、基本码存在性或国家医保单行门禁。非空价格的七位整数正则先于比较上限，故 `99999999.99` 仍会被导入正则拒绝；这些字段是源码常量，不是已核验的运行配置。

### 防重提交

仅页面保存的 SYS 用户使用全局锁 key，SALE 用户按 storeId 使用锁 key，5秒过期；其他客户端类型不进入这两个分支。锁明确返回false才拒绝，不排队；Redis异常时 `dulpLock` 保留true继续，不能承诺无重复写入。

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/medicalInsurance/service/ItemMedicalInsuranceSettingApiImpl.java`：核心实现
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/medicalInsurance/controller/ItemMedicalInsuranceSettingController.java`：默认全国区域
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/medicalInsurance/Enum/MedicalInsuranceTypeEnum.java`：三级类型枚举
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/medicalInsurance/Enum/MedicalInsuranceClassEnum.java`：甲/乙类枚举

## 验证案例

| 场景 | 预期 |
|---|---|
| 国家医保 type=1 导入新增，baseNo 已有记录 | checkData拒绝；页面差量编辑按medicalId处理，不复用导入单行门禁 |
| 地方医保 type=2 区域 "42"，新增 "4201" | 检测到重叠，按模式处理 |
| 覆盖导入区域 "42" 已有 "4201" | 删除 "4201" 记录后插入 "42" |
| 5 秒内重复提交 | 仅SYS/SALE页面锁明确false时拒绝；Redis异常可放行，导入不继承该锁 |
| 删除 type=4 | 同时删除 type=2 和 type=3 的记录 |
| 保存后 ES 验收 | 需消费与查询证据确认医保区域字段，发出 MQ 不等于已更新 |

## 异常与补偿

防重锁 5 秒过期后自动释放，setIfAbsent 明确 false 时拒绝；dulpLock 捕获 Redis 异常后保留默认 true，不能视为锁一定生效。普通保存先执行 DB 操作再 MQ/cache；覆盖导入先删重叠记录再插入，方法无事务注解且捕获异常返回失败，存在部分完成风险。店铺保存中的活动品同步异常只记日志，不能据此承诺自动补偿或最终一致。

## 当前代码风险

覆盖导入先删后插且没有整体事务，异常被捕获后返回失败；Redis锁异常默认放行。存在部分完成和并发放行边界，实际受影响数据未验证。

## 来源与冲突

来源为当前 Controller、CC实现及类型枚举。区域去重实际使用双向startsWith；未取得业务人员对设计意图的额外确认。本轮将导入与页面编辑门禁分开，不用旧概述覆盖源码差异。

## 维护信息

- 创建时间：2026-06
- 最后验证：2026-09-19
- 验证方式：代码审查
