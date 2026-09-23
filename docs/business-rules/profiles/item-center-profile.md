# 商品中心适配配置

本文件由当前商品中心工作区维护，不随通用 skill 分发。其他域在自己的工作区维护适配说明。机器配置见 `docs/business-rules/wiki-config.json`，查询评测集见 `docs/business-rules/query-eval-cases.json`。

## 适用性标记

同时满足以下条件时加载：

- 根 `AGENTS.md` 声明 GitNexus 分组 `item-domain`。
- 存在 `docs/business-rules/README.md`，标题为“商品域业务规则”。
- 工作区包含 `jzt-item-consumer`、`item2/jzt-item-web`、`item2/jzt-item-cc`。

## 分类模型

分类前先读取 `docs/business-rules/README.md`。商品域使用三个独立维度：

- 经营模式：自营、合营、三方。
- 商品对象：标品、门店商品、原品、活动品。
- 业务能力：文档目录的一级组织方式。

经营模式和商品对象是适用范围，不单独替代业务能力目录。

一级能力以 `docs/business-rules/README.md` 中的“商品域能力树”为唯一事实来源，本适配配置不重复维护完整清单，避免两处内容漂移。

规则事实通常不为“工程与运行支撑”单独建业务规则目录，除非它承载明确业务不变量。

## 强制边界

- 限购与限销独立。
- 上下架与限销独立。
- 库存和价格是源业务事实；前台展示不重新定义它们。
- 一品多码负责原品与活动品关系及投影，不替代库存、价格、限购、限销源规则。
- 消息队列、Redis、ES、定时任务优先归入所属业务能力；只有通用投影和补偿归入“集成与数据一致性”。

## 仓库角色

| 仓库 | 主要角色 |
|---|---|
| `jzt-item-web` | 管理入口、审核、申码、导入和业务编排 |
| `jzt-item-cc` | 核心数据、持久化、领域服务和 Dubbo 接口 |
| `jzt-item-consumer` | 消息消费、异步投影、补偿和数据修复 |
| `item-front-server` | 前台聚合、详情、价格库存展示和销售规则判定 |
| `item-front-web` | 前台页面接口、展示转换、关注、下载和采购操作 |
| `datax-item-yjj` | DataX 监控与同步配置 |
| `datax-item-erp` | DataX 多环境实时和初始化同步配置 |

一个能力可以跨多个仓库。不要先选单仓再推导能力边界。

## GitNexus 使用约定

- Java 跨仓分析优先使用 `repo="@item-domain"`。
- 单仓细化时使用根 `AGENTS.md` 记录的仓库名或分组仓库路径。
- 查询业务词前，先读根 `docs/business-rules/aliases.md`。该文件集中维护跨仓业务词、入口符号、DataX 路径和推荐查询词；项目内不再保留独立业务别名文件。
- 首次建立业务能力或处理未映射变化时，先用 `scripts/gitnexus_wiki_candidates.py` 读取相关 Java 仓库已有 `.gitnexus/wiki/`；仓库参数使用工作区相对路径。
- 商品中心常用仓库路径为 `jzt-item-consumer`、`item2/jzt-item-web`、`item2/jzt-item-cc`、`item-front/item-front-server`、`item-front/item-front-web`，只传入当前能力实际涉及的仓库。
- GitNexus Wiki 只用于候选导航，不自动执行 `npx gitnexus wiki` 重生成。
- `query/context` 结果必须用源码和 `rg` 复核。
- DataX 仓当前不依赖 GitNexus；读取其 `AGENTS.md`、说明文档、环境目录以及数据仓库和结构定义配置。

## 常见证据表面

按实际能力选择，不要求全部出现：

- MySQL 表和字段；
- Redis 键与数据结构；
- ES 索引和字段；
- Kafka、RocketMQ 消息主题与消息合同；
- Dubbo、HTTP 合同；
- DataX 数据仓库、结构定义、监听器和数据源配置；
- ERP、电子首营、开放平台、营销、订单等外围系统。

## 深度扫描分区

商品中心执行深度扫描时，结合实际证据按以下区域拆分；没有涉及的区域不得为了凑范围而加入：

- **CC 核心域**：Dubbo 服务实现、领域服务、Mapper XML、DO 实体和数据库写入。
- **管理与前台入口**：Controller、Web 服务、DTO、VO、接口参数和返回合同。
- **消费者与异步链路**：MQ Listener、消息生产、投影、补偿和修复任务。
- **调度与同步**：ScheduleController、XxlJobHandler、SyncTask 和 DataX 配置。
- **持久化细节**：FieldStrategy、自定义 SQL、批量更新、字段覆盖和空值语义。

跨仓接口必须优先使用 `repo="@item-domain"` 追踪真实 provider-consumer 链路，再回到源码核验。

## 注册规则

- 根索引使用 `docs/business-rules/README.md` 的“已建立的规则事实”表。
- 不为每个能力向根 `AGENTS.md` 追加重复门禁。
- 根 `AGENTS.md` 的通用智能体门禁应要求：修改业务行为前读取对应能力目录，更新规则卡、生命周期和验证矩阵。
- 一品多码已有额外强门禁，保留且不要自动复制到所有能力。
