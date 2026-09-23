# 运行时限销判定与前置门禁

## 入口与处理过程

`filterLimit` 从Redis/ES装配商品后进入 `initItemInfo`。`checkLimitSale` 本身只处理DTO，不直接查ES。原“ES异常默认可买”描述已按当前源码纠正。

```text
商品基础状态/销售时间等前置判断
 -> 状态正常才校验商圈
 -> 状态正常且自营才校验集团内码
 -> 状态正常且自营才校验好药师
 -> 状态正常才校验普通限销（白名单 -> 禁销 -> 专销）
 -> 状态正常且活动品才校验营销限销
```

这只描述 `ItemLimitSaleEsHandler` 内连接，不证明订单服务以同一顺序完成全套交易校验。

## 状态变化与必要结果

- 白名单只短路普通禁销/专销，不能撤销前置状态。
- 禁销命中或专销未命中，按完整规则串是否含任一1-设状态7，否则2。专销命中为1。
- 客户对象/资料为空有跳过判定分支；无效渠道不增加普通限销。
- 集团内码以custNm对已装配的reject_bloc/only_bloc匹配；这里不重新按集团/商品键查DB。
- `SalesAuthorityReasonConstants` 的第一个构造参数是code，第二个是showSeq，旧表把两者倒置。普通不可见 code=6/showSeq=21，可见不可买 code=11/showSeq=101，集团 code=17/showSeq=22。

## 失败与补偿

DTO计算无本地DB事务与自动补偿。部分Redis解析/回写错误被记录，ES查询和其余计算异常没有统一catch后放行保证。前端页面及下单行为、实际缓存和ES状态未验证。

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/limitSale/service/ItemLimitSaleEsHandler.java`：filterLimit、initItemInfo、checkLimitSale、checkIsLimitSale、fillData
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/store/enums/SalesAuthorityReasonConstants.java`：code/showSeq

## 关联规则

- [SR-LIMIT-001](../rules/SR-LIMIT-001.md)：普通限销局部优先级
- [SR-LIMIT-003](../rules/SR-LIMIT-003.md)：可见性聚合
- [SR-LIMIT-004](../rules/SR-LIMIT-004.md)：集团内码判定
- [SR-LIMIT-005](../rules/SR-LIMIT-005.md)：渠道选择
