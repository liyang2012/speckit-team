# 注册证缺失检测、缓冲与补证审核

## 触发条件与入口

缺证候选由 registrationCheck 检测；到期候选交 handleAutoForbidSale；上传证照调用 createAuditLicense。

## 正常处理过程

1. 电子首营证照检查为 false 时记录缺证；先过滤已有记录，新记录日期为当天加 30 天。
2. 到期查询后再次检查，无证且仍为食品/器械才调用不可售更新。autoRemoveItemRegCheckJobHandler 是恢复扫描：有证或分类不适用时清理记录。
3. 自营/合营 OCR 第一组图片，任意 registerNo 与非空 approvalNo 相等才继续 DZSY；不匹配转人工，手签保持签章中。
4. DZSY 明确失败生成 FAIL；成功按同店、批准文号及返回基本码集合清理缺证与对应不可售，事务提交后通知同步。三方补证不走此 OCR 自动审核。

## 状态变化与必要结果

以关联规则逐项声明的 DB、消息及外部回执为观察点。接口返回或发送通知不能证明全部投影完成。

## 失败、顺序与补偿

30 天是缺证记录的缓冲日期，不是证照临期或商品下架后的暂停倒计时。外部接口非成功响应可能映射 false，不能声称一律跳过。非手签自动审核在独立线程事务内，主请求返回不代表审核完成；通知提交后执行，仍需单独验收原品、活动品与缓存。

## 关联规则

`QC-CERT-001`, `QC-CERT-002`

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/registration/service/RegistrationUnqualifiedRecordApiImpl.java#registrationCheck`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/registration/service/RegistrationCheckApiImpl.java#handleAutoForbidSale`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/registration/service/RegistrationCheckApiImpl.java#autoRemoveItemRegCheck`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/registration/service/ItemRegistrationUnqualifiedAuditApiImpl.java#autoAuditLicense`
