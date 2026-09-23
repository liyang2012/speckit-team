# 上下架与可售状态验证矩阵

2026-09-19 按当前源码修正预期；所有业务场景本轮均未运行，仅完成源码及文档治理。以下结果是待执行预期，不是测试通过记录。

| 编号 | 场景 | 关联规则 | 前提 | 动作 | 观察点 | 结果 |
|---|---|---|---|---|---|---|
| SS-V-001 | 新品创建后检查渠道状态 | `SS-SHELF-006` | 新品创建完成 | 检查渠道状态 | item_store_info_channel_status | 按渠道新建记录，channelShelfStatus = 1(待上架) |
| SS-V-002 | 手动上架（B2B 渠道，无审核配置） | `SS-SHELF-001` `SS-SHELF-002` | B2B 渠道，无审核 | 手动上架 | 渠道表和变更日志 | 渠道表 channelShelfStatus = 3，主表聚合更新，item_change_log.changeType = 4 或 5，B2B 推送诊所/比价中心/灯塔 |
| SS-V-003 | 手动下架（指定渠道，含下架原因） | `SS-SHELF-001` `SS-SHELF-003` | 指定渠道已上架 | 手动下架 | stopReason 和单日计数 | 渠道表 channelShelfStatus = 2，stopReason 写入，单日下架计数 +1 |
| SS-V-004 | 自动下架（90日无库存） | `SS-SHELF-005` | 90日无库存 | 定时任务触发 | stopReason 和 changeType | stopReason = 2，changeType = 29(AUTO_PUT_DOWN)，操作人 = "系统" |
| SS-V-005 | 自动上架（库存恢复） | `SS-SHELF-005` | 库存恢复 | 定时任务触发 | changeType | 渠道表 channelShelfStatus = 3，changeType = 19(AUTO_PUT_ON)，操作人 = "系统" |
| SS-V-006 | 多渠道部分上架 | `SS-SHELF-002` | B2B 已上架 + 智药通已下架 | 查询主表 | shelfStatus = 3 | B2B 已上架 + 智药通已下架 -> 主表 shelfStatus = 3（任一渠道已上架） |
| SS-V-007 | 上架审核通过后执行 | `SS-SHELF-001` | 审核已通过 | 执行上架 | changeLogType | updateShelfStatus(PUT_ON) 被调用，changeLogType 由审核流程传入 |
| SS-V-008 | 单日下架达到上限 | `SS-SHELF-003` | 单日下架已达上限 | 尝试下架 | ItemException | 抛出 ItemException("单日下架数量已达上限<limit>")，拒绝下架 |
| SS-V-009 | 合营商品（supplierId 非空）下架 | `SS-SHELF-003` | 合营商品 | 下架操作 | 跳过上限校验 | 跳过单日下架上限校验 |
| SS-V-010 | 存在不可上架原因时尝试上架 | `SS-SHELF-004` | 存在不可上架原因 | 尝试上架 | putOnCheck 不通过 | 按V2/V3和经营模式逐原因核验；并非所有原因一概阻断 |
| SS-V-011 | 智药通渠道首次操作 | `SS-SHELF-006` | 智药通渠道首次 | 首次操作 | channelShelfStatus = 1 | 新建渠道记录 channelShelfStatus = 1(待上架)，而非目标状态 |
| SS-V-012 | 同一商品当天重复下架 | `SS-SHELF-003` | 当天已下架一次 | 再次下架 | item_take_down_detail_log | 限额检查先用旧计数+请求长度，过关后才去重；重复请求可能被提前拒绝 |
| SS-V-013 | 主表与渠道表状态不一致 | `SS-SHELF-001` `SS-SHELF-002` | 主表与渠道表状态差异 | 一致性检查 | multiUpdateChannelStatusVersion | 只比较B2B上架集合；修复递增渠道version后删检查记录，实际重同步待验证 |
| SS-V-014 | 主表与 ES 状态不一致 | - | 主表与 ES 差异 | 检测一致性 | Kafka jzzc-item-shelfstatus | 发Kafka状态事件后即删检查记录；ES异常回空/2000上限风险须验证 |
| SS-V-015 | 并发上下架同一商品 | `SS-SHELF-001` | 并发操作 | 同时上下架 | version 字段 | 入口事务注解已注释；并发及部分写入风险待验证，不以version字段存在证明乐观锁 |
| SS-V-016 | B2B 上架后诊所系统同步 | `SS-SHELF-001` | B2B 上架完成 | 通知诊所 | itemChangeSendMqToClinicService | 发送 itemChangeSendMqToClinicService，消息类型 ITEM_SHELF_STATUS |
| SS-V-017 | B2B 上架后比价中心同步 | `SS-SHELF-001` | B2B 上架完成 | 通知比价中心 | comparisonPushService | 发送 comparisonPushService，包含 baseNo、itemStoreId、saleStatus |
| SS-V-018 | B2B 上架后灯塔同步 | `SS-SHELF-001` | B2B 上架完成 | 通知灯塔 | itemShelfStatusToBeaconService | 发送 itemShelfStatusToBeaconService，包含 itemStoreIds 和 shelfStatus |
| SS-V-019 | 智药通渠道操作不触发诊所/灯塔 | `SS-SHELF-002` | 智药通渠道操作 | 上架/下架 | 无诊所/灯塔消息 | 仅 B2B 渠道且上架/下架状态时发送，智药通不触发 |
| SS-V-020 | 店铺关店阻断上架 | `SS-SHELF-007` | `storeCloseStatus=1` | 自营/合营/三方上架 | checkExplain、validIds | 全部经营模式阻断并返回“店铺已关店，无法上架” |
| SS-V-021 | 核心证照缺失经营模式矩阵 | `SS-SHELF-007` | `licenseStatus=1` | 分别上架自营、合营、三方商品 | checkExplain、validIds | 自营和三方阻断；合营放行 |
| SS-V-022 | 核心证照注销与组合状态 | `SS-SHELF-007` | `licenseStatus=2`，可同时 `storeCloseStatus=1`；证照类型名称列表可包含多个名称或空白项 | 上架 | 失败原因数量和文案 | 全经营模式阻断；组合状态分别返回关店和证照注销原因；多个有效名称对前端仍返回字符串并以 `、` 连接；名称列表为空或全空白时使用通用文案并告警 |
| SS-V-023 | 商户中心调用失败 | `SS-SHELF-007` | Dubbo 超时、异常、失败响应或空数据 | 上架 | 商品被移出可上架集合，响应包含 STORE_INFO_ERROR_MSG | 阻断上架，商品进入 storeInfoErrorSet，返回“店铺信息获取异常”，错误日志包含 storeId |
| SS-V-024 | 自动恢复固定执行完整上架校验 | `SS-SHELF-007` | 通过店铺开闭店及核心证照门禁，但 `putOnCheckCommon` 未返回商品 ID | 自动恢复上架 | 渠道状态 | 不上架，不写动态不可上架原因 |
| SS-V-025 | 新品双渠道自动上架门禁 | `SS-SHELF-006` `SS-SHELF-007` | 新品尚无 B2B/智药通渠道记录且证照异常 | autoUpShelfByZY | 两个新渠道状态、历史记录 | 非null阻断DTO使新渠道待上架；RPC null时日志有空指针风险。已有渠道不在此新建分支改写 |
| SS-V-026 | 自营商品销售价低于本级核算成本价上架拦截 | `SS-SHELF-008` | B2B 渠道自营商品，销售价低于本级核算成本价 | 分别执行CC putOnCheckV2与putOnCheckV3 | validIds、checkExplain | V2只提示；V3移出valid并返回本级成本提示 |
| SS-V-027 | 自营商品销售价低于上级核算成本价上架拦截 | `SS-SHELF-008` | B2B 渠道自营商品，销售价低于上级核算成本价 | 分别执行CC putOnCheckV2与putOnCheckV3 | validIds、checkExplain | V2只提示；V3移出valid并返回上级成本提示 |
| SS-V-028 | 合营/三方商品跳过核算成本价校验 | `SS-SHELF-008` | 合营（supplierId 非空）或三方商品，销售价低于核算成本价 | 分别执行CC putOnCheckV2与putOnCheckV3 | validIds、checkExplain | 跳过成本价核算比对，不因成本价被阻断 |
| SS-V-029 | 缺货商品自动恢复上架核算成本价拦截与日志 | `SS-SHELF-005` `SS-SHELF-008` | 90日无库存或售罄商品来货，销售价低于核算成本价 | updateStatusByStopReason | channelStatusDOListOn、item_change_log、ES | 不上架；构造changeType=19系统失败日志事件发Kafka→ES；该路径未调用DB日志Mapper |
| SS-V-030 | 取消指定开票员 MQ 自动上架成本价前置过滤与日志 | `SS-SHELF-005` `SS-SHELF-008` | 取消指定人员开票 MQ 消息，开启自动上架配置，销售价低于成本价 | AssignpersonAutoShelfStatusListener 消费 | upItemStoreIdList、item_change_log、ES | 移出待上架集合，不上架；写入 changeType=19、操作人为系统的失败日志并同步至 ES |
| SS-V-031 | 套餐/特价活动自动上架描述枚举 | `SS-SHELF-005` | 套餐/特价活动配置 | 查询 StopReasonEnum code 6 / 19 | autoPutOndesc | code 6 为“套餐开始自动上架”，code 19 为“特价开始自动上架” |
| SS-V-032 | storeId 自动填充 | `SS-SHELF-007` | 上架校验时 qry.storeId 为 null，所有商品归属同一店铺 | 执行 putOnCheckV2 上架校验 | verifyStoreOpenAndCoreLicenseMissing 调用参数 storeId 被自动填充 | storeId 从商品记录自动推断并填充，门禁正常执行 |
| SS-V-033 | checkAndUpdateShelfStatus B2B 前置过滤 | `SS-SHELF-001` `SS-SHELF-007` | shelfStatus=3 且渠道含 B2B，部分商品不可上架 | 调用 checkAndUpdateShelfStatus | putOnCheckV2 被调用过滤有效 ID | 仅有效商品被上架，无效商品被过滤，updateShelfStatus 收到过滤后的 ID 列表 |
| SS-V-034 | isStoreInfoError 空 storeCloseStatus | `SS-SHELF-007` | 商户中心返回空 DTO（storeCloseStatus=null） | 执行上架校验 | isStoreInfoError 返回 true，商品进入 storeInfoErrorSet | 阻断上架，返回“店铺信息获取异常”，不判定为关店 |

| SS-V-035 | 新ZYT混合渠道副作用 | `SS-SHELF-006` | B2B+新ZYT、多商品 | 写入 | QO/日志/时间/MQ | QO变1未恢复，核对局部原目标与QO目标差异，待运行 |
| SS-V-036 | 限额配置异常 | `SS-SHELF-003` | 公共字典失败/无正数值 | 下架 | 是否执行计数 | 异常后继续，正阈值缺失可跳过门禁，待运行 |
| SS-V-037 | 原因DB/Redis失败边界 | `SS-SHELF-004` | Redis写失败/重试16 | 消费 | DB与缓存 | 不承诺原子一致或无限重试，待运行 |
| SS-V-038 | 公共校验渠道与空结果 | `SS-SHELF-008` | 只ZYT参数/查询data为null | putOnCheckCommon | PO渠道与返回 | PO未传渠道；null可能stream异常，待运行 |


## 2026-09-21 商品裂变补充

| 编号 | 场景 | 规则 | 验证 | 边界 |
|---|---|---|---|---|
| SS-V-039 | 原品成本下架时裂变加价后小于/等于/高于成本 | SS-SHELF-008 | 本人范围外：相关服务及专项测试已撤回 | 协作验收待提供，不计为当前本地覆盖 |
| SS-V-040 | 普通风险跟随、原品恢复不自动上架、关闭开关继续维护 | SS-SHELF-008 | 本人范围外：相关服务及专项测试已撤回 | 协作验收待提供，不计为当前本地覆盖 |
