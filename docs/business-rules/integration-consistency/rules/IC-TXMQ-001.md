# IC-TXMQ-001 局部事务后回调与发送失败边界

## 状态

有效（当前源码/配置范围）。最后核验：2026-09-19。运行行为未验证。

## 规则

四个已读样例使用事务同步 afterCommit：ItemStorePriceApiImpl.batchReplaceItemStorePrice4ThirdSource在三方ERP价格标志为1时发送开放价格事件，另一价格类型变化列表非空时另注册回调；ItemThirdStorageInfoService.updateStorageAndAddLog先更新库存、注册回调、写日志，提交后尝试发送；ItemActiveTagApiImpl.modifyActiveTagEnable仅在更新后scheduleStatus=PENDING时注册，根据tagType选择基本码事件或每批5000个商品事件；ItemThirdRegistrationLicenseApiImpl.updateLicenseDetail在新增证照列表非空且authType为0/1时注册，authType=0样例在回调内调用盖章接口而非统一MQ。

这些只是声明方法的局部模式，不能推广为所有跨系统通知。MqSendMsgUtil按topic的CORE前缀选择集群，不负责统一注册事务回调。普通syncSend捕获发送异常并记录；另有严格发送方法对非SEND_OK抛出。价格样例的回调也局部catch记录，不能写所有afterCommit都向调用方抛异常。

## 适用范围

限于四个具名事务方法和MQ路由工具；不证明所有通知、Outbox有无、自动补偿完整性或外围收敛。

## 必要结果

按本卡入口、条件、顺序与异常路径处理；声明发送、配置、任务入口与外围交付分别验证。

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/common/rocketmq/MqSendMsgUtil.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemStorePriceApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/thirdstorage/service/ItemThirdStorageInfoService.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/activetag/service/ItemActiveTagApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/registration/service/ItemThirdRegistrationLicenseApiImpl.java`

## 验证案例

见 [生命周期验证矩阵](../verification/lifecycle-cases.md)。本轮源码/配置审校，未执行业务测试或中间件操作。

## 异常与补偿

提交后发送失败不能回滚已提交DB；普通发送和价格回调存在吞错。进程崩溃、回调未运行、外围处理失败需逐业务找到补偿与运行证据，不能以有XXL-Job替代证明。

## 当前代码风险

提交后发送失败不能回滚已提交DB；普通发送和价格回调存在吞错。进程崩溃、回调未运行、外围处理失败需逐业务找到补偿与运行证据，不能以有XXL-Job替代证明。

## 来源与冲突

GitNexus导航与当前源码/配置；历史全局一致性与运行承诺已纠正。保留原证据和审校历史，未提供外围运行/业务人员口径。

## 维护信息

- 最后核验：2026-09-19
- 关联规则：无
- 关联需求：无
