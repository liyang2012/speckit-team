# 合营申码提交与分流

## 触发条件与入口

合营候选查询、matchingItemStore 老码匹配及 saveSalesApply 提交。

## 正常处理过程

1. 列表由 Web 补 branchId，CC 按本级、上级、标品顺序补候选；当前 SQL newProductType 分别固定为 0、2、1，不用首批购进日期计算三年门禁。
2. type=1 老码匹配按本分公司、库存、ERP可售/启用、简码、原品等现有 SQL 条件排序取一条，不含 first_sale_time 过滤。
3. Web 正式提交执行合同、经营范围和资质等检查；CC 已有 applyId 的锁定状态在写库前拒绝。
4. 正式提交分配采购渠道：custType 空优先 PC02；非空再按 Y/Z/P 与生产企业类型分流。
5. 新品 authType 非空为 TO_EXTRACT，空为 TO_SUBMIT；非新品为 AUDITING 并固定返回 statusHint=1；暂存为 TO_SUBMIT。
6. 写申码和证照后，非新品发 ERP MQ；新品 authType=0/1 发 DZSY MQ，2 同步请求手签，空不发。手签失败可在已写库后返回失败。
7. ERP 消费缺 branchId 时先回查，随后普通/共享审核分流；回写申码状态、ERP编号和必要通知，不在该消费端创建门店商品。
8. 正常执行到尾部才发清洗消息；同步签署失败的提前返回不会执行尾部清洗。

## 状态变化与必要结果

以关联规则逐项声明的 DB、消息及外部回执为观察点。接口返回或发送通知不能证明全部投影完成。

## 失败、顺序与补偿

saveSalesApply 的事务注解已注释；写库与外部请求不在同一原子事务。普通 ERP handle 内部异常回写失败后被捕获，逃逸异常才进入计数 16 的 MQ 重试边界。锁定状态是读后判断，不等于并发 CAS 保证。外部运行结果未验证。

## 关联规则

`PA-APPLY-001`, `PA-APPLY-002`, `PA-APPLY-003`, `PA-APPLY-009`, `PA-APPLY-010`

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/salesapply/service/ItemSalesApplyApiImpl.java#saveSalesApply`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/salesapply/service/ItemSalesApplyApiImpl.java#saleApplyToDZSY`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemStoreInfoApiImpl.java#selectSalesApplyItemByPage`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/store/ItemStoreInfoMapper.xml`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/SalesApplyToErpListener.java#handle`
