# price 当期源码风险与历史扫描

2026-09-19已核验23卡。PRICE-011只证明所审监听发送B2B下架，不能推出全系统O2O/B2C永不自动下架；PRICE-010成本按分支与开关选择，不是无条件三级继承；PRICE-012没有固定20%审核门槛。当前全部规则、13篇生命周期和78条未执行矩阵优先于下方历史文字。

## 当期风险处置

下列风险已正式register→identified，责任人待指定。每条可展开为多个源码分支，以关联规则和矩阵为具体复核入口。文档修复不代表生产修复；没有运行或外部投影验证。

- **RISK-PRICE-011-085EC55903CE**（PRICE-011）：比较器合营分支传给 COMMON-PRICE helper 的是当时全部候选 tempItemStoreIdList，而非仅合营子集，混合输入可能扩大比较。该监听器检查源维护价而非真实客户最终售价；下架结果不校验、消息无原子提交，通知不证明下架成功。

- **RISK-PRICE-008-0E88905CADCD**（PRICE-008）：重叠检测是先查后写，未看到该入口显式互斥锁，不能据此证明并发排他。区域字符串 null 或长度不足可能导致异常。add 虽声明事务但 catch 后返回 false，不保证所有异常触发回滚；modify 无事务注解。

- **RISK-PRICE-015-17BA5267EC18**（PRICE-015）：ERP客户级缺三级名称/编码时，insertRelationship 返回失败对象而非抛异常；可能在主表已写或旧关系已删后正常提交。启用查重未见锁，不能保证并发唯一。

- **RISK-PRICE-018-265038387C0D**（PRICE-018）：黑名单DB锁在提交前释放且固定租期，缓存锁失败直接跳过；删Set后加成员不原子。特殊策略只限制请求size。afterCommit发送失败不能回滚已提交DB；门槛监听autoStartup=false且catch吞异常，日志失败Response未检查。

- **RISK-PRICE-007-27288BC73386**（PRICE-007）：5 秒锁无续约且 finally 无所有者令牌比较直接 delete，超时重入可能删除他人锁。DB 事务不包含 Redis/MQ 原子提交；事务内 Redis 与三方 END 消息可能先于提交。自营重新托管命中已删除策略不恢复，END 缺策略还会解引用空记录。比价通知失败被吞，不能宣称重试必补偿。

- **RISK-PRICE-020-278EF2D57777**（PRICE-020）：单价pipeline跳过null商品ID发命令，但按原partition长度取返回，可能错位或越界；Redis/解析异常无本层降级。多价DB分支使用原始类型而单价用actual codeKey，映射到非ERP别名时结果可能不同。

- **RISK-PRICE-019-2C1DE730A29C**（PRICE-019）：savePriceType的写入catch返回失败而不重新抛出/标记rollback，可能提交部分修改；DataX接收分批无整体事务，删除只按erp_pk影响多个展开分支。Web丢弃下游Response再返回成功，不能将HTTP成功等同写入完整。

- **RISK-PRICE-013-31EB71BF2E24**（PRICE-013,PRICE-016）：三方推价副作用重试可能被同价过滤、策略Kafka异步失败未被监听重试捕获、ERP新增策略独立投影完整性（PRICE-013/016）。

- **RISK-PRICE-013-42CE0781BD08**（PRICE-013）：两份 V2 均没有方法事务；DB、Redis、消息分阶段执行。失败后重试因数据库价格已相同，可能跳过此前未完成的缓存/多码/通知，不能视为可靠补偿。pipeline 不提供事务原子性且删除整个 hash 可能移除其他类型。dto 在空判断前已解引用；商品同步标志非0非1时可能绕过托管查询；输入 branchId 取最后商品。

- **RISK-PRICE-022-5104865B34FE**（PRICE-022）：页面字段名minSalePrice可能被误当实际最低挂网价；时间筛选会覆盖用户请求，缺少客户命中条件。外部BaseDO逻辑删除注入与实际SQL未运行验证，不宣称全量“有效策略”已证明。

- **RISK-PRICE-017-5A30AC130B7B**（PRICE-017）：全量getAllStoreItemList缺store_id条件，起点后会扫描其他店铺自营原品；增量单次LIMIT无游标和排序，超过上限或失败窗口移出后不能保证补发。全量无商品时minItemStoreId-1可能空指针。

- **RISK-PRICE-021-5A48BA8BB969**（PRICE-021）：删除忽略受影响行数，成功Response不代表选中记录均已删除；详情会因ES缺失省略商品；仅查主/子记录不证明操作人所属店铺权限，外部权限边界未验证。

- **RISK-PRICE-016-60F72C1E161A**（PRICE-016）：Kafka send未等待future；发送顺序不证明跨Topic/系统到达顺序。删除后查不到原商品时旗标可能不刷新。ERP活动品消息沿用原商品key但payload为活动品ID。固定校验字符串不构成已验证的外部访问控制。

- **RISK-PRICE-012-6433E85A860C**（PRICE-012）：单商品合营参数来源、缺失均价/成本跳过比较、辅助展示上限计算在毛利比例100%时分母为0及批量无整体事务均应专项验证；固定20%和白名单描述是文档误写已纠正，业务实现未修改。

- **RISK-PRICE-007-6D3F73E2FA74**（PRICE-007,PRICE-008,PRICE-015,PRICE-019）：客户策略batchReplace空实现、自营托管重新创建旧策略不恢复、普通失败Response可能部分提交（PRICE-007/008/015/019）。

- **RISK-PRICE-002-6F372FC350BE**（PRICE-002）：空参数放行不等于参数合法，外围入口仍需自己的必填校验。当前文件不足以证明“独立价最高优先级”；旧文档的写表与覆盖价格承诺已移除。

- **RISK-PRICE-011-767497619DEF**（PRICE-011）：B2B成本倒挂下架只是所审入口范围，不证明其他渠道全系统豁免（PRICE-011）。

- **RISK-PRICE-010-7E0F17853750**（PRICE-010）：日志查重 SQL 用 普通等号条件（例如 itself_before_cost_account 与 qry.itselfBeforeCostAccount 参数比较） 比较本级和上级四个金额；事件通常只赋其中一组，另一组 null，SQL null 等值不能匹配，防重效果不能保证。锁含新价，不同新价不互斥。calculateChange 相等时先设 0、随后又可能覆写幅度 null。落库和日志链 catch 吞异常，不能声称每次变更已完整记账。

- **RISK-PRICE-001-7E9FD1291873**（PRICE-001）：申码成功到该 topic 的通用触发约定没有在当前实际调用证据中建立，保留导航/确认待办。托管 END 消息在 DB 事务内发送，外部价格返回、补偿与 DataX 投影均未验证。V2/V3 不是全系统统一价格同步入口。

- **RISK-PRICE-017-83BA67F64AA0**（PRICE-017,PRICE-023）：T+1全量缺店铺过滤、增量单次LIMIT；开放平台V1键类型不匹配及V5异常后空指针（PRICE-017/023）。

- **RISK-PRICE-009-B6E8D19D2DA9**（PRICE-009）：固定价互斥清空分支位置不覆盖正常非空商品列表；群体客户列表 null 时数量检查可空指针；编辑时间段未统一重验起止。锁 5 秒无续约不证明长事务互斥。DB/ES 同步和策略生效仍需运行证据。

- **RISK-PRICE-014-B75191AFD93A**（PRICE-014）：价格区间混合自主/非自营商品遗漏及全入口覆盖（PRICE-014）；源码缺陷推导尚未运行复现。

- **RISK-PRICE-006-BF7AE5F650C8**（PRICE-006）：商品黑名单最终以商品 ID 集合判断；跨店铺混合批次隔离需核验。商品级日期只在两端均存在时判断，店铺级日期访问没有相同空值保护。缓存/Redis 错误不等于自动保留原价。

- **RISK-PRICE-023-C8964B4615A0**（PRICE-023）：V1按erpNo读取Long itemStoreId键；V5异常捕获后使用 data!=null || !data.isEmpty()，data为null仍会空指针。Redis读取在入参校验前，故不能声称参数错误或Redis异常均安全降级。

- **RISK-PRICE-004-D72C14309351**（PRICE-004）：混合不同品牌终端/客户区域的查询批次使用首条参数，调用方需保证批次语义一致。输入对象会被改写。ES 每页 10000，满页且分页开关开启时递归，没有此处可见的总页数硬上限。缺价、跨层异常与输出完整性仍需测试。

- **RISK-PRICE-003-E6ABFCE75602**（PRICE-003）：只审查本地生产配置与Java源码，未连接生产或其他环境。Cursor、队列清理与外部 Hermes 实现不构成已验证补偿；全量过滤已失效记录无法证明清理已有目标行。白名单 catch 事务边界保留风险。

- **RISK-PRICE-014-ED893D526DBD**（PRICE-014）：混合自主定价/非自营批次遗漏结果会被删除分支放大。来源SQL过滤与分支差异、负价格参与、批量SQL大小，以及DB写入后多码同步失败的部分完成风险均待验证；不宣称已运行定时任务。

完整证据与后续入口见[风险跟踪](verification/source-risk-register-2026-09-19.md)。

## 历史扫描原文

以下为原扫描全文的历史引文，仅保留追溯。里面的路径缩写、行号、已验证/已解决措辞、统计与行为断言均属于原时点，不作为当前证据；当前事实以上方规则及2026-09-19审校为准。原始hash另保存在governance/v3.7.0/baseline.json。

> # price 深度扫描冲突与发现
>
> ## 扫描概况
>
> | 维度 | 数量 |
> |---|---|
> | 扫描源文件 | 8 |
> | 扫描行数 | ~8,300 |
> | 新增发现 | 3 open TODO + 3 resolved TODO |
>
> ## 代码证据路径验证
>
> ### 1. 客户定价策略折扣算法（CustPriceStrategyApiImpl）
>
> **源文件**：`jzt-item-cc/.../pricestrategy/service/CustPriceStrategyApiImpl.java`（436 行）
>
> **方法清单**：
> | 方法 | 职责 | 事务 |
> |---|---|---|
> | findCustPriceStrategyById | 主键查询 + 字典填充 | 无 |
> | addCustPriceStrategy | 重叠检测 → 独立定价校验 → insert | @Transactional |
> | initCustPriceStrategy | 三方初始化（itemType=3, priceRule=33, isAllArea=1, custAreaNo="01"） | 无（调用 add） |
> | modifyCustPriceStrategy | 重叠检测 → 独立定价校验 → updateById | 无 |
> | delCustPriceStrategy | deleteById | 无 |
> | batchDelCustPriceStrategy | deleteBatchIds | @Transactional |
> | batchReplaceCustPriceStrategy | **空实现**，直接返回 success | @Transactional |
> | getBottomPrice | 查询 store_bottom_price 表 | 无 |
> | editBottomPrice | 先删后插（delete → insert） | @Transactional |
> | syncCustPriceStrategyToEs | 发送 RocketMQ 消息到 ES | 无 |
>
> **重叠检测算法（checkEditFlag，L230-272）**：
> 1. 按店铺 + 商品类型 + 定价规则查询已有数据
> 2. 对每条已有数据，取客户类型 code 集合与请求集合比较交集
> 3. 若客户类型有交集，再比较区域交集（全国 "01" 与所有区域有交集）
> 4. 区域比较支持省级前缀匹配（substring(0,2)）
> 5. 修改时排除自身记录
>
> ### 2. 商品客户定价策略（ProdPriceStrategyApiImpl）
>
> **源文件**：`jzt-item-cc/.../pricestrategy/service/ProdPriceStrategyApiImpl.java`（~1100 行）
>
> **核心逻辑**：
> - **editProdPriceStrategy**（L122-279）：支持个人客户（TYPE_ONE）和群体客户（TYPE_THREE）两种策略类型
>   - 个人客户：custUnit × itemStoreInfo 笛卡尔积生成明细记录
>   - 群体客户：custLabel/custType/thirdCustType/custArea 组合
>   - 价格托管来源策略禁止人工新增/编辑/结束
> - **validStrategy**（L340-470）：8 项校验
>   - 商品数限制（新增 500 / 编辑 100）
>   - 客户数限制（100）
>   - 挂网价格类型校验（类型加点 0-1000% / 固定价格 >0 / 核算成本价加点 0.01-999.99）
>   - 独立定价校验
> - **saveItemPriceStrategyMain**：主表 + 明细表写入，Redisson 分布式锁（storeId 维度）
> - **endProdPriceStrategy**：设置止期为当前时间，主表原子性检查全部明细结束后才结束主表
> - **importBatchEndItem**：批量结束，最大 1000 条/次，跳过价格托管策略
> - **ES 同步**（`syncProdPriceStrategyFlagToItemES`）：Kafka 发送到 JZZC_ITEM_EXT topic，同步原品 + 活动品
>
> ### 3. 挂网价计算优先级（SalePriceDubboApiImpl.getSalePriceListV5）
>
> **源文件**：`jzt-item-cc/.../pricestrategy/service/SalePriceDubboApiImpl.java`（5571 行）
>
> **V5 完整链路**（L621-881）：
> 1. **活动品前置处理**：活动品 ID 替换为原品 ID 查询价格
> 2. **分类标记**：按店铺分组，区分自营/合营/三方，标记是否查新维护价/客户商品策略
> 3. **核算成本价填充**：传入 ShareCostAccountingMap 或调用 `getCostAccountingPriceMap`
> 4. **品牌终端特殊处理**：isBrandTerminal=1 时直接取固定价格返回
> 5. **ES 策略查询**：`priceSourceHighLevelApi.getMergePriceStategyFromEsV4`
> 6. **客户价格策略合并**：`commonCacheApi.getMemoryCustPriceStrstegyByStoreId`
> 7. **客户过滤**：`filterPriceStrategyEsBOListByCust`
> 8. **排序**：`sorterPriceStrategyEsBOList`（strategyBgType + strategyType 二级排序，updateAt 倒序）
> 9. **价格类型配置填充**：`fillPriceTypeConfigList`
> 10. **按商品拆分**：`getSplitPriceStrategyEsBOMap`
> 11. **取值**：`getAllItemPriceStrategyDtoListV4` → ERP 维护价 / 店铺维护价分开取值
> 12. **最终价计算**：`fillFinalStrategyPrice`（核算成本价加点 > 固定价格 > 价格类型取值，命中即 break）
> 13. **兜底价**：`getMultiBottonPriceMap`（最终价为空或≤0 时，兜底价 = 核算成本价 × (1 + 兜底加成/100)）
> 14. **合营环形加价**：`getHyRoundAddPriceMap`（按公司类型 + 区域匹配单体/连锁加价策略）
>
> **fillFinalStrategyPrice 三种取值模式**（L4266-4405）：
> | 模式 | 条件 | 公式 |
> |---|---|---|
> | 核算成本价加点 | pricePercentages > 0 | 挂网价 = 核算成本价 × (1 + 加点/100)，向上取整2位 |
> | 固定价格 | price > 0 | 挂网价 = price，向上取整2位 |
> | 价格类型取值 | priceRulesCodeKey 存在 | 从 ERP/店铺维护价取值，可叠加 priceTypePercentage |
>
> ### 4. 核算成本价三级继承
>
> **源文件**：`jzt-item-consumer/.../store/api/impl/ItemCostAccountingPriceApiImpl.java`（~220 行）
> **镜像**：`jzt-item-cc/.../pricestrategy/service/SalePriceDubboApiImpl.java`（L1558-1619，相同逻辑）
>
> **calRealShareCostAccountingPrice 决策树**：
> ```
> if 合营商品:
>     if 开启电商ERP → jzzcerpCostAccountingPrice
>     else → costAccountingPrice（本级）
> elif 自营 AND 库存共享 AND 核算成本价共享 AND isShareCostAccounting=1 AND shareCostAccountingPrice>0:
>     if 冷藏品:
>         if 冷藏品共享开关 → shareCostAccountingPrice（上级）
>         else → costAccountingPrice（本级）
>     else → shareCostAccountingPrice（上级）
> else → costAccountingPrice（本级）
> ```
>
> **getCostAccountingPrice**（单商品，L2090-2114）：
> 优先取 `getUpCostAccounting`（上级核算成本价），为空则取 `getErpPrice`（本级 ERP 核算成本价）。
>
> ### 5. 核算成本价变更链路
>
> **CostAccountPriceSendListener**（200 行）：
> - Topic：`COST_ACCOUNT_PRICE_SEND`，单线程，最大重试 4 次
> - 写入 `item_real_cost_account_price_record` 表
> - Redisson 分布式锁（key: `ITEM_LOCK_SYNC_THIRD_FROM_OPEN_<itemStoreId>_<costAccounting>`）5 秒超时
> - 防重校验：`queryLatestInfo` 查询最近记录
> - 区分本级变更（itselfBefore/AfterCostAccount）和上级变更（upBefore/AfterCostAccount）
>
> **CostAccountingPriceRealChangeListener**（150 行）：
> - Topic：`COSTACCOUNTINGPRICE_REAL_CHANGE_TOPIC`，单线程，最大重试 5 次
> - 调用 `getCompareCostAccountAndSalePriceMap` 比较核算成本价与销售价
> - 销售价 < 核算成本价 → B2B 渠道自动下架（`StopReasonEnum.SALES_PRICE_IS_LOWER_THAN_ACCOUNTING_COST_PRICE`）
> - 钉钉通知：采购人 + 采购主管（通过 ErpCenterWebApi.getHrStaffId 获取）
>
> ### 6. 价格区间（item_daily_price_range）
>
> **表结构**：`ItemDailyPriceRangeDO`（jzt-item-consumer，60 行）
> | 字段 | 含义 |
> |---|---|
> | price_range_id | 主键 |
> | item_store_id | 商品 ID |
> | item_id | 标品 ID |
> | price_type | 1=最低价，2=最高价 |
> | price | 价格 |
>
> **Mapper XML**（104 行）：
> | 操作 | 说明 |
> |---|---|
> | batchUpdatePrice | UPSERT（INSERT ON DUPLICATE KEY UPDATE） |
> | getDailyPriceByItemStoreIds | CASE WHEN 聚合 min/max |
> | selectDailyPriceInfoDTOList | 多表 JOIN（排除赠品、不可售） |
> | deleteByItemStoreIds | 物理删除 |
> | batchDeleteByItemStoreIds | 逻辑删除 |
>
> **写入入口**：
> 1. `SalePriceDubboApiImpl` L4534-4567：calculusPrice 路径，检测变更后写入 + 一品多码同步
> 2. `SalePriceDubboApiImpl` L4593-4617：updateDailyRangePrice（DataX 触发）
> 3. `ItemDailyPriceRangeHandler`：一品多码 create/update/physicalDel
>
> ## 代码风险
>
> ### RISK-001：CostAccountingPriceRealChangeListener 仅下架 B2B 渠道
> - **位置**：`CostAccountingPriceRealChangeListener.java` L104
> - **现象**：`distributionChannels` 硬编码 `["btwob"]`
> - **影响**：核算成本价涨价后，O2O/B2C 渠道商品不会自动下架
> - **级别**：P1 — 需业务确认是否应全渠道下架
>
> ### RISK-002：batchReplaceCustPriceStrategy 空实现
> - **位置**：`CustPriceStrategyApiImpl.java` L318-322
> - **现象**：方法标注 @Transactional 但直接返回 success
> - **影响**：调用方可能误以为批量替换成功
> - **级别**：P2
>
> ### RISK-003：CostAccountPriceSendListener 锁超时仅 5 秒
> - **位置**：`CostAccountPriceSendListener.java` L144
> - **现象**：`lock.tryLock(10, 5, TimeUnit.SECONDS)` — 锁自动释放 5 秒
> - **影响**：如果 insert 操作慢（网络抖动），锁已释放可能导致并发写入重复记录
> - **级别**：P2
>
> ## 规则卡完整性
>
> | 规则 | 源码路径已验证 | 逻辑已核验 | 备注 |
> |---|---|---|---|
> | PRICE-004 最终售价优先级 | ✅ SalePriceDubboApiImpl | ✅ V5 链路完整 | 三级取值 + 兜底 + 环形加价 |
> | PRICE-005 兜底价 | ✅ CustPriceStrategyApiImpl | ✅ getMultiBottonPriceMap | 兜底价 = 核算成本价 × (1+加成/100) |
> | PRICE-008 客户定价策略校验 | ✅ CustPriceStrategyApiImpl | ✅ checkEditFlag | 客户类型+区域交集检测 |
> | PRICE-009 商品客户定价策略互斥 | ✅ ProdPriceStrategyApiImpl | ✅ validStrategy | 三种挂网价类型互斥 |
> | PRICE-010 核算成本价三级继承 | ✅ ItemCostAccountingPriceApiImpl | ✅ 决策树完整 | 合营/自营/默认三条路径 |
> | PRICE-011 低于核算成本价下架 | ✅ CostAccountingPriceRealChangeListener | ⚠️ 仅 B2B 渠道 | 见 RISK-001 |
> | PRICE-014 价格区间 | ✅ ItemDailyPriceRangeMapper.xml | ✅ min/max UPSERT | 不区分经营模式 |
> | PRICE-022 涨价监控 | ✅ ItemCostAccountPriceApiImpl | ✅ 周数据 + 策略数 + 库存 | queryList 方法 |
