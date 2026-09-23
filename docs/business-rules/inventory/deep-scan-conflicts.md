# inventory 当期源码风险与历史扫描

2026-09-19已核验6卡。AMS相等版本仍处理、5秒锁及catch返回不保证幂等/回滚；预售扣减和回退两把不同固定锁，realStorageSync未实现；60天等级边界、自赋值上上级ID、Redis初始化筛选差异均保留。历史报告的实体字段不是物理DDL，未连接数据库查表；不能沿用“未发现冲突/19案例”作为本轮结论，当前矩阵15条未执行。

## 当期风险处置

下列风险已正式register→identified，责任人待指定。每条可展开为多个源码分支，以关联规则和矩阵为具体复核入口。文档修复不代表生产修复；没有运行或外部投影验证。

- **RISK-INV-STOCK-006-1E2A82107144**（INV-STOCK-006）：扣减/回退锁不同且仅有5秒租约；主流程逐条读改写，不能据锁存在证明异类操作并发安全。realStorageSync 未实现。源码风险保留开放，本轮未连接中间件。

- **RISK-INV-STOCK-001-3DA696A90927**（INV-STOCK-001）：5 秒锁租约、相同版本重复处理及失败后成功返回均是当前源码边界。应通过失败日志、指标、两类 AMS 表和实际投影对账验证；本轮不修改该实现，运行与并发风险待专项验证。

- **RISK-INV-STOCK-006-7B8157FEF872**（INV-STOCK-006）：锁 | 同类操作使用固定锁；异类并发和租约超时效果未验证

- **RISK-INV-STOCK-002-837A7849FDA1**（INV-STOCK-002）：当前 `o.setSupupsItemStoreId(o.getSupupsItemStoreId())` 是自赋值，不能据此证明上上级商品 ID 已由预取结果补齐；本轮记录源码风险，不修改业务实现。

- **RISK-INV-STOCK-004-8F41B49FA541**（INV-STOCK-004）：MQ | 提交后尝试发送库存变更；消费结果未验证

- **RISK-INV-STOCK-004-9F1060F53DB0**（INV-STOCK-004）：清零接口信任调用方提供的 ID 范围；无汇总行时跳过库存更新。Redis 初始化的计数条件包含 reservation_storage>0，而分页 SQL 未含该条件，扫描覆盖效果需专项验证。

- **RISK-INV-STOCK-003-CEA7D20BC935**（INV-STOCK-003）：无命中分支时源码没有显式清除旧 saleInventoryReason；是否存在对象复用需结合调用场景验证。配置、缓存时效和运行效果本轮未验证。

- **RISK-INV-STOCK-005-D7CF90ED9A88**（INV-STOCK-005）：60 天落入缺货分支是当前代码边界。是否符合业务预期需另行确认；本次仅准确记录，不自动修复枚举或把风险标为解决。

完整证据与后续入口见[风险跟踪](verification/source-risk-register-2026-09-19.md)。

## 历史扫描原文

以下为原扫描全文的历史引文，仅保留追溯。里面的路径缩写、行号、已验证/已解决措辞、统计与行为断言均属于原时点，不作为当前证据；当前事实以上方规则及2026-09-19审校为准。原始hash另保存在governance/v3.7.0/baseline.json。

> # inventory — 深度扫描冲突报告
>
> 生成时间：2026-06-22
> 扫描范围：jzt-item-cc（StorageWarningStrategyApiImpl）、jzt-item-consumer（ItemJzzcerpStoragePriceDO）
> 扫描文档：6 条规则卡、3 个生命周期文档
>
> ## 冲突摘要
>
> 本次深度扫描未发现代码行为与规则卡之间的实质性冲突。验证案例已有 19 条。
>
> ## 库存预警策略完整分析
>
> ### StorageWarningStrategyApiImpl（468 行）
>
> | 方法 | 功能 | 核心逻辑 |
> |---|---|---|
> | getStorageWarningStrategyList | 分页查询策略列表 | 按 storeId 过滤，按 createTime 降序 |
> | getStorageWarningItemList | 查询策略关联商品 | 关联 itemStoreFileApi 获取主图 |
> | saveStorageWarningStrategy | 保存策略 | warningItemType=1 全部商品（唯一性检查），=2 指定商品（先删后插 ref） |
> | deleteStorageWarningStrategy | 删除策略 | 同时删除策略和关联 ref |
> | getNeedWarningList | 查询需预警商品 | 4 步：查策略→优先级过滤→不可售排除→库存比较 |
> | itemStorageWarningStrategyInfo | 站内信/短信推送配置 | 按 storeId 聚合推送方式 |
> | getStoreWarningNumber | 预警商品数量 | 调用 itemStoreInfoMapper.findWarningItemStoreCount |
> | updateLastExecuteTime | 更新执行时间 | 批量更新 |
>
> ### getNeedWarningList 4 步预警逻辑
>
> 1. **策略查询与优先级**：店铺级 + 商品级 → 商品级覆盖店铺级
> 2. **不可售排除**：标品不可售（itemIds）+ 商品不可售（itemStoreIds）→ 索引查询后 Java 过滤
> 3. **库存查询**：
>    - 合营(business_model=2) + 电商ERP开启 → `getErpDsStorageByItemStoreIds`（查 item_jzzcerp_storage_price）
>    - 其他 → 流通ERP库存 = 实际库存 - 特殊保有量 - 普通保有量
> 4. **预警比较**：ERP 库存 > 预警数量 → 剔除；ERP 库存 ≤ 预警数量 → 保留并返回库存值
>
> ## item_jzzcerp_storage_price 表结构
>
> | 字段 | 类型 | 说明 |
> |---|---|---|
> | item_jzzcerp_storage_price_id | BIGINT PK AUTO | 主键 |
> | store_id | BIGINT | 店铺 ID |
> | item_store_id | BIGINT | 店铺商品 ID |
> | branch_id | VARCHAR | 分公司标识 |
> | erp_no | VARCHAR | ERP 商品编码 |
> | storage_number | DECIMAL | 库存 |
> | cost_accounting | DECIMAL | 核算成本价 |
> | io_id | VARCHAR | 库存组织 ID |
> | io_name | VARCHAR | 库存组织名称 |
> | un_available_quantity | DECIMAL | 不可用数量 |
> | locking_quantity | DECIMAL | 预占库存 |
>
> ## 代码证据路径验证
>
> 继承自正式目录的路径验证结果，所有路径保持有效。新增：
>
> | 路径 | 扫描内容 | 状态 |
> |---|---|---|
> | `item2/jzt-item-cc/.../storage/service/StorageWarningStrategyApiImpl.java` | 预警策略完整分析 | 存在 |
> | `jzt-item-consumer/.../storage/entity/ItemJzzcerpStoragePriceDO.java` | 电商ERP库存表结构 | 存在 |
>
> ## 规则卡结构完整性
>
> 6 条规则卡均包含 v1 标准的全部 9 个必要节。
