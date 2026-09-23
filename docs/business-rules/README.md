# 商品域业务规则

本目录按独立业务能力维护当前代码事实、生命周期、必要投影、风险和验证口径。业务规则目录按业务能力组织，不按仓库、需求编号、Controller / Service / Mapper 技术分层组织。

AI 理解老项目时先阅读 [系统与知识地图](system-map.md)，再在工作区根目录运行统一查询入口：

```bash
python3 -B .agents/skills/business-wiki/scripts/wiki_cli.py query "<业务问题>"
```

按需追加 `--task troubleshoot|dev|test|impact`。查询器使用 [AI 能力索引](ai-index.json)、能力 `facts.json` 和 [业务规则导航与别名索引](aliases.md) 定位规则，按返回结果打开规则卡和生命周期文档。

`freshness.status=current` 只表示版本与证据指纹一致。只有 `requires_source_check=false` 且仅询问已维护事实时，才能基于 Wiki 回答，并说明规则 ID、Wiki revision、快照日期与 `semantic_verified_at`；快照日期不能代替语义核验日期。`source_required`、证据漂移、冲突、未验证、人工驳回或 `needs_recheck` 时，必须用 GitNexus 和当前源码复核；`runtime_required` 时还需日志、监控、配置和实际请求证据，无法获取则明确未验证。询问当前代码、最近变化或准备修改业务行为时，即使 Wiki 新鲜也要复核当前源码。

## 统一领域模型

商品域同时存在三个不同维度，分析、文档和 GitNexus Wiki 不得把它们混在同一级分类中。

### 经营模式

| 经营模式 | 当前含义 |
|---|---|
| 自营 | 平台自营体系中的门店商品及相关库存、价格、销售控制和营销活动处理 |
| 合营 | 合营商户和店铺参与的申码、采购、销售及跨店处理 |
| 三方 | 三方店铺商品创建、申码、库存价格同步和开放平台联动 |

经营模式是业务能力的适用范围。例如“合营申码”“三方库存同步”分别是“商品准入与申码”“库存”能力在不同经营模式下的分支，不单独作为整个商品域的顶层目录。

### 商品对象

```text
标品
  -> 一个标品可对应多个门店商品
  -> 门店商品按店铺和经营模式承载价格、库存、上下架及销售规则
  -> 门店商品可作为原品派生活动品
  -> 一品多码维护原品、活动品及其跨投影关系
```

| 商品对象 | 当前含义 |
|---|---|
| 标品 | 跨店复用的商品标准资料和基础身份 |
| 门店商品 | 标品在具体店铺和经营模式下的可经营商品 |
| 原品 | 营销活动生成活动品时引用的门店商品 |
| 活动品 | 为营销活动创建或维护的门店商品投影 |

“商品”在具体规则中必须进一步明确是标品、门店商品、原品还是活动品，不能只使用无边界的“商品”描述。

## 商品域能力树

下表是 5 个 GitNexus Java 仓库统一使用的业务能力分类。它是代码和 Wiki 的导航骨架，不代表所有能力都已经完成规则级核验。

| 一级能力 | 主要范围 | 常见经营模式或对象 |
|---|---|---|
| 商品准入与申码 | 自营创建、合营申码、三方申码、标品/行业库匹配、电子首营、ERP 分流、失败重提和跨店申码 | 自营、合营、三方；标品、门店商品 |
| 标品与商品主数据 | 标品、门店商品、品牌厂家、通用名、规格包装、图片文件和扩展属性 | 标品、门店商品 |
| 商品变更与审核 | 资料修改、变更审核、审核配置、变更日志、批量导入和数据修复 | 标品、门店商品 |
| 上下架与可售状态 | 上架、下架、自动上下架、上架白名单、不可上架原因、销售时间和停售状态 | 门店商品、活动品 |
| 库存 | 自营/合营/三方库存、预占增减、库存等级、共享库存、预售库存和库存同步 | 门店商品、活动品 |
| 价格 | 商品价格、价格策略、独立定价、开放价格、成本核算价和价格同步 | 门店商品、活动品 |
| 限购 | 购买额度、次数、客户范围、起订量、最小销售单位和购买步长 | 门店商品、活动品 |
| 限销与销售控制 | 普通限销、活动限销、区域/客户/标签限销、禁销、出库限制、集团和药师限销 | 门店商品、活动品 |
| 一品多码与活动品 | 原品活动品关系、活动品创建更新删除、售罄恢复和各维度投影 | 原品、活动品 |
| 资质证照与合规 | 注册证、许可证、电子首营、追溯码和有效期核验 | 标品、门店商品 |
| 医保 | 医保类型、区域与店铺配置、缓存及商品投影 | 标品、门店商品、活动品 |
| 分类、品牌与标签 | 九州通分类、销售分类、店铺分类、品牌、厂家、商品标签、活动标签、税务分类和字典 | 标品、门店商品、活动品 |
| 风控与特殊商品 | 风险策略、特控药品、类特商品、质量特控、黑名单、特殊销售和出库限制 | 标品、门店商品 |
| 供应、采购与履约 | 供应计划、批量/智能采购、预售、运费、退货和在线支付配置 | 门店商品 |
| 前台查询与商品运营 | 商品列表、详情、搜索、下载、关注收藏以及价格库存分类展示 | 门店商品、活动品 |
| 商品池 | 众采后台跨店铺商品池、店铺后台单店/供应商商品池、Tab状态分类、统计与导出列处理 | 自营、合营、三方；门店商品 |
| 集成与数据一致性 | ERP、电子首营、开放平台、DataX、DB/Redis/ES 投影、MQ 和补偿修复 | 跨业务支撑 |
| 工程与运行支撑 | 应用启动、配置、公共工具、线程池、构建脚本、测试和运行资源 | 技术支撑 |

### 分类边界

- 限购和限销是两个完全不同的业务，必须维护独立规则和生命周期。
- 上下架描述商品是否允许展示或销售；限销描述特定范围内是否允许销售，二者不能合并。
- 库存和价格是独立业务事实；前台展示只消费或聚合这些事实，不重新定义库存和价格规则。
- 一品多码负责原品到活动品的关系及投影，不替代库存、价格、限购、限销等源业务规则。
- MQ、Redis、ES 和定时任务如果属于某个明确业务，应优先归入该业务；只有通用消息框架、跨域投影和补偿才归入“集成与数据一致性”。

## GitNexus Wiki 约定

5 个 Java 仓库使用相同的一级能力名称，但只保留本仓实际参与的能力，不创建空模块。

查询业务词、入口符号、DataX 配置路径和推荐检索词时，统一使用 [aliases.md](aliases.md)。该文件是业务规则知识库的导航层，只用于定位候选入口；所有规则结论仍必须回到 GitNexus 图谱、源码或 YAML 配置复核。

跨业务能力、跨仓库或跨集成链路的工程坑位统一记录在 [project-notes.md](project-notes.md)。该文件只作为分析提醒和辅助导航；当注意事项影响具体业务完成条件时，仍必须提升到对应能力目录下的规则卡、生命周期或验证矩阵，并补充当前代码或配置证据。

生成业务规则知识库时，按 registry 的 storagePath 定位外置 `.gitnexus/<repo>-<hash>/wiki/`，读取已有 `meta.json`、`module_tree.json` 和命中模块页面以缩小范围。GitNexus Wiki 属于低可信导航，不能直接作为规则证据；页面结论须经过图谱和当前源码复核。Wiki 缺失或过期不阻塞分析，也不自动触发重新生成。

| 仓库 | Wiki 中的主要职责 |
|---|---|
| `jzt-item-web` | 管理页面入口、审核、申码、导入和业务编排 |
| `jzt-item-cc` | 核心数据、业务规则、持久化、Dubbo API 和领域服务 |
| `jzt-item-consumer` | MQ 消费、异步投影、外围同步、定时补偿和数据修复 |
| `item-front-server` | 前台商品聚合、详情查询、价格库存展示、限购限销判定 |
| `item-front-web` | 前台页面接口、展示转换、商品关注、下载和批量采购操作 |

Wiki 一级目录禁止使用以下方式替代业务能力：

- Gradle 子模块，如 `jzt-item-api`、`jzt-item-app`、`jzt-item-infras`。
- 单纯技术层，如 `Controller`、`Service`、`Mapper`、`DTO`。
- 泛化目录，如 `Other`、`Supporting Features`，除非仅承载构建配置等工程文件。

技术分层可以作为业务能力内部的二级模块，用于控制大型模块的页面粒度。

## 已建立的规则事实

| 业务域 | 事实入口 | 当前边界 |
|---|---|---|
| 限购 | [purchase-restriction/README.md](purchase-restriction/README.md) | 购买额度、适用客户、起订量、最小可售单位和购买步长 |
| 一品多码 | [multiple-code/README.md](multiple-code/README.md) | 原品与活动品生命周期、跨投影关系、已定位补偿与完成条件 |
| 价格 | [price/README.md](price/README.md) | 商品价格、价格策略、独立定价、开放价格、成本核算价和价格同步 |
| 商品准入与申码 | [product-admission/README.md](product-admission/README.md) | 合营申码分流、三方申码匹配、跨店申码、电子首营推送和失败重提 |
| 标品与商品主数据 | [product-master-data/README.md](product-master-data/README.md) | 标品编辑级联、门店商品图片、品牌层级、通用名分类和厂家管理 |
| 商品变更与审核 | [product-change-audit/README.md](product-change-audit/README.md) | 变更审核流程、审核配置管理、变更日志和图片自动审核 |
| 上下架与可售状态 | [shelf-status/README.md](shelf-status/README.md) | 渠道级上下架、自动上下架、不可上架原因、单日下架上限和一致性检查 |
| 库存 | [inventory/README.md](inventory/README.md) | 自营ERP同步、三方预占、合营库存、库存共享三级展示、预售库存和库存等级 |
| 限销与销售控制 | [sales-restriction/README.md](sales-restriction/README.md) | 店铺限销（禁销/专销/白名单）、集团内码、好药师、活动品禁销、不可售和出库限制 |
| 资质证照与合规 | [qualification-compliance/README.md](qualification-compliance/README.md) | 注册证不合规检测、OCR自动审核、电子首营推送、追溯码强制、效期ERP同步 |
| 医保 | [medical-insurance/README.md](medical-insurance/README.md) | 医保三级类型、导入校验、区域交叉去重、缓存/ES 投影、医保店铺黑名单、一品多码联动、定时补偿 |
| 分类、品牌与标签 | [category-brand-tag/README.md](category-brand-tag/README.md) | 品牌级联、挂网分类、经营简码准入、标签三级分类、动态标签规则圈选、字典内存/DB读取与税务Redis路径 |
| 风控与特殊商品 | [risk-control/README.md](risk-control/README.md) | 风险品状态及事件、特管药品匹配、不可售管理、ERP销售黑名单、出库限制和集成规则；不推导统一线性状态机 |
| 供应、采购与履约 | [supply-procurement/README.md](supply-procurement/README.md) | 供应计划审核人拆单、仓库准入、退库多级审核、运费策略、供货拒收和变更通知 |
| 前台查询与商品运营 | [front-query-operations/README.md](front-query-operations/README.md) | 商品详情多源并行聚合、ES/Redis两级缓存、分类树递归构建、访问频率控制、价格展示与毛利率、活动标签组装 |
| 商品池 | [product-pool/README.md](product-pool/README.md) | 跨店聚合、按店铺/供应商参数筛选、Tab互斥、数量查询、在途组装与导出列处理；身份隔离与实际导出结果另验 |
| 集成与数据一致性 | [integration-consistency/README.md](integration-consistency/README.md) | 具名事务后MQ入口、Kafka→ES发送、独立DataX样例、ERP/DZSY集成、各监听器重试边界与XXL-Job修复入口 |
| 工程与运行支撑 | [engineering-support/README.md](engineering-support/README.md) | 线程池配置、具名Redisson锁、TLog切面、Nacos配置刷新、Sentinel配置边界与Actuator暴露 |

当前只有上述能力建立了规则卡片、生命周期和验证矩阵。其他能力已进入统一能力树和 GitNexus Wiki 导航，但仍属于代码能力盘点，不能直接视为已经确认的业务规则。

新增能力事实入口时，统一使用：

```text
docs/business-rules/<business-capability>/
  .wiki-state.json
  README.md
  lifecycle/
  rules/
  verification/
```

其中 `.wiki-state.json` 是该业务能力的独立 Wiki 版本基线，记录 revision、快照日期、证据仓库 commit 和规则到代码证据的映射；规则语义核验日期由 `review.json` 独立维护。后续维护先按基线计算变化范围，无变化不刷新版本或核验日期；只有基线不可用或能力边界发生结构性变化时才回退到全量扫描。

## 跨能力旅程

[三条旅程](journeys/README.md) 独立维护连接、条件、完成与异常边界，不增加第十九个能力。使用 `wiki_cli.py journey <slug> --json` 查看实时审校和发布状态；`audit --all`、`validate --all` 分别统计能力与旅程。

配置依赖中的源码默认值与运行值分开；没有环境证据时运行值保持未验证。v3.7.0 的原始全库基线和发布验收材料见 [治理记录](governance/v3.7.0/)。

## 通用门禁

业务证据优先级：

1. 当前代码行为。
2. 业务人员口径。
3. 需求文档。

来源冲突时停止相关修改，列出冲突证据、影响范围和待确认问题。业务规则变更必须同步更新对应规则卡、生命周期文档和验证矩阵。
