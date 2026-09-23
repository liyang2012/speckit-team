# 医保配置与追溯码维护

## 触发条件与入口

医保页面保存/导入与追溯码批量维护是独立入口。

## 正常处理过程

1. 医保按国家/平台地方的 baseNo、门店类型的 itemStoreId 隔离；地区比较使用任一方向 startsWith。覆盖导入先删重叠记录再插入。
   国家医保重复baseNo拦截、价格/分类/存在性校验属于导入入口；页面编辑只做已声明的外层参数、默认值和提交组内区域重复检查，不能当作同一套门禁。导入价格和分类可空，非空价格受七位整数正则限制。
2. 普通医保保存差量写 DB，再消息与 pipeline 删除/重建缓存；门店类型发起活动品同步。覆盖导入有单独 MQ 通道。
3. 追溯码优先自定义，没有自定义时从 ERP is_electronicmonitoring 的 1/13/14 计算。syncErpTrackingCodeFlag=1 删除自定义后重算。
4. 三方关闭 ERP 同步且设无追溯码时，对 A 类中西成药、B2B 已上架组合拒绝修改。三方计算对无追溯码原品/活动品筛选后调用下架，并发基础信息同步 MQ；自营路径可用 Kafka。

## 状态变化与必要结果

以关联规则逐项声明的 DB、消息及外部回执为观察点。接口返回或发送通知不能证明全部投影完成。

## 失败、顺序与补偿

医保保存锁仅覆盖对应页面入口，Redis 异常可能放行；覆盖导入无整体事务且捕获失败，可能部分完成。追溯码下架异常被捕获，未核验业务返回，不承诺 MQ 自动重试下架成功。医保黑名单、检验报告是独立功能，不由本流程证明。

## 独立的 ERP 效期同步

updateItemValidityInfo 先查询 ERP，再写仓库效期；默认仓另写 ext。retryCount=0 的空响应/空列表发一次 RabbitMQ，第二次空列表清空日期、空字符串不写。JZZC 批量入口先写 DB 后发活动品同步，见 QC-VALID-001；不包含近效期自动锁库。

## 关联规则

`QC-MED-001`, `QC-TRACK-001`, `QC-VALID-001`

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/medicalInsurance/service/ItemMedicalInsuranceSettingApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/trackingcode/service/ItemStoreInfoTrackingApiImpl.java`
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/medicalInsurance/controller/ItemMedicalInsuranceSettingController.java`
