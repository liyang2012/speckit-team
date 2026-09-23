# category-brand-tag 影响报告

扫描日期: 2026-06-22

---

## 扫描统计

| 维度 | 数量 |
|---|---|
| 源码路径（paths） | 10 |
| 核心符号（symbols） | 12 |
| 数据库表（tables） | 18 |
| MQ Topic（topics） | 8 |
| 入口（entrypoints） | 21 |

---

## 源码路径

| 仓库 | 路径 | 扫描范围 |
|---|---|---|
| jzt-item-cc | `brand/sercive/BrandApiImpl.java` | 品牌 API 实现 |
| jzt-item-cc | `saleclassify/service/SaleClassifyDubboApiImpl.java` | 挂网分类 API |
| jzt-item-cc | `activeTag/service/ItemActiveTagApiImpl.java` | 动态标签 API（CC 侧） |
| jzt-item-cc | `dictitem/service/DictitemDubboApiImpl.java` | 字典 API（CC 侧） |
| jzt-item-consumer | `activeTag/service/ItemActiveTagApiImpl.java` (409 行) | 动态标签 SQL 生成（完整读取） |
| jzt-item-consumer | `dictitem/service/DictitemDubboApiImpl.java` | 字典 API（Consumer 侧） |
| jzt-item-consumer | `ItemTagRefByRuleListener.java` (126 行) | 规则圈选（完整读取） |
| jzt-item-consumer | `ItemActiveTagRelationInfoListener.java` | 动态标签关系 V1 |
| jzt-item-consumer | `ItemActiveTagRelationInfoV2Listener.java` | 动态标签关系 V2 |
| item-front-server | `ItemSaleClassifyServiceImpl.java` + `JspClassifyServiceImpl.java` | 前台分类查询 |

---

## 核心符号

| 符号 | 类型 | 职责 |
|---|---|---|
| `BrandApiImpl` | Class | 品牌层级树管理 |
| `SaleClassifyDubboApiImpl` | Class | 挂网分类树管理 |
| `ItemActiveTagApiImpl`（consumer） | Class | 动态标签 SQL 生成（fullTagRuleSql/V2） |
| `DictitemDubboApiImpl` | Class | 字典双缓存管理 |
| `ItemTagRefByRuleListener` | Class | 规则标签绑定消费 |
| `ItemActiveTagRelationInfoListener` | Class | 动态标签关系处理 |
| `ItemActiveTagRelationInfoV2Listener` | Class | 动态标签关系 V2 处理 |
| `ItemBrandRefListener` | Class | 品牌-商品关系同步 |
| `ItemClassifyEditListener` | Class | 分类变更 ES 同步 |
| `ItemTagToRedisListener` | Class | 标签 Redis 同步 |
| `checkRuleData` | Method | 数据规则校验（含数值正则） |
| `checkAttrRuleData` | Method | 属性规则校验（无数值正则） |

---

## 数据库表

| 表名 | 用途 | 关联规则 |
|---|---|---|
| `item_brand_classify` | 品牌层级树 | CB-BRAND-001 |
| `item_brand_ref` | 品牌-门店商品关系 | CB-BRAND-001 |
| `item_base_brand_ref` | 品牌-标品关系 | CB-BRAND-001 |
| `item_sale_classify` | 平台挂网分类树 | CB-SC-001 |
| `item_store_sale_classify` | 店铺挂网分类树 | CB-SC-001 |
| `item_sale_classify_ref` | 挂网分类-标品关系 | CB-SC-001 |
| `item_sale_classify_jsp_ref` | 挂网分类-经营简码关系 | CB-SC-001 |
| `item_sale_classify_common_name` | 挂网分类-通用名桥接 | CB-SC-001 |
| `item_store_sale_classify_ref` | 店铺挂网分类-商品关系 | CB-SC-001 |
| `item_jsp_classify` | 经营简码分类树 | CB-JSP-001 |
| `item_tax_classify` | 税务分类树 | — |
| `item_tag_classify` | 标签分类树 | CB-TAG-001 |
| `item_tag` | 手动标签 | CB-TAG-001 |
| `item_tag_ref` | 标签-商品关系 | CB-TAG-001 |
| `item_active_tag` | 动态标签定义 | CB-ACTIVE-001 |
| `item_active_tag_rule` | 动态标签规则 | CB-ACTIVE-001 |
| `item_dictitem` | 字典值 | CB-DICT-001 |
| `item_dictitem_type` | 字典类型 | CB-DICT-001 |

---

## MQ Topic

| Topic | 方向 | 用途 |
|---|---|---|
| `item_brand_brand_ref` | CC → Consumer | 品牌-商品关系同步 |
| `item_item_classify_es7` | CC → Consumer | 分类变更 ES7 同步 |
| `item_tag_info_redis` | CC → Consumer | 标签信息 Redis 同步 |
| `item_tag_ref_by_rule` | CC → Consumer | 规则标签绑定 |
| `item_common-name-update-jsp-classify` | CC 内部 | 通用名变更更新经营简码映射 |
| `ITEM_ACTIVE_TAG_RELATION_INFO` | CC → Consumer | 动态标签关系处理 |
| `ITEM_ACTIVE_TAG_RELATION_INFO_V2` | CC → Consumer | 动态标签关系 V2 |
| `ITEM_ACTIVE_TAG_RELATION_INFO_TO_ES` | CC → Consumer | 动态标签 ES 同步 |

---

## 跨能力依赖

| 依赖能力 | 依赖方向 | 依赖内容 |
|---|---|---|
| product-master-data | ← | 商品创建时关联品牌/分类 |
| product-change-audit | → | 品牌审核流程 |
| shelf-status | — | 分类变更不直接影响上下架 |
| front-query-operations | → | 前台分类树展示消费 |
| sales-restriction | — | 限销标签独立管理 |
| integration-consistency | → | 分类/品牌/标签 ES/Redis 同步 |
