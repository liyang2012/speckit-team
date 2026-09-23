# 合营新品电子首营推送与签署

## 触发条件与入口

saveSalesApply 正式提交 applyType=1 后调用 saleApplyToDZSY。

## 正常处理过程

1. 组装证照半路径、采购员、公司、供应商、token、tenantId 与 authType。
2. authType=0/1 发 ApplyLicenseToSYRocketService；authType=2 调 synchApplyLicenseToSY 并按返回决定失败或签署上下文。
3. 手签返回真实 signUrl 时，将 signUrl/flowGroupId 返回并保存 pending session；authType 为空不进入推送。

## 状态变化与必要结果

以关联规则逐项声明的 DB、消息及外部回执为观察点。接口返回或发送通知不能证明全部投影完成。

## 失败、顺序与补偿

这是提交与签署入口的当前源码路径。不能把不同 Topic 的 SalesApplyToSYListener 基本码回写当作本消息的直接消费者；签署回调、外部平台成功与运行完成需分别核验。先写库后推送，失败不自动撤销记录。

## 关联规则

`PA-APPLY-001`

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/salesapply/service/ItemSalesApplyApiImpl.java#saleApplyToDZSY`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/salesapply/service/ItemSalesApplyApiImpl.java#saveSalesApply`
