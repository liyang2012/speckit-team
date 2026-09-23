# 商品域系统与知识地图

本文档是 AI 理解老项目的第一层地图：说明各仓库职责、业务能力关系、知识可信度和推荐查询顺序。它负责建立全局心智模型，不替代能力规则卡、生命周期、配置或当前源码证据。

## AI 查询顺序

```text
用户业务问题
  -> 阅读本地图，按需查 aliases.md
  -> wiki_cli.py query 按需装配索引并定位业务能力
  -> 命中的规则卡 + 生命周期 Markdown
  -> freshness / requires_source_check 判断
  -> 需要时使用 GitNexus + 当前源码或 DataX 配置复核
```

默认规则：

- `freshness.status=current` 只表示版本与证据指纹一致。只有 `requires_source_check=false` 且仅询问已维护事实时，才能基于 Wiki 回答，说明规则 ID、Wiki revision、快照日期与 `semantic_verified_at`；不能把快照日期当作语义核验日期。
- `source_required`、证据漂移、冲突、未验证、人工驳回或 `needs_recheck` 时，必须用 GitNexus 和当前源码或 DataX 配置复核。询问当前代码、最近变化或准备修改业务行为时，即使 Wiki 新鲜也要复核当前源码。
- `runtime_required` 时还需日志、监控、配置和实际请求证据，无法获取则明确未验证；源码和索引检查不能代替运行验证。
- Wiki 没有命中时明确说明未覆盖，不根据相似名称或同名方法猜测调用链。

## 仓库职责

| 仓库 | 主要职责 | 常见入口或证据 |
|---|---|---|
| `item2/jzt-item-web` | 管理页面入口、审核、申码、导入和业务编排 | Controller、App Service、Dubbo Client、DTO/VO |
| `item2/jzt-item-cc` | 核心数据、领域规则、持久化和对外 Dubbo 合同 | Dubbo Service、领域服务、Mapper、DO、数据库表 |
| `jzt-item-consumer` | 异步消费、投影、外围同步、补偿和修复 | RocketMQ/Kafka Listener、XXL-Job、ES/Redis 刷新 |
| `item-front/item-front-server` | 前台商品聚合、详情、价格库存展示和销售规则判定 | Dubbo API、聚合服务、运行时缓存、查询过滤 |
| `item-front/item-front-web` | 前台页面接口、展示转换、关注、下载和采购操作 | Controller、Facade、页面服务 |
| `datax-item-erp` | ERP 全量初始化与实时增量同步 | datasource、Repo SQL、Schema、listener、service load |
| `datax-item-yjj` | 药九九侧实时数据监控与同步 | datasource、Repo SQL、Schema、listener、service load |

## 业务能力关系

```text
商品准入与申码
  -> 标品与商品主数据
  -> 商品变更与审核
  -> 上下架与可售状态

门店商品经营事实
  -> 库存
  -> 价格
  -> 限购
  -> 限销与销售控制
  -> 资质证照与合规
  -> 分类、品牌与标签
  -> 风控与特殊商品
  -> 供应、采购与履约

上述源业务事实
  -> 一品多码与活动品派生
  -> 集成与数据一致性投影及补偿
  -> 前台查询与商品运营消费和展示
  -> 众采后台与店铺后台商品池管理 (product-pool)
```

边界约束：

- 价格、库存、限购、限销、上下架是独立源业务能力；前台只聚合和消费，不重新定义源规则。
- 一品多码维护原品与活动品关系及必要投影，不替代各源业务能力。
- 商品池在运营端（众采后台/店铺后台）按请求参数聚合门店商品并执行 Tab 分类过滤；当前入口的登录身份隔离需要另行核验，不重新定义价格、库存、上下架等底层源事实。
- DB、Redis、ES、MQ、DataX 和外部 HTTP 是否参与完成条件，以具体规则卡和生命周期为准。
- 同步接口成功不代表异步投影或外围系统最终一致；补偿入口和运行时观察点必须单独确认。

## 跨域端到端业务旅程

三条旅程是独立受治理文档，不增加业务能力数量。阶段引用既有规则，连接以当前源码单独核验；各路径的选择条件、并行与外部边界见 [旅程索引](journeys/README.md)。

1. [商品准入旅程](journeys/journey-product-admission.md)：记录可证实的准入与后续连接，不把首营、DataX、商品池和上架强制串成统一流水线。
2. [价格与库存变更旅程](journeys/journey-price-inventory-sync.md)：分别描述价格与库存入口和投影，不假设共同使用同一版本锁或成本下架门禁。
3. [下单前查询与校验旅程](journeys/journey-order-pre-validation.md)：描述前台与已定位检查的连接，外部下单/扣减顺序不因相关规则已审校而自动确认。

使用 `wiki_cli.py journey <slug> --json` 读取各旅程当前状态与连接证据。源码确认、基线新鲜及运行完成是三个不同结论。

## 知识层次与可信度

| 层 | 作用 | 能否直接作为业务结论 |
|---|---|---|
| 规则卡、生命周期、验证矩阵 | 已整理的业务事实、顺序和完成条件 | 仅在 `requires_source_check=false` 且只问已维护事实时可以；按上文区分新鲜度、语义核验与运行证据 |
| `facts.json`、`ai-index.json` | AI 路由与紧凑上下文 | 不单独作为事实来源 |
| `aliases.md`、`project-notes.md` | 业务词导航和跨项目风险提醒 | 不可以 |
| GitNexus Wiki、代码图、文本搜索 | 候选发现、调用链和影响定位 | 不可以，需回源码或配置 |
| 当前源码、YAML 和可复核运行证据 | 当前实现事实 | 最高优先级 |

证据冲突时遵循：当前代码行为 > 带确认日期的业务人员口径 > 需求或设计文档。冲突未解决前不得输出受影响的确定性结论。

## 常用查询入口

在工作区根目录执行：

```bash
python3 -B .agents/skills/business-wiki/scripts/wiki_cli.py query \
  "合营申码为什么分电子首营和 ERP" --json
```

已知能力时可追加 `--capability <slug>`，按任务追加 `--task troubleshoot|dev|test|impact`，需要更少上下文时使用 `--limit <1-5>`。查询器只读，不刷新 Wiki 或 revision。
