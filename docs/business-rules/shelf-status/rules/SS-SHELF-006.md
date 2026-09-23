# SS-SHELF-006 智药通新建渠道强制待上架及请求对象副作用

## 状态

有效；2026-09-19 完成当前源码审校，运行效果未验证。

## 规则

updateShelfStatus 对不存在的ZYT记录强制channelShelfStatus=WAIT_PUT_ON(1)，同时调用qo.setShelfStatus(1)。已有渠道行仍使用函数开头缓存的原shelfStatus。新建B2B行也先取原shelfStatus。

QO修改**没有恢复**，不是临时局部变量：后续日志判定、操作时间以及诊所/灯塔/后置事件取qo.getShelfStatus时可能得到1，而部分判断与比价调用仍使用原局部shelfStatus。多商品/多渠道批次存在状态来源不一致，不能只描述为日志副作用。

后续另一次调用可按已有记录处理；源码不自动安排第二次请求。

## 适用范围

仅渠道状态不存在时的ZYT初始化路径；已有ZYT及B2B使用各自分支。

## 必要结果

新ZYT状态应为1；同时对所有副作用分别核验原目标状态与被修改QO状态。未运行验证。

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/third/store/service/ItemOperationThirdStoreInfoApiImpl.java`

## 验证案例

单商品新ZYT、已有ZYT、B2B+ZYT不同遍历顺序、多商品混合已有/新建、MQ载荷及on/off时间；待运行。

## 异常与补偿

入口事务注解已注释，未自动补偿QO修改或保证多表原子；失败后重试必须结合已创建渠道现状检查。

## 当前代码风险

共享QO改变后续日志/时间/消息，形成同请求状态不一致风险；保留待验证，不改业务实现。

## 来源与冲突

- 以当前源码为现状依据；未提供独立业务口径。
- 历史文档与实现不符处已纠正，原文保存在 v3.7.0 基线。源码风险保留，不据文档治理认定业务验收通过。

## 维护信息

- 最后核验：2026-09-19（源码及文档治理；业务运行未验证）
- 关联规则：`SS-SHELF-001`（统一入口）、`SS-SHELF-002`（渠道级状态）
- 关联需求：无
