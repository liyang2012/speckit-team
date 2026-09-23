# 电子首营证照消费与后续通知

## 触发条件与入口

ItemLicenseToSYListener 与 UpdateLicenseToDzsyListener 收到各自证照事件。

## 正常处理过程

1. 自营/合营有 itemBasicId 时按 ID 查询，只有该字段为空且 primaryCode 有值才按基本码查询。
2. 更新证照返回 itemBasicId 后请求腾讯签章，流水号非空再 getLicense；finally 写 item_store_info 的 item_basic_id/license_status。
3. 三方 token 非空时查询/创建资料并补基本码，按 authType=0 走旧天威、其他值走腾讯签章；按条件关联 itemBasicId 并发证照效期消息。

## 状态变化与必要结果

以关联规则逐项声明的 DB、消息及外部回执为观察点。接口返回或发送通知不能证明全部投影完成。

## 失败、顺序与补偿

空业务返回可只更新失败状态，不触发 MQ 重试；异常抛给监听器才重试，计数 16 时仅记日志。此链不保存审核表 PASS 或 signature_license_url；检验报告盖章、证照到期消费、门店注销下架是其他入口，不能由此消费成功推断完成。

## 关联规则

`QC-CERT-003`

## 代码证据

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/ItemLicenseToSYListener.java#handle`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/UpdateLicenseToDzsyListener.java#handle`
