# 标品与商品主数据业务规则

本目录是标品与商品主数据的业务事实入口，记录下列已登记规则、生命周期与待验证边界；其他导航入口不代表已完整审校。

## 能力边界

**包含**

- 标品（ItemBaseInfo）创建、编辑、版本管理和级联同步
- 门店商品（ItemStoreInfo）创建、编辑、删除和列表查询
- 品牌（Brand）层级管理和状态联动
- 厂家（Manufacture）管理（ERP 同步厂家 + 三方厂家自动审核）
- 通用名（commonName）与经营简码（jspClassifyNo）自动分类
- 商品图片和文件管理（标品图片 / 门店商品图片 / 图片来源切换）
- 扩展属性（卖点、话术、培训链接、说明书、产品信息）
- 搜索中心按商品名和品牌查询标品时的本地标品与 YJJ 标品聚合
- 根据门店商品 ID 批量查询厂家、规格及关联的有效 YJJ 标品

**不包含**

- 申码流程中的标品匹配（属于商品准入与申码，事实入口：`product-admission`）
- 门店商品资料变更审核流程（属于商品变更与审核，事实入口：`product-change-audit`）
- 九州通分类和销售分类的完整管理（属于分类品牌与标签，事实入口：`category-brand-tag`）
- 资质证照管理（属于资质证照与合规，事实入口：`qualification-compliance`）
- 上下架状态管理（属于上下架与可售状态，事实入口：`shelf-status`）

## 维护责任

- Owner：待确认
- Reviewer：待确认
- 复核周期：`90` 天
- 升级路径：`出现标品匹配错误、YJJ 双表数据脱节或主数据唯一键冲突时，升级至商品中心技术负责人`


责任核验（2026-09-19）：原登记团队未找到可核实的指派记录，保留在全库治理原始基线与责任核验清单；不将代理源码审校等同于团队责任确认。实际审校者见 review.json。
## 证据规则

证据优先级：

1. 当前代码行为
2. 已确认的业务人员口径
3. 需求或设计文档

来源冲突时，保留冲突和影响范围，不自行融合。

## 术语与对象

| 术语或对象 | 当前含义 | 适用范围 |
|---|---|---|
| 标品（ItemBaseInfo） | 跨店复用的商品标准资料和基础身份，按 base_no + item_version 标识 | 全范围 |
| 默认版本 | is_default_version=1 的标品记录，作为组级默认版本 | 标品 |
| 门店商品（ItemStoreInfo） | 标品在具体店铺和经营模式下的可经营商品 | 自营、合营、三方 |
| 基本码（base_no） | 标品的业务唯一标识 | 标品 |
| 内部编码（inner_no） | 系统内部分配的唯一编码 | 标品 |
| 图片来源（img_source） | 1=标品图片，2=商品图片 | 门店商品 |
| 经营简码（jspClassifyNo） | 基于通用名和批准文号自动分类的经营类别编码 | 标品 |
| YJJ 标品（item_base_info_yjj） | 九州通标品来源；搜索按common_name匹配并关联未删除本地标品，不限定绑定版本 | 搜索中心标品查询 |
| 门店商品关联 YJJ 查询 | 按传入 item_store_id 的 item_id 关联本地标品和当前有效 YJJ 标品，不检查上下架 | 商品中心批量查询 |

## 生命周期地图

- [标品编辑与条件通知](lifecycle/base-info-edit-cascade.md)：saveItemBaseInfo：读取标品→保存分类→比较旧图→保存图片品牌与属性→本地提交→按条件顺序通知。
- [品牌直接层级维护](lifecycle/brand-hierarchy.md)：editBrand 新建时初始化状态；updateBrandStatus 查询品牌→禁用自身及直接子级，或检查父状态后启用自身。两入口不是统一业务事务。
- [经营简码选择与独立厂家维护](lifecycle/common-name-classify.md)：fillJpsNo 是分类计算/查询入口；thirdAddManufacture 是独立厂家新增编辑入口，二者不声明直接调用顺序。
- [门店商品主图读取](lifecycle/store-image-management.md)：getMasterImgByItemSotreIds 按来源分组→版本主图与默认主图查询→按默认主图返回行组装，或查商品自有主图。本篇仅确认读取链，批量上传另见变更审核能力。
- [搜索中心双路聚合](lifecycle/search-base-aggregation.md)：ItemOutApi.selectItemBase4Search→ItemStoreInfoV2ApiImpl→本地未绑定商品名查询→YJJ通用名候选→本地关联→字段去重合并→全部baseNo上架判断。
- [批量商品的标品字段选择](lifecycle/item-store-yjj-base-query.md)：ItemOutApi.queryItemStoreYjjBaseInfoByItemStoreIds→queryItemStoreYjjBaseInfoCO：参数校验→去重→门店/旧标品/YJJ分步查→按原始首次顺序组成扁平对象。

## 系统入口与职责

| 入口类型 | 仓库或系统 | 入口 | 当前职责 |
|---|---|---|---|
| HTTP | jzt-item-web | `POST /item/baseInfo/save` | 标品编辑保存 |
| HTTP | jzt-item-web | `POST /item/baseInfo/page` | 标品分页查询 |
| HTTP | jzt-item-web | `POST /item/baseInfo/detail` | 标品详情 |
| HTTP | jzt-item-web | `POST /item/store/*` | 门店商品管理（上下架、列表等） |
| Dubbo | jzt-item-cc | `ItemBaseInfoDubboApi#saveItemBaseInfo` | 标品核心保存和级联 |
| Dubbo | jzt-item-cc | `ItemStoreInfoApi#putOnItemStore` | 门店商品上架 |
| Dubbo | jzt-item-cc | `ItemStoreInfoApi#takeDownItemStore` | 门店商品下架 |
| Dubbo | jzt-item-cc | `BrandApi#editBrand` | 品牌创建/编辑 |
| Dubbo | jzt-item-cc | `BrandApi#updateBrandStatus` | 品牌状态联动 |
| Dubbo | jzt-item-cc | `ItemStoreFileApi#batchItemStoreFile` | 商品图片批量更新 |
| Dubbo | jzt-item-cc | `ItemOutApi#selectItemBase4Search` | 为搜索中心聚合本地标品与已关联 YJJ 标品 |
| Dubbo | jzt-item-cc | `ItemOutApi#queryItemStoreYjjBaseInfoByItemStoreIds` | 批量查询门店商品厂家、规格及关联的有效 YJJ 标品 |
| MQ Consumer | jzt-item-consumer | `ItemBaseInfoSyncEsListener` | 标品变更同步到 ES |
| MQ Consumer | jzt-item-consumer | `ItemThirdBasicInfoSyncListener` | 三方商品基础信息同步到 ES |
| MQ Producer | jzt-item-consumer | `ItemPicSyncRocketService` | 向 ITEM_PIC_SYNC_TOPIC 发送图片变更消息；发送调用不证明 ES 已完成同步 |

## 生命周期文档

- [标品编辑与级联同步](lifecycle/base-info-edit-cascade.md)
- [门店商品图片管理](lifecycle/store-image-management.md)
- [品牌层级管理](lifecycle/brand-hierarchy.md)
- [通用名经营简码自动分类](lifecycle/common-name-classify.md)
- [搜索中心标品双表聚合查询](lifecycle/search-base-aggregation.md)
- [门店商品关联 YJJ 标品批量查询](lifecycle/item-store-yjj-base-query.md)

## 规则索引

| 规则 | 含义 | 状态 |
|---|---|---|
| [PMD-BASE-001](rules/PMD-BASE-001.md) | 标品编辑按基本码更新属性、按标品ID更新品牌 | 有效 |
| [PMD-BASE-002](rules/PMD-BASE-002.md) | 标品编辑提交后按条件触发级联通知 | 有效 |
| [PMD-BRAND-001](rules/PMD-BRAND-001.md) | 品牌直接子级状态联动与缺失父级边界 | 有效 |
| [PMD-IMG-001](rules/PMD-IMG-001.md) | 门店商品主图来源及标品查询入口限制 | 有效 |
| [PMD-CLASSIFY-001](rules/PMD-CLASSIFY-001.md) | 经营简码按顺序条件匹配并以历史批准文号兜底 | 有效 |
| [PMD-MANU-001](rules/PMD-MANU-001.md) | 三方厂家新增自动通过与按ID编辑 | 有效 |
| [PMD-SEARCH-001](rules/PMD-SEARCH-001.md) | 搜索中心本地商品名与YJJ通用名双路聚合 | 有效 |
| [PMD-SEARCH-002](rules/PMD-SEARCH-002.md) | 门店商品批量查询按YJJ、旧标品、门店逐级取值 | 有效 |

## 完成条件

按具体规则分别核对本地写入、委托返回和外部投影；本轮完成的是规则、事务、顺序、异常四项源码审校。数据库物理约束、外部服务与实际交付均未在本轮验证，不能据静态代码直接判定运行成功。

## 查询建议

- 业务关键词：`标品、YJJ 标品、搜索中心标品查询、门店商品关联 YJJ 查询、批量新品标品查询、品牌、厂家、通用名、图片、经营简码`
- 核心符号：`ItemBaseInfoDubboApiImpl、ItemStoreInfoApiImpl、ItemStoreInfoV2ApiImpl#selectItemBase4Search、ItemOutApi#selectItemBase4Search、ItemOutApi#queryItemStoreYjjBaseInfoByItemStoreIds、ItemStoreInfoV2ApiImpl#queryItemStoreYjjBaseInfoCO、BrandApiImpl、ItemStoreFileApiImpl`
- 精确数据：`item_base_info、item_base_info_yjj、item_store_forbid_record、item_store_info、item_brand_classify、item_base_file、item_store_file`

## 当前证据边界

Wiki 版本和仓库 commit 基线见 [.wiki-state.json](.wiki-state.json)。

核验日期：2026-08-07。已覆盖标品编辑级联、品牌管理、图片管理、通用名分类、厂家管理、搜索中心标品双表聚合查询、门店商品关联 YJJ 标品批量查询。未覆盖：门店商品创建完整链路（依赖申码流程）、标品多版本管理的完整逻辑、搜索中心真实环境调用回归，以及两类新增查询 SQL 的目标数据库 `EXPLAIN`。

## 持续补充待办

- [ ] **PMD-TODO-001** `open` P1 — 门店商品创建的其他入口与外部回执仍需独立追踪；本轮不再沿用“ERP 回执必然创建门店商品”的旧推断，申码边界见 product-admission 和准入旅程。
- [ ] **PMD-TODO-002** `open` P2 — 本轮已核对规则所用的 Mapper 方法；ItemStoreInfoMapper 其余数百个查询与写入未作为全文件业务审计，旧 SQL 数量统计不再代表覆盖率。
- [ ] **PMD-TODO-003** `open` P2 — 本轮明确所审查询的默认/非默认条件；其余多版本创建、选择入口保留待审，不由这些查询推断完整版本生命周期。

## 本轮源码复核（2026-09-19）

本轮逐条审校本目录规则卡。最新事实以规则卡与结构化报告为准；以上历史处置只保留原记录，不代表本轮重新验证其全部入口。原“待办”中已被本轮卡片覆盖的项目以当前卡片为准，其他入口仍需单独验证。
