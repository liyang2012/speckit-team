# SS-SHELF-001 上下架校验入口与渠道状态写入边界

## 状态

有效；2026-09-20 局部复核首段业务主题，其余未变化源码结论沿用 2026-09-19 审校；运行效果未验证。

## 规则

商品上下架要区分兼容委派入口、上架校验入口和渠道状态写入入口；不能把这些入口视为同一个事务或同一套门禁。

`ItemStoreInfoApi.updateShelfStatus` 已标记 Deprecated(since=20260908)，实现直接委托 `ItemOperationThirdStoreInfoApiImpl.updateShelfStatus`。推荐的 `checkAndUpdateShelfStatus` 在目标为 PUT_ON(3) 且渠道包含 btwob 时调用 CC `putOnCheckV2`，只将 validIds 交给写入方法；空 validIds 返回成功但没有上架。其他情况直接委托。不能由此推断所有调用路径均经过完整校验。

写入方法依次组装/批量写渠道状态、渠道日志、商品变更日志，调用日志 ES 发送，写操作人/时间，再按 B2B 条件调用诊所、比价、灯塔和后置操作消息。该方法的 `@Transactional` **当前已注释**；这些步骤不构成源码所保证的单一事务。

### 门禁决策表

| 场景 | 入口判定 | 当前结果 |
|---|---|---|
| B2B PUT_ON | putOnCheckV2 返回非空 validIds | 用过滤后 IDs 委托写入，写入端再排除特管不可见/指定人员开票 |
| B2B PUT_ON 全部无效 | validIds 为空 | 返回成功，无上架写入 |
| V2 自营售价低于成本 | 返回提示，移出 valid 的调用已注释 | 单靠该项不拦截；V3/自动恢复行为见 SS008 |
| 非 B2B 或非 PUT_ON | 不调用该前置 V2 | 委托写入，不代表绕过所有其他调用方条件 |
| 新建 ZYT 渠道 | 写入端覆写待上架 | 见 SS006，请求对象也被修改 |

### 动态开关与配置依赖

| 配置 Key | 源码默认值 | 生效条件 | 影响 | 证据引用 |
|---|---|---|---|---|
| `versionFlag.putOnItemStoreFlag` | `true` | V2、B2B、自营 | 核算成本为0/缺失及店铺兜底策略缺失时加入阻断集合；不是低于成本比较的总开关 | `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemStoreInfoApiImpl.java` |

实际运行值未读取。删除历史表内不能由该入口证明的 ES索引/证照缓存配置。

## 适用范围

包含推荐校验与状态写入的当前调用边界；全量调用者覆盖、审核链、异步投影和运行完成度不由本卡保证。

## 必要结果

按实际路径核对渠道表、日志及操作信息；ES/MQ调用表示尝试发送，不能直接认定消费成功或所有投影已一致。

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemStoreInfoApiImpl.java`
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/store/api/ItemStoreInfoApi.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/third/store/service/ItemOperationThirdStoreInfoApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/change/service/ItemChangeLogApiImpl.java`

## 验证案例

分别验证全无效、部分有效、非B2B、V2售价低于成本、写入中间步骤异常及新建ZYT多渠道请求。均为待执行场景。

## 异常与补偿

写入异常被包装为 RuntimeException；由于该入口无有效事务注解，不能承诺先前写入回滚，发送也不等待下游完成。

## 当前代码风险

入口迁移未证明全部完成；V2成本提示与V3拦截有差异。新建ZYT污染共享QO及写入部分成功须运行核验。

## 来源与冲突

- 以当前源码为现状依据；未提供独立业务口径。
- 历史文档与实现不符处已纠正，原文保存在 v3.7.0 基线。源码风险保留，不据文档治理认定业务验收通过。

## 维护信息

- 最后核验：2026-09-20（局部复核范围见状态）
- 关联规则：`SS-SHELF-002`（渠道级状态）、`SS-SHELF-005`（自动归类）、`SS-SHELF-007`（店铺/证照门禁）、`SS-SHELF-008`（核算成本价门禁）
- 关联需求：无
