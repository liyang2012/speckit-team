> 历史扫描存档，非本轮事实。当前规则与审校报告优先。

# product-master-data — 深度扫描冲突报告

生成时间：2026-06-22
扫描范围：jzt-item-consumer、jzt-item-cc、jzt-item-web
扫描文档：6 条规则卡、4 个生命周期文档

## 冲突摘要

本次深度扫描未发现代码行为与规则卡之间的实质性冲突。3 个开放 TODO 均有部分证据但未完全闭合。

## ItemStoreInfoMapper.xml SQL 统计

| 类型 | 数量 | 说明 |
|---|---|---|
| select | 15 | 包括 selectByItemStoreId、selectFullItemStoreInfoByItemStoreId、getProdNoVersionQuery 等 |
| insert | 0 | INSERT 操作通过 MyBatis-Plus 自动生成，不在 XML 中 |
| update | 10 | 包括 updateByIdAll、batchUpdateStoreInfoDO、batchUpdateActive、batchRecycleBinRecovery 等 |
| delete | 1 | physicalDel（物理删除） |

### 版本相关查询

- `getProdNoVersionQuery`：通过 `base_no + item_version` 联合查询 item_store_id
- `getSourceInfoByProdNoVersion`：查询完整门店商品信息，含 item_version 字段
- `selectBasicInfoByItemStoreIds`：批量查询基础信息，含 item_version 字段

## is_default_version 使用场景

| 位置 | 用法 | 说明 |
|---|---|---|
| `ItemBaseInfoDubboApiImpl` L1367 | `queryWrapper.eq("is_default_version", 1)` | 分页查询默认过滤只查默认版本 |
| `ItemStoreForbidApiImpl` L246 | 注释引用 | 获取 itemId 时参考默认版本 |
| `getProdNoVersionQuery` XML | `base_no + item_version` 条件 | 联合版本查询 |

## 门店商品创建链路（部分确认）

1. **申码阶段**：`ItemSalesApplyApiImpl` 组装 `SalesApplyToErpEvent` 发送到 ERP
2. **ERP 回执**：经 MQ 回调（`SalesApplyToErpRocketService`）
3. **门店商品创建**：INSERT 通过 MyBatis-Plus 自动生成，不走 Mapper XML
4. **待确认**：ERP 回执 Listener 到 `storeInfoMapper.insert()` 的完整调用链

## 代码证据路径验证

继承自正式目录的路径验证结果，所有路径保持有效。

## 规则卡结构完整性

6 条规则卡均包含 v1 标准的全部 9 个必要节。

## 扫描方法

1. grep 统计 ItemStoreInfoMapper.xml 的 select/insert/update/delete 标签
2. grep 搜索 is_default_version 和 item_version 的全部使用位置
3. 读取 ItemSalesApplyApiImpl 前 300 行，分析申码到 ERP 的完整链路
4. 确认 INSERT 操作不在 Mapper XML 中
