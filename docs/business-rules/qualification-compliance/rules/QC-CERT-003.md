# QC-CERT-003 电子首营证照推送四步流程

## 规则

本卡覆盖两个已收到消息的证照消费流程。`ItemLicenseToSYListener` 按 itemBasicId（有值时）或 primaryCode（仅前者为空时）查询旧资料，更新 DZSY 证照，获取腾讯签章信息，再按 signatureCode 获取文件。存在 itemBasicId 但查询无结果时，不自动回退 primaryCode。其落库目标是 item_store_info 的 item_basic_id/license_status，不是审核表或签章文件表。

`UpdateLicenseToDzsyListener` 仅在 token 非空时处理三方证照：查询/创建 DZSY 商品、补基本码、按 authType 选择旧天威或腾讯签章、关联 itemBasicId，再发证照效期同步消息。消费完成不证明外部签章和全部投影已完成。

## 状态

已验证。基于 `ItemLicenseToSYListener` 和 `UpdateLicenseToDzsyListener` 代码确认。

## 适用范围

自营/合营商品审核通过后通过 RocketMQ 异步推送证照至电子首营（DZSY）平台。三方商品使用独立 Topic 但遵循类似流程。

## 必要结果

| 表面 | 源码动作 |
|---|---|
| 自营/合营消费 | 调用更新证照和签章接口；有 signatureCode 才取盖章文件 |
| item_store_info | finally 回写 item_basic_id 及相应 license_status；不声明审核表 PASS 或保存 signature_license_url |
| 三方消费 | token 非空才进入；新商品取得 itemBasicId 后补基本码 |
| 三方后续 | 按条件关联商品并发送证照效期同步消息 |

### 消费步骤

1. 查询/组装 DZSY 商品资料。
2. 更新证照。
3. 请求签章（具体分支由两个 Consumer 各自实现）。
4. 自营/合营凭流水号取文件；三方发送效期同步通知。

## 代码证据

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/ItemLicenseToSYListener.java#handle`：查询顺序、签章调用与 finally 回写
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/ItemLicenseToSYListener.java#onMessage`：外抛异常重试
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/UpdateLicenseToDzsyListener.java#handle`：token、authType 与三方通知
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/UpdateLicenseToDzsyListener.java#onMessage`：外抛异常重试

## 验证案例

| 场景 | 当前源码预期 |
|---|---|
| 有 itemBasicId | 按 ID 查询；空结果不再回退基本码 |
| itemBasicId 为空且 primaryCode 非空 | 按 primaryCode 查询 |
| 更新返回空 itemBasicId | 回写 TO_FALSE，不主动抛异常 |
| 签章流水号为空 | 回写 CHANGE_FALSE，不主动抛异常 |
| 三方 token 为空 | 不进入证照更新分支 |
| 消费处理抛异常 | 重试计数达到 16 时只记日志 |

## 异常与补偿

两个监听器对抛出的异常重试，计数达到 16 后只记录日志，不能写“重试直至成功”。空返回等业务失败分支可只改状态并正常返回，不保证触发重试。数据库、DZSY、MQ 之间没有同一事务；本卡不承诺最终一致已成立。

## 来源与冲突

来源为 `ItemLicenseToSYListener` 和 `UpdateLicenseToDzsyListener` 代码行为。DZSY HTTP 接口列表来自代码中的 `ApplyToSYWebApi` 定义。

## 维护信息

- 创建时间：2026-06
- 最后验证：2026-09-19
- 验证方式：代码审查
