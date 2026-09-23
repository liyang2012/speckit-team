# category-brand-tag 深度扫描冲突与发现

扫描日期: 2026-06-22
扫描范围: 8 分类体系边界、动态标签 SQL 生成安全性、字典双缓存一致性

---

## DSC-CBT-001: 动态标签 SQL 生成——属性规则缺少数值校验

**状态**: `confirmed-risk`
**优先级**: P1
**影响范围**: 动态标签 SQL 注入防护

**发现**:
- `ItemActiveTagApiImpl`（jzt-item-consumer, 409 行）实现动态标签规则 SQL 生成
- `checkRuleData()`（L243-267）对数据规则做严格校验：field/operators/connector 枚举白名单 + ruleData 正则 `-?\d+(\.\d+)?`
- `checkAttrRuleData()`（L385-406）对属性规则仅校验 field/operators/connector 枚举白名单，**未对 ruleData 做数值正则校验**
- `generateAttributeRuleSQL()`（L348-380）将 ruleData 直接拼接到 SQL：
  - `is_on_shelf` 字段加单引号：`field operator 'ruleData'`
  - `in` 操作符加括号：`field in (ruleData)`
  - 其他：`field operator ruleData`
- 枚举白名单（ActiveTagAttributeRuleFieldEnum + ActiveTagAttributeRuleFieldEnum.checkOperation）限制了 field 和 operator 范围

**风险**: 虽然 field 和 operator 受枚举白名单限制，但 ruleData 未做数值校验（与数据规则不同），理论上可注入非法值。实际风险取决于规则数据来源（DB 存储而非用户实时输入）和监控表查询权限。

**源码证据**:
- `jzt-item-consumer/.../activeTag/service/ItemActiveTagApiImpl.java` L348-406

---

## DSC-CBT-002: fullTagRuleSql V1 storeScope 拼接存在 SQL 风险

**状态**: `confirmed-risk`
**优先级**: P2
**影响范围**: 动态标签 SQL 拼接安全性

**发现**:
- `fullTagRuleSql()`（V1, L75-83）：storeScope 经正则 `^\d+(,\d+)*$` 校验后直接拼接到 SQL
- 正则确保了纯数字+逗号格式，阻止了直接注入
- 但 `storeType`（L62-73）和 `businessModel`（L90-92）仅做枚举包含检查后直接 append 数值

**评估**: 数值类型字段 + 枚举白名单验证，实际注入风险低。但拼接模式不符合参数化查询最佳实践。

**源码证据**:
- `jzt-item-consumer/.../activeTag/service/ItemActiveTagApiImpl.java` L62-93

---

## DSC-CBT-003: 动态标签 V1/V2 双版本共存

**状态**: `open`
**优先级**: P2
**影响范围**: 动态标签维护一致性

**发现**:
- `fullTagRuleSql()`（V1, L40-145）：单组规则，直接拼接所有条件
- `fullTagRuleSqlV2()`（V2, L148-210）：多组规则（ruleGroupNo 分组），支持交集/并集（groupType 1/2）
- `ItemActiveTagRelationInfoListener`（L248-253）和 `ItemActiveTagRelationInfoV2Listener`（L249-252）分别调用 V2
- 两个 Listener 都保留了 V1 的回退路径（L466-472 / L549-555）
- V2 引入了 BITMAP_SIZE=200000 优化（V2Listener L358），V1 无此优化

**源码证据**:
- `jzt-item-consumer/.../activeTag/service/ItemActiveTagApiImpl.java` L40-210
- `jzt-item-consumer/.../ItemActiveTagRelationInfoListener.java` L248-253, L466-472
- `jzt-item-consumer/.../ItemActiveTagRelationInfoV2Listener.java` L249-252, L549-555

---

## DSC-CBT-004: ItemTagRefByRuleListener 规则圈选依赖 Redis 缓存标记

**状态**: `open`
**优先级**: P2
**影响范围**: 规则标签绑定可靠性

**发现**:
- `ItemTagRefByRuleListener`（126 行）消费 `ITEM_TAG_REF_BY_RULE_TOPIC`
- 分页查询 `itemBaseDataMonitorYesterdayMapper.getItemStroeDataMonitorList`（每页 1000 条）
- 查询完成后删除 Redis 缓存 key（`ITEM_TAG_REF_BY_RULE + storeId + tagId`）
- 16 次重试，enableMsgTrace=false（无消息轨迹追踪）
- 异常时 catch + log.error 后仍删除 Redis key（finally 块 L119-123）

**风险**: enableMsgTrace=false 增加排查难度；finally 块在异常时也删除 Redis key，可能导致未完成圈选的数据丢失。

**源码证据**:
- `jzt-item-consumer/.../ItemTagRefByRuleListener.java` L39-125

---

## DSC-CBT-005: 8 分类体系表结构验证

**状态**: `resolved`
**优先级**: P0
**影响范围**: 分类体系完整性

**发现**: README 声明的 8 分类体系（品牌/挂网平台/挂网店铺/经营简码/税务/标签/手动标签/动态标签）与系统入口表、规则索引一一对应。Dubbo API 入口全部在 jzt-item-cc 和 jzt-item-consumer 中确认存在。

**源码证据**:
- `BrandApiImpl`（jzt-item-cc L55）
- `SaleClassifyDubboApiImpl`（jzt-item-cc L56）
- `ItemActiveTagApiImpl`（jzt-item-cc L58 + jzt-item-consumer L34）
- `DictitemDubboApiImpl`（jzt-item-cc L64 + jzt-item-consumer L30）

---

## 规则卡 9 节完整性

| 节 | 状态 | 备注 |
|---|---|---|
| 规则定义 | OK | 6 条规则均有明确定义 |
| 触发条件 | OK | 分类/品牌/标签触发条件完整 |
| 前置校验 | OK | 枚举白名单校验覆盖 |
| 执行步骤 | OK | CRUD + MQ 投影链路清晰 |
| 后置副作用 | OK | MQ 同步 ES/Redis 已覆盖 |
| 异常处理 | PARTIAL | ItemTagRefByRuleListener enableMsgTrace=false |
| 并发控制 | OK | 单线程消费者 |
| 幂等性 | PARTIAL | Redis 缓存删除在 finally 中，异常时也可能清除 |
| 数据一致性 | OK | 字典双缓存（内存+Redis）策略已覆盖 |
