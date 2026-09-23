# 分类、品牌与标签（category-brand-tag）

## 能力边界

本能力覆盖商品域中所有分类体系、品牌管理、标签管理和字典配置的业务规则。包括：

- **品牌管理**：品牌层级树、启用/停用级联、品牌编码生成、品牌-商品关系
- **挂网分类（Sale Classify）**：平台级和店铺级分类树、分类-商品关系、经营简码桥接
- **经营简码（JSP Classify）**：经营范围校验、分公司维度分类树
- **税务分类（Tax Classify）**：税务编码树、缓存策略
- **标签分类（Tag Classify）**：仅新增时检查最多三级；名称唯一性。编辑分支不重跑新增层级检查。
- **手动标签（Item Tag）**：标签生命周期（创建/延期/回收/过期清理）、标签-商品绑定
- **动态标签（Active Tag）**：规则驱动的标签圈选、SQL生成、定时刷新
- **字典系统（DictItem）**：已声明的字典类型枚举；名称到编码查询先内存后DB，编码到名称查询直接查DB。税务分类的内存/Redis可选缓存是独立路径。

### 排除边界

- 品牌审核流程属于 `product-change-audit` 能力
- 活动品标签（与一品多码强关联）属于 `multiple-code` 能力
- 限销标签（作为限销维度使用）属于 `sales-restriction` 能力
- 前台分类展示的具体查询和排序属于 `front-query-operations` 能力

## 维护责任

- Owner：待确认
- Reviewer：待确认
- 复核周期：`90` 天
- 升级路径：`出现分类树不一致、标签错乱或跨仓映射异常时，升级至商品中心技术负责人与架构组`


责任核验（2026-09-19）：原登记团队未找到可核实的指派记录，保留在全库治理原始基线与责任核验清单；不将代理源码审校等同于团队责任确认。实际审校者见 review.json。
## 分类体系总览

| 分类体系 | 表 | 层级 | 维度 | 用途 |
|---|---|---|---|---|
| 品牌 | `item_brand_classify` | 2级 | 全局 | 商品品牌标识 |
| 挂网分类（平台） | `item_sale_classify` | 多级 | 全局 | 前台商品分类导航 |
| 挂网分类（店铺） | `item_store_sale_classify` | 多级 | 门店 | 店铺独立分类树 |
| 经营简码 | `item_jsp_classify` | 多级 | 分公司+门店 | 经营范围准入校验 |
| 税务分类 | `item_tax_classify` | 多级 | 分公司 | 税务编码管理 |
| 标签分类 | `item_tag_classify` | 仅新增时检查最多3级 | 全局 | 标签归类；编辑不重跑新增层级检查 |
| 字典 | `item_dictitem` | 多级 | 分公司 | 枚举值管理 |

## 系统入口

| 类型 | 入口 | 位置 |
|---|---|---|
| Dubbo API | `BrandApi` | jzt-item-cc server |
| Dubbo API | `SaleClassifyDubboApi` | jzt-item-cc server |
| Dubbo API | `JspClassifyDubboApi` | jzt-item-consumer |
| Dubbo API | `TaxClassifyDubboApi` | jzt-item-cc server |
| Dubbo API | `TagClassifyApi` | jzt-item-cc server |
| Dubbo API | `TagInfoApi` | jzt-item-cc server |
| Dubbo API | `ItemActiveTagApi` | jzt-item-cc server |
| Dubbo API | `DictitemDubboApi` | jzt-item-cc server |
| HTTP Controller | `BrandController` | jzt-item-web |
| HTTP Controller | `SaleClassifyController` | jzt-item-web |
| HTTP Controller | `StoreSaleClassifyController` | jzt-item-web |
| HTTP Controller | `TagInfoController` | jzt-item-web |
| HTTP Controller | `TagClassifyController` | jzt-item-web |
| HTTP Controller | `ItemTagRefController` | jzt-item-web |
| MQ Consumer | `ItemBrandRefListener` | jzt-item-consumer |
| MQ Consumer | `ItemBaseBrandChangeMqListener` | jzt-item-consumer |
| MQ Consumer | `ItemClassifyEditListener` | jzt-item-consumer |
| MQ Consumer | `ItemTagToRedisListener` | jzt-item-consumer |
| MQ Consumer | `ItemTagRefByRuleListener` | jzt-item-consumer |
| MQ Consumer | `ItemActiveTagRelationInfoListener` | jzt-item-consumer |
| MQ Consumer | `CommonNameUpdateJspClassifyListener` | jzt-item-cc |
| Front Service | `ItemSaleClassifyServiceImpl` | item-front-server |
| Front Service | `JspClassifyServiceImpl` | item-front-server |

## 核心数据表

| 表名 | 用途 |
|---|---|
| `item_brand_classify` | 品牌层级树 |
| `item_brand_ref` | 品牌-门店商品关系 |
| `item_base_brand_ref` | 品牌-标品关系 |
| `item_sale_classify` | 平台挂网分类树 |
| `item_store_sale_classify` | 店铺挂网分类树 |
| `item_sale_classify_ref` | 挂网分类-标品关系 |
| `item_sale_classify_jsp_ref` | 挂网分类-经营简码关系 |
| `item_sale_classify_common_name` | 挂网分类-通用名桥接 |
| `item_store_sale_classify_ref` | 店铺挂网分类-商品关系 |
| `item_jsp_classify` | 经营简码分类树 |
| `item_tax_classify` | 税务分类树 |
| `item_tag_classify` | 标签分类树 |
| `item_tag` | 手动标签 |
| `item_tag_ref` | 标签-商品关系 |
| `item_active_tag` | 动态标签定义 |
| `item_active_tag_rule` | 动态标签规则 |
| `item_dictitem` | 字典值 |
| `item_dictitem_type` | 字典类型 |

## 规则索引

| 规则编号 | 标题 | 文件 |
|---|---|---|
| CB-BRAND-001 | 品牌启用/停用级联规则 | [rules/CB-BRAND-001.md](rules/CB-BRAND-001.md) |
| CB-SC-001 | 挂网分类删除约束与排序唯一性 | [rules/CB-SC-001.md](rules/CB-SC-001.md) |
| CB-JSP-001 | 经营简码经营范围准入校验 | [rules/CB-JSP-001.md](rules/CB-JSP-001.md) |
| CB-TAG-001 | 标签分类三级限制与标签生命周期 | [rules/CB-TAG-001.md](rules/CB-TAG-001.md) |
| CB-ACTIVE-001 | 动态标签规则圈选与SQL生成 | [rules/CB-ACTIVE-001.md](rules/CB-ACTIVE-001.md) |
| CB-DICT-001 | 税务分类可选缓存与字典查询差异 | [rules/CB-DICT-001.md](rules/CB-DICT-001.md) |

## 生命周期

| 文档 | 范围 |
|---|---|
| [lifecycle/brand-classify-tree.md](lifecycle/brand-classify-tree.md) | 品牌层级树和挂网分类管理 |
| [lifecycle/jsp-classify-scope.md](lifecycle/jsp-classify-scope.md) | 经营简码与经营范围校验 |
| [lifecycle/tag-active-tag.md](lifecycle/tag-active-tag.md) | 手动标签与动态标签管理 |

## MQ Topic 清单

| Topic | 方向 | 用途 |
|---|---|---|
| `item_brand_brand_ref` | CC -> Consumer | 品牌-商品关系同步 |
| `item_item_classify_es7` | CC -> Consumer | 分类变更ES7同步 |
| `item_tag_info_redis` | CC -> Consumer | 标签信息Redis同步 |
| `item_tag_ref_by_rule` | CC -> Consumer | 规则标签绑定 |
| `item_common-name-update-jsp-classify` | CC内部 | 通用名变更更新经营简码映射 |
| `ITEM_ACTIVE_TAG_RELATION_INFO` | CC -> Consumer | 动态标签关系处理 |
| `ITEM_ACTIVE_TAG_RELATION_INFO_V2` | CC -> Consumer | 动态标签关系V2处理 |
| `ITEM_ACTIVE_TAG_RELATION_INFO_TO_ES` | CC -> Consumer | 动态标签ES同步 |

2026-09-19审校更正：规则正文为当前事实入口。平台分类是物理删除；品牌仅直接子级联；标签三级检查仅新增；税务开关只控制税务列表；前台V2与Consumer经营范围有差异；动态标签交集实现风险保持开放。原导航不作为全局实现承诺。
