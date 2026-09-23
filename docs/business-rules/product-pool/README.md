# 商品池业务规则

本目录是商品池（product-pool）的业务事实入口，记录当前已核验的规则、生命周期、完成条件、风险和验证口径。

## 能力边界

**包含**

- 众采后台（平台统揽视角）：全量商品池、自营商品池、合营商品池跨店铺数据聚合与浏览
- 店铺后台（商户/门店/供应商视角）：按请求店铺、商户和经营模式装配查询范围；可信身份绑定及三方独立入口的完整权限边界另行核验
- 商品池 Tab 状态分类与徽标数量统计（已上架、待上架、库存预警、未动销、首营审核中等）
- V1 列表互斥状态短路与未动销 pageIndex 上限；不推广到全部入口
- 列表多源数据后置聚合增强（在途订单状态、上月销量、竞品比价信息、一品多码活动品属性）
- 声明导出入口的表头选择、独立数量预检与 V2 游标参数；文件生成、任务重试和全面脱敏未验证

**不包含**

- 门店商品实际上下架状态变更执行（属于上下架与可售状态，事实入口：`shelf-status`）
- 一品多码活动品实际派生与状态流转（属于一品多码能力，事实入口：`multiple-code`）
- 前台 C 端/采购端商品搜索与分类聚合（属于前台查询与商品运营，事实入口：`front-query-operations`）
- 限购与限销策略配置（分别属于 `purchase-restriction` 和 `sales-restriction`）

## 维护责任

- Owner：待确认
- Reviewer：待确认
- 复核周期：`90` 天
- 升级路径：`出现跨端数据权限越权或导出泄密时，升级至商品中心技术负责人与安全组`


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
| 商品池 | 归属于特定店铺或全平台的商品集合，分为全量商品池、自营商品池、合营商品池、三方商品池 | 运营管理端（众采后台/店铺后台） |
| 众采后台 | 九州众采平台管理端，具备跨店铺、全平台商品统揽与管理视角 | 平台管理员、类目运营 |
| 店铺后台 | 商家/门店后台；请求店铺和商户参数参与查询，当前列明入口不证明与可信身份强制绑定 | 入驻商户、单店运营、合营供应商 |
| Tab 类型 (ItemStoreListTabEnum) | 已上架(1)、库存预警(2)、未动销(3)、待上架(4)、首营审核中(5)、无Tab(6)等；枚举存在不代表每个入口均支持 | 商品池页面导航 |
| 在途订单提示 | V1 对非空结果查询状态1/4/7/8/17/18、起始时间为当前时间向前一个日历月的订单并填充；外部状态含义和实时性另验 | 商品池列表行对象 |

## 生命周期地图

以下分支属于不同入口，数量统计与导出不是每次列表查询的必经后续。

```text
V1 列表 -> 请求范围装配 -> Tab 互斥/分支 -> 列表服务 -> 非空结果的订单/销量/比价等组装
V1 数量 -> ZAD/ERP 标记装配 -> 各计数按自身过滤条件查询
V1 导出 -> 按方法与 Tab 查询 -> 选择表头与响应；downloadCheck 是独立预检入口
V2 列表 -> 查询 -> 按 isLoadPriceComparison 选择是否加载比价
V2 导出 -> echoInfo/searchAfter 参数续传 -> 返回数据与下一游标
```

V1 范围装配不能证明可信身份绑定；互斥返回之前可能已查询销售店铺。身份隔离、外调失败处理及导出调度分别核验。

## 系统入口与职责

| 入口类型 | 仓库或系统 | 入口 | 当前职责 |
|---|---|---|---|
| Web Controller | `item2/jzt-item-web` | `ItemStoreInfoController` | V1 列表参数装配、数量统计、导出及独立预检；不以参数装配证明授权 |
| Web Controller | `item2/jzt-item-web` | `ItemStoreInfoV2Controller` | V2 商品池列表、可选比价和游标导出；性能未运行验证 |
| Web Controller | `item2/jzt-item-web` | `ItemThirdStoreInfoController` | `thirdFindItemStoreList` 为已定位的三方列表入口；其完整统计/权限差异另行核验 |
| Dubbo Service | `item2/jzt-item-cc` | `ItemStoreInfoApiImpl` | `findItemPoolCount` 返回各自过滤口径的 V1 计数；多次查询不构成一致快照 |

## 生命周期文档

- [商品池查询与导出生命周期](lifecycle/pool-query-and-export.md)

## 规则索引

| 规则 | 含义 | 状态 |
|---|---|---|
| [POOL-AUTH-001](rules/POOL-AUTH-001.md) | 商品池查询范围装配与身份校验边界 | 有效 |
| [POOL-TAB-001](rules/POOL-TAB-001.md) | 商品池 Tab 映射与 V1 互斥返回规则 | 有效 |
| [POOL-COUNT-001](rules/POOL-COUNT-001.md) | 商品池 V1 数量统计与 ERP 标记装配 | 有效 |
| [POOL-AGG-001](rules/POOL-AGG-001.md) | 商品池 V1 聚合顺序与 V2 可选比价 | 有效 |
| [POOL-EXPORT-001](rules/POOL-EXPORT-001.md) | 商品池导出列选择、独立预检与 V2 游标参数 | 有效 |

## 完成条件

- V1 列表按当前请求条件装配店铺范围；可信登录身份与店铺/供应商绑定须另查外围拦截链，不认定租户隔离已验证。
- V1 命中两类互斥条件时返回空分页并跳过后续列表服务；此前的店铺集合查询不被撤回。未动销限制的是 pageIndex > 20000。
- 数量统计分别观察各字段过滤条件，不要求当前方法已提供统一事务快照或供应商隔离。
- V1 订单、销量、比价等外调及 V2 比价异常没有统一局部降级保证；逐项取得实际返回或异常证据。
- NO_TAB 的 `getHeaders` 不加入销售渠道列，不过滤智药通商品行。独立 `downloadCheck` 命中分支才检查 0/10000 边界；所有导出是否必经预检、文件生成与任务重试仍未验证。

## 任务理解卡

```text
业务能力：商品池
生命周期阶段：商品池查询与导出生命周期
业务范围维度：V1列表、V1数量、V1导出/独立预检、V2列表/导出；店铺和供应商参数不等于身份隔离
触发入口：ItemStoreInfoController / ItemStoreInfoV2Controller / ItemThirdStoreInfoController
适用规则：POOL-AUTH-001, POOL-TAB-001, POOL-COUNT-001, POOL-AGG-001, POOL-EXPORT-001
影响仓库或系统：jzt-item-web, jzt-item-cc, 订单中心, 供应计划中心, 比价中心, 营销中心
必要结果：按对应入口核对范围装配、互斥返回、独立计数、增强字段、表头和游标；可信身份与外部交付单独验证
当前源码约束：V1已上架Tab配非上架状态、待上架Tab配上架状态返回空；命中downloadCheck分支时count为0或超过10000拒绝；不推导所有导出必经预检
失败与补偿入口：逐个外调确认异常；仅三方导单系数局部catch已定位，任务中心重试及文件生成未验证
验证案例：以 verification/lifecycle-cases.md 的当前源码预期为准，业务测试未执行
来源冲突检查：旧隔离、降级和导出保证已按当前规则收窄；外围鉴权与交付仍待运行证据
```

## 查询建议

- 业务关键词：`商品池`、`众采商品池`、`店铺商品池`、`全量商品池`、`自营商品池`、`合营商品池`
- 核心符号：`ItemStoreInfoController`、`ItemStoreInfoV2Controller`、`ItemThirdStoreInfoController#thirdFindItemStoreList`、`ItemStoreInfoApiImpl`、`ItemStoreListTabEnum`
- 精确数据或合同：`/item/store/list`、`/item/store/count`、`/item/store/v2/list`、`findItemPoolCount`、`downloadCheck`、`getHeaders`

## 当前证据边界

Wiki 版本和仓库 commit 基线见 [.wiki-state.json](.wiki-state.json)。

2026-09-16 完成首轮从源码提炼与语义核验，覆盖 jzt-item-web 与 jzt-item-cc 的 Web/Dubbo 核心实现。

2026-09-20 本页按现有已审规则与必要当前源码修正导航，规则分别保留实际审校日期。本轮未执行业务请求；外围鉴权、外部调用、实际性能、导出文件与投影交付未运行验证。

## 持续补充待办

- [ ] 针对三方店铺商品池特定业务差异补充专属子规则
