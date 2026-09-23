# 医保生命周期验证矩阵

| 编号 | 场景 | 关联规则 | 前提 | 动作 | 观察点 | 结果 |
|---|---|---|---|---|---|---|
| MED-V-001 | 国家医保导入正常路径 | `MED-001`,`MED-002` | 两个不同有效基本码，type1，价格/分类可空且地区有效 | importMedicalInsuranceSetting | DB和发送参数 | 插入后发送输入列表；缓存/ES落地需独立观察 |
| MED-V-002 | 价格正则和比较边界 | `MED-002` | 0.01、9999999.99、99999999.99、0、空价 | checkData/checkStoreData | 校验 | 前两者可通过价格检查，八位整数及0拒绝，空价不因价格失败 |
| MED-V-003 | 显式ID活动品排除范围 | `MED-002` | 显式ID商品isDuplicate1；另有ERP+io解析请求 | checkStoreData | 分支 | 显式ID分支拒绝；ERP解析分支没有相同活动品判断，不泛化拒绝 |
| MED-V-004 | 国家医保同 baseNo 唯一 | `MED-001` | 同一 baseNo 已有一条 type=1 | 再次导入同 baseNo | 校验结果 | 拒绝，提示唯一性冲突 |
| MED-V-005 | 区域交叉检测 | `MED-003` | 已存在区域 "42" 的平台地方医保 | 导入区域 "4201" 的同 baseNo 记录 | 校验结果 | `startsWith` 判定重叠，拒绝导入 |
| MED-V-006 | 覆盖导入物理删除 | `MED-003` | 已存在区域交叉旧记录 | `importMedicalInsuranceSettingWithOverride` | DB | 交叉旧记录被 `DELETE FROM` 物理删除，新记录插入 |
| MED-V-007 | 差量保存三态对比 | `MED-004` | 提交列表含 1 更新（medicalId 存在）、1 新增（无 medicalId）、DB 另有 1 条未提交 | `saveOrupdateMedicalInsurance` | DB | 更新生效、新增插入、未提交记录 `removeByIds` 逻辑删除（is_delete=1） |
| MED-V-008 | type=4 组合删除 | `MED-004` | 存在平台+店铺组合配置 | `delMedicalInsurance`（type=4） | DB | `batchDeleteByItem` 执行逻辑删除，缓存 key 删除，消息发出 |
| MED-V-009 | 删除后缓存同步 | `MED-005` | 对应缓存 key 有值 | 删除配置 | Redis | 缓存 key 被删除 |
| MED-V-010 | 缓存消息按组覆盖 | `MED-005` | 单type且每个身份记录完整的消息 | 缓存消费者 | Redis | 每key del+set该消息组；与DB相等以完整组前提为限 |
| MED-V-011 | 店铺区域消息映射 | `MED-006` | type3区域配置 | ItemMedicalAreaListener | Kafka消息 | yibaoItemArea、商品esId、配置esIndex正确；发送Future未等，ES需运行验收 |
| MED-V-012 | 无配置区域消息 | `MED-006` | 查询配置为空，目标商品存在 | setYiBaoArea | Kafka字段 | 对应字段字符串null，非JSON null；下游查询兼容未验证 |
| MED-V-013 | 展示优先级和未命中 | `MED-007` | 3/2/1同时匹配；另一个DTO预置旧值且全不匹配 | fillMedicalInsurancePrice | DTO | 首个type3匹配胜出；未命中DTO旧值不在此方法清空 |
| MED-V-014 | 黑名单店铺过滤 | `MED-007` | 店铺命中 `storeModelTypes`（largeCategory=1） | `checkMedicalBlack` + 展示 | 展示结果 | 该店铺跳过平台/国家医保叠加，仅保留店铺医保 |
| MED-V-015 | 黑名单指定ID事务与通知 | `MED-008` | 请求指定旧ID和新集合 | saveItemMedicalStoreBlackSetting | DB/Rabbit | 仅指定旧ID逻辑删除、插入、commit，再广播；发送失败不能回滚已提交DB |
| MED-V-016 | 黑名单启动加载及空列表 | `MED-008` | 静态DTO已new且两个列表为空 | 初始化和getMap/getList | DB调用/内存 | PostConstruct load；内部空列表不等于整个DTO为空，不保证查询时重载 |
| MED-V-017 | 活动品医保 DB 联动 | `MED-009` | 原品有 2 条店铺医保，挂 1 个活动品 | 修改原品医保配置 | DB | 活动品记录先 `batchDeleteByItemStoreIds` 物理删除后重建为原品最新记录 |
| MED-V-018 | 活动品缓存身份改写 | `MED-009` | 原品type3缓存有两条记录 | UPDATE_REDIS_ITEM_MEDICAL_INSURANCE_SETTING | Redis/MQ | 记录内itemStoreId改活动品ID，del/set后发区域事件；不是原JSON字节复制 |
| MED-V-019 | 活动品删除清理 | `MED-009` | 活动品有医保记录 | 删除活动品 | DB | `physicalDelDBItemMedicalInsuranceSetting` 物理删除活动品医保记录 |
| MED-V-020 | 全量初始化真实范围 | `MED-010` | 2500条有效记录；再模拟查询异常 | initMedicalInsuranceCacheJobHandler | 区域MQ/任务结果 | 正常3页仅发区域ES不改Redis；内部异常可吞掉后Job仍成功 |
| MED-V-021 | 时间范围分页补发 | `MED-010` | type3和startDate/endDate | batchSendMedicalInsuranceByTime | MQ页内容 | 按update_time日边界、is_delete0、medicalId排序500页；空页不发 |
| MED-V-022 | 消费者严格计数边界 | `MED-006` | 处理异常且reconsumeTimes15/16/17 | 两个consumer onMessage | 异常 | 15和17抛，16告警后不抛；此前副作用可能已发生 |
| MED-V-023 | 防重锁范围与故障 | `MED-002`,`MED-004` | SYS或SALE同storeId；Redis抛异常 | 页面保存 | 锁/响应 | 5秒setIfAbsent false拒绝不排队；异常true继续，不能保证无重复 |
| MED-V-024 | 覆盖导入失败中间态 | `MED-003` | 覆盖导入在插入阶段失败 | 覆盖导入 | DB | 旧记录已物理删除、新记录未写入，无事务回滚，配置处于中间态（当前代码风险） |
| MED-V-025 | delMedicalInsurance 空入参 | `MED-004` | 请求体为 null | `delMedicalInsurance` | 响应 | Controller 无非空校验，Service 取 `getMedicalInsuranceType()` 存在 NPE 风险（当前代码风险） |

| MED-V-026 | 分页或时间子集覆盖 | `MED-005`,`MED-010` | 同key两条记录，只有一条在时间范围或当前页 | 消费该部分消息 | Redis记录集合 | 全key被覆盖成局部集合；现状风险，不能验收为完整修复 |
| MED-V-027 | 混合type与空数组 | `MED-006`,`MED-010` | 消息含type1+3；另一次[] | 缓存consumer | 类型/异常 | 混合类型按首条处理整批；空数组get0异常 |
| MED-V-028 | 非法任务参数扩大范围 | `MED-010` | jobParam不是合法JSON | 时间补发 | 查询条件 | 仅warn后继续；未赋值筛选条件缺失，可能变全类型全时段 |
| MED-V-029 | 页面与导入校验分离 | `MED-001`,`MED-002` | 页面提交非空非法type或不符导入的价格/分类 | 页面保存 | 校验调用/返回 | 不调用checkData/checkStoreData，QO无范围约束；不假定与导入同门禁 |
| MED-V-030 | 黑名单运行接收边界 | `MED-008` | handler声明autoStartupfalse，实际启动状态未知 | 读取配置/受控运行验证 | 容器和各实例内存 | 需确认监听启动与消费；DB成功不证明广播生效 |
| MED-V-031 | 区域重复通知 | `MED-006` | 缓存消息N条同type有效记录 | handle | 区域生产者调用 | 缓存写前2N次区域事件；重复消费影响须运行核验 |

## 覆盖要求

MED-001至010均有稳定编号案例；正常流程和失败边界分开验收。新增V-026～031覆盖部分记录缓存、混合类型、任务参数、入口校验差异与运行监听边界。本轮只是源码审校与案例修订，未执行这些业务测试。

## 本轮审校与历史执行边界（2026-09-19）

纠正旧矩阵：八位价格上限不会通过正则；黑名单空列表不保证惰性加载；5秒锁故障放行；缓存内容只等于消息组；活动品改写内部ID；MQ异常计数按==16；init只补区域ES且会吞异常。下面2026-08-21执行文字原样作为历史记录保存，不作为当前代码/本轮结果。其“无对账”“惰性加载”“仅type3双发送”等泛化说法以本轮规则为准。历史128测试声明本轮未重新核实执行产物。

## 执行记录

本次矩阵为首次建立基线（2026-08-21），案例均来自当前源码静态核验的声明结果，尚未在生产环境逐条执行。每次执行至少记录输入、核心业务对象 ID、命中规则、各观察点结果、补偿输入和最终结论；无法访问的系统（如线上 ES 索引内容、RabbitMQ 消费确认）标记 `未验证`，不能由其他结果推断成功。

### 单元测试固化执行（2026-08-21）

医保主题单元测试两批全量实施完成：4 个仓库共 11 个测试类、128 个测试全部通过（JUnit + Mockito 纯单测，集成测试连本地 master 库；JDK 11 + Gradle 6.7）。全部为现状固化，未修改任何业务代码。

| 仓库 | 测试类 | 覆盖案例 | 测试数 | 结果 |
|---|---|---|---|---|
| item2/jzt-item-web（jzt-item-api） | ItemMedicalInsuranceSettingControllerTest | MED-V-025 空入参 NPE 风险固化、Controller 校验兜底 | 32 | 通过 |
| jzt-item-consumer | ItemMedicalRedisAndEsListenerTest | MED-V-010 缓存写入、MED-V-011 附注 sendMq 双循环 2N 固化、MED-V-022 onMessage 重试 | 8 | 通过 |
| jzt-item-consumer | ItemMedicalAreaListenerTest | MED-V-011 type=3 yibaoItemArea、MED-V-012 无配置写 "null"、type=1/2 字段映射、MED-V-022 onMessage 重试 | 10 | 通过 |
| jzt-item-consumer | ItemStoreInfoActiveMinApiImplMedicalTest | MED-V-017/018/019 一品多码 DB/缓存/删除联动 | 15 | 通过 |
| item2/jzt-item-cc（jzt-item-server） | ItemMedicalInsuranceSettingApiImplDiffSaveTest | MED-V-007 差量三态对比 | 14 | 通过 |
| item2/jzt-item-cc（jzt-item-server） | ItemMedicalInsuranceSettingApiImplIntegrationTest | MED-V-005 区域交叉检测、MED-V-006 覆盖导入物理删除 | 7 | 通过 |
| item2/jzt-item-cc（jzt-item-server） | ItemMedicalStoreBlackSettingApiImplTest | MED-V-015 先删后插顺序、事务提交/回滚、广播触发 | 8 | 通过 |
| item2/jzt-item-cc（jzt-item-server） | ItemMedicalStoreBlackSettingApiImplIntegrationTest | MED-V-015 deleteBatchIds 逻辑删除语义（is_delete=1） | 5 | 通过 |
| item2/jzt-item-cc（jzt-item-server） | ItemMedicalInsuranceSettingApiImplJobPagingTest | MED-V-021 时间范围分页补发（500/页、空页跳过、非法参数仅告警、异常抛 RuntimeException） | 8 | 通过 |
| item-front/item-front-server（item-front-service） | ItemStoreInfoMergeServerImplMedicalTest | MED-V-013 医保价展示叠加、MED-V-014 黑名单过滤 | 17 | 通过 |
| item-front/item-front-server（item-front-service） | ItemMedicalStoreBlackSettingToLocalHandlerTest | MED-V-015 广播消费刷新内存、Dubbo 异常吞掉不重回队列 | 4 | 通过 |

执行中确认并固化的现状（与更正后矩阵一致，均未改业务代码）：

- MED-V-015 声明更正：黑名单保存路径的"先删"是 `deleteBatchIds` 逻辑删除（is_delete=1），非物理删除；查询侧 `is_delete=0` 过滤使业务效果等价删除。矩阵原"物理删除"声明与代码行为冲突，按"代码行为 > 需求文档"原则已更正。
- type=3 缓存写入时 `sendMq` 双循环重复发送（实际 2N 次，MED-V-011 附注）。
- 缓存 Listener 收到空数组事件 `event="[]"` 时 `get(0)` 抛 IndexOutOfBoundsException（新增已知风险，未在矩阵单列案例）。
- 一品多码同步 `syncActiveItemMedicalInsuranceSetting` 异常仅 warn 吞掉（MED-V-017 假设链路成功的边界）。
- `batchSendMedicalInsuranceByTime` 每页非空才发 MQ；jobParam 解析失败仅告警；异常抛 RuntimeException("批量发送医保配置数据失败")。
- onMessage 重试语义：reconsumeTimes==16 吞异常，否则抛 RuntimeException 触发重投。

未覆盖项：MED-V-016 黑名单内存惰性加载、MED-V-020 全量初始化 Job、MED-V-023 并发防重锁、MED-V-024 覆盖导入中间态仍为静态核验声明，未纳入本次单元测试执行；黑名单 handler `autoStartup="false"` 的运行时启动配置仍需在运行环境复核（MED-V-015 广播生效前提）。
