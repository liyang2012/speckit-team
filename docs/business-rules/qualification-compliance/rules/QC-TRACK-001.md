# QC-TRACK-001 三方中西成药追溯码强制要求与无码自动下架

## 规则

三方门店已上架的B2B中西成药商品必须具备追溯码标识。系统禁止将此类商品的追溯码标识改为"无"。自定义追溯码标识优先于ERP电子监管码；当ERP同步标志为1时，回退到ERP数据源并删除自定义记录。无追溯码的三方中西成药商品自动下架。

## 状态

已验证。基于 `ItemStoreInfoTrackingApiImpl` 代码确认。

## 适用范围

三方中西成药追溯码强制校验适用于同时满足以下条件的商品：
1. 三方门店（`store_type = 4`）
2. 已上架 B2B 渠道
3. 中西成药分类（itemClassifyNo=A）

## 必要结果

| 表面 | 必须成立的结果 |
|---|---|
| 追溯码标识 | 自定义标识（`item_store_info_tracking`）优先于 ERP 电子监管码 |
| 三方中西成药商品 | 不允许将追溯码标识改为"无" |
| 自动下架 | 无追溯码的三方中西成药商品自动下架，StopReason: `ITEM_NO_TRACE_CODE_MARK` |
| 活动品同步 | 追溯码标识传播至所有活动品 |
| ES 通知 | 自营计算可发 Kafka JZZC_ITEM_EXT；三方计算发送 ItemThirdBasicInfoSyncEvent，不能把通知视为 ES 已可见 |

### 追溯码数据来源与优先级

| 优先级 | 数据源 | 表 | 值含义 |
|---|---|---|---|
| 1（最高） | 自定义标识 | `item_store_info_tracking` | trackingCodeFlag: 0=无, 1=有 |
| 2 | ERP 电子监管码 | `item_store_info_ext` | is_electronicmonitoring: 1/13/14=有 |

当 `syncErpTrackingCodeFlag = 1` 时，ERP 为唯一数据源，自定义记录被删除。

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/trackingcode/service/ItemStoreInfoTrackingApiImpl.java`：三方中西成药追溯码校验（163 行）、无码自动下架（596 行）
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/trackingcode/api/ItemStoreInfoTrackingApi.java`：Dubbo 接口
- `item2/jzt-item-cc/jzt-item-infra/src/main/java/com/jzt/zhcai/item/trackingcode/entity/ItemStoreInfoTrackingDO.java`：实体定义

- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/trackingcode/ItemStoreInfoTrackingMapper.xml`：本次复核补充证据
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/store/ItemStoreInfoMapper.xml`：本次复核补充证据

## 验证案例

| 场景 | 预期 |
|---|---|
| 三方中西成药商品设置追溯码为"无" | 校验拦截，不允许修改 |
| 三方中西成药商品无追溯码且已上架 B2B | 自动下架，StopReason=ITEM_NO_TRACE_CODE_MARK |
| 设置 syncErpTrackingCodeFlag=1 | 删除自定义记录，回退 ERP 数据源 |
| 活动品追溯码同步 | 标识传播至所有关联活动品 |
| 自营商品无追溯码 | 不触发自动下架 |
| ES 查询追溯码字段 | 按经营模式核对相应消费与 ES 字段；发送成功不足以确认 |

## 异常与补偿

批量保存循环直接校验：三方、关闭 ERP 同步、追溯码为无、A 类、B2B 已上架同时成立时返回失败；并非逐条调用 validateTrackingCodeUpdate。ERP 同步追溯码标识后删除自定义记录是幂等操作。自营计算路径不调用 takeDownItems。三方下架方法捕获并记录异常且不检查返回成功标志，因此调用成功或日志不能证明实际下架；需要核验状态与投影。

## 当前代码风险

takeDownItems 捕获异常且不检查 updateShelfStatus 的业务返回，后续通知可继续；未有运行证据时不能把调用或日志认作已下架。

## 来源与冲突

来源为 `ItemStoreInfoTrackingApiImpl` 代码行为。自定义标识优先级高于 ERP 是设计意图，与代码一致。

## 维护信息

- 创建时间：2026-06
- 最后验证：2026-09-19
- 验证方式：代码审查
