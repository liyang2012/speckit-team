# 医保业务规则

本目录是商品域医保配置的业务事实入口，记录当前已核验的规则、生命周期、完成条件、风险和验证口径。

医保配置按"国家医保（type=1）、平台地方医保（type=2）、店铺地方医保（type=3）"三级类型维护医保价、医保分类和生效地区，并投影到 Redis 缓存、商品搜索 ES、一品多码活动品和前台医保价展示；医保店铺黑名单控制哪些店铺不叠加平台地方医保和国家医保。

## 能力边界

**包含**

- 医保配置表 `item_medical_insurance_setting` 的导入、查询、差量保存、覆盖导入和删除
- 三级医保类型体系与唯一性、区域交叉去重约束
- 医保价、医保分类、生效地区的导入校验与防重提交
- Redis 缓存投影（`cache:MEDICAL_INSURANCE_SETTING_CACHE:<type>:<baseNo|itemStoreId>`）与读取
- ES 投影（RocketMQ `item-cc_medical_info_to_redis_and_es`、`item-cc_medical_area_to_es` → Kafka `JZZC_ITEM_YIBAO` → `yibaoBaseArea`/`yibaoStoreBaseArea`/`yibaoItemArea`）
- 医保店铺黑名单 `item_medical_store_black_setting` 的维护、FANOUT 广播与前台内存同步
- 一品多码活动品的医保配置、医保缓存联动
- 医保缓存初始化与按时间范围补发两个 XXL-Job 补偿任务

**不包含**

- 注册证、许可证、检验报告等资质证照业务（事实入口：`qualification-compliance`）
- 追溯码与效期管理（事实入口：`qualification-compliance`）
- 商品"是否医保"店铺属性本身的历史审核链路（`isMedicalInsurance` 属门店商品属性，其变更审核属于商品变更与审核；本能力只覆盖医保配置表与医保价展示投影）
- ERP 同步其他商品数据（属于集成与数据一致性），医保配置表没有 ERP 同步入口，`未验证` 是否存在外部写入

## 维护责任

- Owner：待确认
- Reviewer：待确认
- 复核周期：`90` 天
- 升级路径：`出现医保结算异常、医保码与价格投影脱节或政策合规处罚风险时，升级至商品中心技术负责人与合规组`


责任核验（2026-09-19）：原登记团队未找到可核实的指派记录，保留在全库治理原始基线与责任核验清单；不将代理源码审校等同于团队责任确认。实际审校者见 review.json。
## 证据规则

证据优先级：

1. 当前代码行为。
2. 已确认的业务人员口径。
3. 需求或设计文档。

来源冲突时，保留冲突和影响范围，不自行融合。

## 术语与对象

| 术语或对象 | 当前含义 | 适用范围 |
|---|---|---|
| 医保配置 | `item_medical_insurance_setting` 中一条按商品或基本码维护的医保价/分类/地区记录 | 标品、门店商品 |
| 医保类型（medicalInsuranceType） | 1 国家医保、2 平台地方医保、3 店铺地方医保、4 平台加店铺地方医保（仅用于删除组合） | 全部 |
| 医保分类（medicalInsuranceClass） | 1 甲类、2 乙类 | 全部 |
| 生效地区（effectiveRegion） | 省份/城市区域编码，英文分号分隔；空值在导入/页面编辑时补源码固定省级编码列表 | 全部 |
| 国家医保价（medicalInsurancePrice） | 医保配置中维护的医保支付价，前台以 `medicalPayprice` 展示 | 标品、门店商品 |
| 医保店铺黑名单 | `item_medical_store_black_setting`，按店铺类型或店铺单位阻止叠加平台地方/国家医保 | 门店商品 |
| 医保缓存 Key | `cache:MEDICAL_INSURANCE_SETTING_CACHE:<type>:<key>`，type 3 用 itemStoreId，其余用 baseNo | 全部 |
| ES 医保区域字段 | `yibaoBaseArea`（国家）、`yibaoStoreBaseArea`（平台地方）、`yibaoItemArea`（店铺） | 商品搜索 |

## 生命周期地图

```text
医保配置维护（Excel 导入 / 覆盖导入 / 页面差量编辑）
  -> 导入校验：基本码/商品存在；价格分类可空，非空价七位整数约束；地区有效、≤1000行；页面编辑门禁不同
  -> 导入区域去重：国家医保重复baseNo拒绝；地方/店铺前缀交叉拒绝；不是数据库唯一性保证
  -> 保存：差量（更新/插入/逻辑删除）或覆盖（区域交叉物理删除后插入）
  -> 投影：按提交/消息集合覆盖Redis，区域MQ查库后发送Kafka，活动品另行联动
  -> 前台：按3/2/1顺序选择首个省/市精确匹配；黑名单只读3

失败路径
  -> MQ处理异常时仅reconsumeTimes==16不再抛，其他计数重抛
  -> XXL-Job init仅补区域ES；时间补发须先校验批次类型与每个缓存身份的完整组
```

生命周期完成须分别证明DB、Redis完整记录集合、区域ES及活动品投影；当前实现的消息或任务返回不能单独证明一致。

## 系统入口与职责

| 入口类型 | 仓库或系统 | 入口 | 当前职责 |
|---|---|---|---|
| HTTP | jzt-item-web | `POST /item/medicalInsurance/importMedicalInsuranceSetting` | 导入国家/平台地方医保（≤1000 行） |
| HTTP | jzt-item-web | `POST /item/medicalInsurance/importMedicalInsuranceSettingWithOverride` | 店铺医保覆盖导入（区域交叉物理删除） |
| HTTP | jzt-item-web | `POST /item/medicalInsurance/importStoreMedicalInsuranceSetting` | 导入店铺医保 |
| HTTP | jzt-item-web | `POST /item/medicalInsurance/saveOrupdateMedicalInsurance` | 页面差量新增/修改/删除（防重锁） |
| HTTP | jzt-item-web | `POST /item/medicalInsurance/delMedicalInsurance` | 批量删除（逻辑删除） |
| HTTP | jzt-item-web | `POST /item/medicalInsurance/queryMedicalInsuranceList` | 列表查询 |
| HTTP | jzt-item-web | `POST /item/medicalInsurance/setMedicalInsuranceCaches` | 批量设置医保缓存（当前为空实现） |
| HTTP | jzt-item-web | `POST /item/medicalInsurance/saveItemMedicalStoreBlackSetting` | 保存医保店铺黑名单 |
| Dubbo | jzt-item-cc | `ItemMedicalInsuranceSettingApi` | 医保配置核心维护与查询 |
| Dubbo | jzt-item-cc | `ItemMedicalStoreBlackSettingApi` | 医保店铺黑名单维护 |
| RocketMQ | jzt-item-cc → jzt-item-consumer | `item-cc_medical_info_to_redis_and_es` | 医保信息写入缓存和 ES |
| RocketMQ | jzt-item-cc → jzt-item-consumer | `item-cc_medical_area_to_es` | 医保区域同步至 ES |
| Kafka | jzt-item-consumer → ES | `KafkaTopic.JZZC_ITEM_YIBAO` | 医保区域字段写入商品搜索 ES |
| RabbitMQ | jzt-item-cc → item-front-server | `item_medical_store_black_setting_exchange` | 黑名单 FANOUT 广播 |
| XXL-Job | jzt-item-cc | `initMedicalInsuranceCacheJobHandler` | 遍历有效记录补发区域ES消息，不写Redis |
| XXL-Job | jzt-item-cc | `batchSendMedicalInsuranceByTimeJobHandler` | 按时间范围批量发送医保配置数据 |

## 生命周期文档

- [导入与维护生命周期](lifecycle/import-lifecycle.md)
- [缓存与 ES 投影生命周期](lifecycle/cache-es-projection.md)
- [医保店铺黑名单生命周期](lifecycle/blacklist-lifecycle.md)
- [一品多码医保联动生命周期](lifecycle/multiple-code-sync.md)

## 规则索引

| 规则 | 含义 | 状态 |
|---|---|---|
| [MED-001](rules/MED-001.md) | 医保三级类型体系与标识维度 | 有效 |
| [MED-002](rules/MED-002.md) | 导入校验与价格/分类/地区约束 | 有效 |
| [MED-003](rules/MED-003.md) | 区域交叉去重与覆盖导入物理删除 | 有效 |
| [MED-004](rules/MED-004.md) | 差量保存与删除语义（逻辑删除 vs 物理删除） | 有效 |
| [MED-005](rules/MED-005.md) | 医保缓存投影与读取 | 有效 |
| [MED-006](rules/MED-006.md) | ES 医保区域字段投影 | 有效 |
| [MED-007](rules/MED-007.md) | 前台医保价展示与黑名单过滤 | 有效 |
| [MED-008](rules/MED-008.md) | 医保店铺黑名单维护与广播 | 有效 |
| [MED-009](rules/MED-009.md) | 一品多码医保配置联动 | 有效 |
| [MED-010](rules/MED-010.md) | 医保定时补偿任务 | 有效 |

## 完成条件

- 导入/保存后：按具体入口检查记录及区域门禁，不能把导入检查扩展成所有写入口或DB约束
- 删除后：逻辑删除标记生效，对应 Redis 缓存键被删除，ES 医保区域字段更新或置空
- 缓存：`cache:MEDICAL_INSURANCE_SETTING_CACHE:<type>:<key>` 内容与 DB 一致
- ES：商品搜索索引中 `yibaoBaseArea`/`yibaoStoreBaseArea`/`yibaoItemArea` 与配置一致
- 一品多码：活动品的医保配置与 Redis 缓存跟随原品变化
- 黑名单：保存后 FANOUT 广播，前台内存黑名单刷新，命中店铺不叠加平台/国家医保

## 任务理解卡

```text
业务能力：医保配置与医保店铺黑名单
生命周期阶段：导入校验、差量维护、删除、覆盖导入、缓存/ES 投影、黑名单广播、一品多码联动、定时补偿
业务范围维度：医保类型（1/2/3/4）、医保分类（甲/乙）、生效地区、店铺、基本码、商品
触发入口：/item/medicalInsurance/* 系列 HTTP 接口、RocketMQ 两个 topic、RabbitMQ FANOUT、两个 XXL-Job
适用规则：MED-001 ~ MED-010
影响仓库或系统：jzt-item-web、jzt-item-cc、jzt-item-consumer、item-front-server、MySQL、Redis、ES、RocketMQ、Kafka、RabbitMQ
必要结果：DB 记录、Redis 缓存、ES 医保区域字段、一品多码活动品、前台黑名单内存一致
必须分别验证：导入去重门禁；每个缓存身份记录集合完整；type3按itemStoreId，其余正常type按baseNo；展示type与配置type分开
失败与补偿入口：MQ异常==16日志返回；init仅区域ES且可能吞错；时间任务有范围/完整组前提
验证案例：verification/lifecycle-cases.md MED-V-001 起
来源冲突检查：无已知冲突
```

## 查询建议

- 业务关键词：`医保、医保配置、医保价、医保分类、甲类、乙类、医保区域、医保黑名单、medical insurance`
- 核心符号：`ItemMedicalInsuranceSettingApiImpl、ItemMedicalInsuranceSettingController、ItemMedicalStoreBlackSettingApiImpl、ItemMedicalRedisAndEsListener、ItemMedicalAreaListener、ItemStoreInfoMergeServerImpl`
- 精确数据或合同：`item_medical_insurance_setting、item_medical_store_black_setting、cache:MEDICAL_INSURANCE_SETTING_CACHE、item-cc_medical_info_to_redis_and_es、item-cc_medical_area_to_es、JZZC_ITEM_YIBAO、yibaoBaseArea、yibaoStoreBaseArea、yibaoItemArea`

## 当前证据边界

Wiki 版本和仓库 commit 基线见 [.wiki-state.json](.wiki-state.json)。

核验日期：2026-09-19（源码审校，非本轮运行测试）。已覆盖：三级类型体系、导入校验、区域去重、差量保存/覆盖导入/删除语义、Redis 缓存、ES 投影、前台展示与黑名单过滤、黑名单广播、一品多码联动、两个 XXL-Job。未覆盖：`setMedicalInsuranceCaches` 空实现的历史分页重建逻辑（代码已注释）、黑名单 FANOUT handler `autoStartup=false` 的实际启动配置、`item_medical_insurance_setting` 是否存在 DataX/ERP 外部写入（标记 `未验证`）。

## 持续补充待办

- [ ] **[open]** **[P1]** 核验 `ItemMedicalStoreBlackSettingToLocalHandler` 的 `autoStartup="false"` 实际启动配置（应用启动类或配置文件中是否通过其他方式注册该 listener），确认黑名单广播在生产是否真正生效。
- [ ] **[open]** **[P1]** 核验 `setMedicalInsuranceCaches` 空实现的影响面：是否存在外部调用方依赖该方法重建缓存；若无人调用，确认是否可废弃该入口。
- [ ] **[open]** **[P2]** 核验 `ItemMedicalRedisAndEsListener#handle` 中 `sendMq` 被重复调用两轮（先逐条循环、分组时再次循环）导致 `medical_area_to_es` 消息重复发送的线上影响（两轮共2N次；真实Kafka/ES顺序与重复投递影响仍需运行证据）。
- [ ] **[open]** **[P2]** 核验 `delMedicalInsurance` 入参为 null 时的 NPE 风险（Controller 未做非空校验，Service 中 `delItemMedicalInsuranceQO.getMedicalInsuranceType()` 在 if 块外直接调用）。

## 2026-09-19 源码审校补充

10条规则及4篇生命周期按当前源文件重新审校，详见每卡四项assessment。发现并登记：页面与导入门禁差异、覆盖删除非原子、局部批次覆盖缓存、混合type、init吞错及广播/前台内存边界。责任人仍待实际指派；本轮不连接中间件，不发布快照。
