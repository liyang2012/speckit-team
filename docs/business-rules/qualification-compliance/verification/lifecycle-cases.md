# 资质证照与合规 - 验证矩阵

| 编号 | 场景 | 关联规则 | 前提 | 动作 | 观察点 | 结果 |
|---|---|---|---|---|---|---|
| QC-V-001 | 上架食品类商品无注册证 | `QC-CERT-001` | 食品类商品 | 上架无注册证商品 | item_registration_unqualified_record表 | 生成unqualified_type=1的不合规记录 |
| QC-V-002 | 上架医疗器械类商品无注册证 | `QC-CERT-001` | 医疗器械类商品 | 上架无注册证商品 | item_registration_unqualified_record表 | 生成unqualified_type=2的不合规记录 |
| QC-V-003 | 30天缓冲期内补证审核通过 | `QC-CERT-001` `QC-CERT-002` | 缓冲期内尚未自动禁售；补证通过且命中待清理记录 | 上传并完成审核 | 目标不合规记录删除状态及审核结果 | 清理符合条件的缺证记录；仅上传或OCR匹配不证明已清理，事务后投影另验 |
| QC-V-004 | 30天后仍无注册证 | `QC-CERT-001` | 30天已过 | 定时任务触发 | item_store_forbid表和记录标记 | 自动禁售，is_auto_banned=1 |
| QC-V-005 | 商品分类从食品变更为非食品 | `QC-CERT-001` | 分类已变更 | 下次扫描触发 | 记录is_delete=1 | 下次扫描时自动移除不合规记录 |
| QC-V-006 | 同一商品同时被定时任务和DZSY通知处理 | `QC-CERT-001` | 并发触发 | 同时处理 | 记录数量唯一 | 先过滤已有记录；并发唯一性和外部副作用仍须实际验证，不由 REPLACE 推断仅处理一次 |
| QC-V-007 | DZSY通知证照已上传 | `QC-CERT-001` | DZSY已上传 | Consumer处理 | 记录+Redis+ES | 该通知入口需另取当前源码/消费证据；本卡确认的是恢复扫描清理 |
| QC-V-008 | 自营OCR与DZSY成功分支 | `QC-CERT-002` | 自营商品OCR匹配，DZSY未明确返回flag=false，且命中待恢复缺证记录 | 上传并等待自动审核执行 | 审核记录、缺证/不可售记录及事务后通知 | 按成功分支生成或更新审核通过记录并清理符合条件的缺证/不可售；OCR匹配本身不保证通过，运行结果未验证 |
| QC-V-009 | 自营商品上传注册证OCR不匹配 | `QC-CERT-002` | 自营商品 | 上传注册证 | 记录状态 | 非手签待人工审核；手签为签章中，不直接 FAIL |
| QC-V-010 | 三方商品提交审核 | `QC-CERT-002` | 三方商品 | 提交审核 | audit_status=0 | 非手签待审核；手签先签章中；不走该 OCR |
| QC-V-011 | 需要OCR的证照类型 | `QC-CERT-002` | 证照类型为SPZCBAZ/YLQXBAPZ/YLQXZCZ | 提交审核 | 日志确认OCR调用 | 补证 autoAuditLicense 使用首组证照图片；与证照修改流程的类型映射分开 |
| QC-V-012 | 不需要OCR的证照类型 | `QC-CERT-002` | 其他证照类型 | 提交审核 | 日志确认无OCR调用 | 补证流程不能按“其他类型”推断跳过 OCR |
| QC-V-013 | 同一记录并发提交审核 | `QC-CERT-002` | 并发提交 | 同时审核 | 只有一个审核记录 | 分别检查两秒锁、手签状态CAS和异步事务；不能仅由锁断言所有并发只成功一条 |
| QC-V-014 | OCR通过但DZSY推送失败 | `QC-CERT-002` | DZSY推送失败 | 审核完成 | audit_status和qualification_status | 审核状态为FAIL，不合规记录保留 |
| QC-V-015 | 自营审核通过发送MQ | `QC-CERT-003` | 自营审核通过 | Consumer处理 | item_store_info.item_basic_id/license_status及签章接口返回 | 核对具名字段和签章分支；此 consumer 不保存 signature_license_url，外部结果另验 |
| QC-V-016 | 三方审核通过发送MQ | `QC-CERT-003` | 三方审核通过 | Consumer处理 | DZSY有对应商品 | Consumer创建DZSY商品（如不存在） |
| QC-V-017 | DZSY商品按itemBasicId查不到 | `QC-CERT-003` | itemBasicId非空且按ID查询结果为空，同时提供primaryCode | Consumer获取旧资料 | 按ID查询调用和按primaryCode查询未调用 | 获取旧资料仅走按ID分支，空结果不回退primaryCode；后续证照步骤另验 |
| QC-V-018 | 签章流水号为空 | `QC-CERT-003` | 更新证照得到itemBasicId，但签章返回signatureCode为空 | Consumer处理签章结果 | item_store_info.license_status | 回写CHANGE_FALSE；本链不写stamp_status，抛异常与空流水号分支分别验证 |
| QC-V-019 | 同一商品同时推送多个MQ | `QC-CERT-003` | 并发推送 | 多个MQ同时消费 | DZSY商品唯一 | 外部幂等性未验证，需检查重复消费结果 |
| QC-V-020 | DZSY接口超时 | `QC-CERT-003` | 接口超时 | 等待重试 | MQ消费日志 | 仅抛异常进入重试；计数16后只记日志 |
| QC-V-021 | 国家医保type=1新增 | `QC-MED-001` | 国家医保type=1 | 新增记录 | 表和Redis key | 按baseNo存储，Redis缓存更新 |
| QC-V-022 | 地方医保type=2区域不重叠 | `QC-MED-001` | 区域不重叠 | 新增type=2记录 | 记录 | 正常插入 |
| QC-V-023 | 导入区域"42"与已有"4201"重叠 | `QC-MED-001` | 同类型同标识已有交叉地区 | 普通导入校验 | 校验结果 | 双向startsWith检测到重叠；页面只比较各提交组内部 |
| QC-V-024 | 覆盖导入区域"42"已有"4201" | `QC-MED-001` | 区域覆盖导入 | 导入操作 | 记录变化 | 删除"4201"后插入"42" |
| QC-V-025 | 5秒内重复提交 | `QC-MED-001` | 重复提交 | 再次提交 | 返回错误 | 仅对应 SYS/SALE 页面保存锁明确失败时拒绝；Redis异常可能放行 |
| QC-V-026 | 删除type=4 | `QC-MED-001` | type=4记录 | 删除操作 | 两种类型记录 | 同时删除type=2和type=3 |
| QC-V-027 | 并发导入同一baseNo | `QC-MED-001` | 并发导入 | 同时导入 | 最终数据一致 | 导入入口不能继承页面保存锁保证，需独立并发验证 |
| QC-V-028 | 保存后ES查询医保信息 | `QC-MED-001` | 已保存医保信息 | 查询ES | ES文档 | 需实际 MQ 消费与 ES 查询验证 |
| QC-V-029 | 三方中药商品有追溯码 | `QC-TRACK-001` | 有追溯码 | 查询商品 | trackingCodeFlag=1 | A类中西成药有追溯码仅通过本门禁，不证明满足所有上架条件 |
| QC-V-030 | 三方中药商品设置追溯码为"无" | `QC-TRACK-001` | 追溯码设为"无" | 修改追溯码 | 返回错误 | 三方关闭ERP同步、A类中西成药B2B已上架、设置无码同时成立才拒绝 |
| QC-V-031 | 三方中西成药无追溯码且已上架B2B | `QC-TRACK-001` | 无追溯码已上架B2B | 检测触发 | shelf_status和stop_reason | A类中西成药符合筛选则调用下架；需检查业务返回与最终状态 |
| QC-V-032 | syncErpTrackingCodeFlag=1 | `QC-TRACK-001` | ERP同步标志开启 | 同步操作 | tracking记录被删 | 删除自定义记录，用ERP数据 |
| QC-V-033 | 自营商品无追溯码 | `QC-TRACK-001` | 自营商品 | 无追溯码检测 | 商品仍在上架 | 不触发自动下架 |
| QC-V-034 | 追溯码变更后ES查询 | `QC-TRACK-001` | 追溯码已变更 | 查询ES | ES文档 | 三方基础信息MQ、自营可用Kafka；分别验收ES |
| QC-V-035 | 默认仓库效期更新 | `QC-VALID-001` | 默认仓库 | 效期变更 | 两表数据 | item_store_info_ext和warehouse_storage同时更新 |
| QC-V-036 | 非默认仓库效期更新 | `QC-VALID-001` | 非默认仓库 | 效期变更 | ext表无变化 | 仅warehouse_storage更新 |
| QC-V-037 | ERP返回空数据 | `QC-VALID-001` | ERP返回空 | 同步操作 | MQ消息和重试记录 | 发送延迟MQ重试（最多1次） |
| QC-V-038 | 批量补全无有效期有库存商品 | `QC-VALID-001` | 无有效期有库存 | 批量补全 | ext表数据 | 逐条MQ获取效期 |
| QC-V-039 | 同一商品同时触发效期同步 | `QC-VALID-001` | 并发触发 | 同时同步 | 数据一致 | 未声明整体事务/并发顺序；需独立验证 |
| QC-V-040 | DataX同步后ES查询 | `QC-VALID-001` | DataX已同步 | 查询ES | ES文档lvalidity/fvalidity | 源码仅注释后续DataX路径，运行效果待验证 |
| QC-V-041 | 审核解除通知活动品 | `QC-CERT-002` | 人工或 OCR 成功解除单品/批量原品注册证不可售 | 提交原品事务 | 原品 MQ、活动品 DB/Redis 聚合类型及消费结果 | 全部目标原品在提交后通知；活动品按原品剩余不可售记录同步，不强制可售；参见 MC-V-048/050 |
| QC-V-042 | 审核未提交或未解除 | `QC-CERT-002` | 回滚、审核单不存在、证照为空或批量无匹配 | 执行审核相应分支 | 两类 MQ 和提交回调 | 不产生本次原品/活动品可售刷新；参见 MC-V-049 |
| QC-V-043 | 导入可空字段与价格位数 | `QC-MED-001` | 身份和地区有效，空价空分类或八位整数价格 | checkData/checkStoreData | 校验结果 | 空价/分类不因这两字段失败；八位整数即使在比较上限仍因正则拒绝 |
| QC-V-044 | 页面编辑与导入门禁分离 | `QC-MED-001` | 非空type与子项列表；输入不满足导入价格/分类条件 | 页面saveOrupdateMedicalInsurance | 调用和校验 | 不调用导入校验；只检查已声明的外层字段/默认值/每组地区重复，不视为数据库唯一性 |

2026-09-19 源码审校：上表是待执行案例定义，不代表业务自动化或运行验收已通过。
