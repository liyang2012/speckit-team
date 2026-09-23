# SP-SUPPLY-002 仓库开关、供应商与标品黑名单的独立校验

## 状态

有效（具名源码范围）。最后核验2026-09-19；运行交付未验证。

## 规则

CC querySupplyWarehouseIsOpen依次检查仓库开关和非空supplierId的供应商黑名单；无配置按OPEN处理。标品黑名单由getWarehouseBaseNoBlackList独立查询，不能写成CC同一方法固定三级门禁。

Web SupplyValidService有warehouseSupplierBlackValidator和warehouseBaseNoBlackValidator：前者缺args/warehouse/supplier/addSource时返回null跳过；后者缺args/warehouse/商品列表时返回null，查询命中的baseNo并组装逐商品错误。SupplyValidApiClient分别委托SupplyWarehouseApi对应接口。

OrderValidMethodEnum将两方法名加入HashSet，SupplyValidInvokeService反射遍历并收集非空错误。因此集合不保证两者先后，也不是命中第一个即固定短路。仓库开关在供应商校验内部仍先执行；不可用外部HashSet顺序覆盖此局部顺序。配置从DB查询不等于分布式立即生效。

## 适用范围

具名供应计划Web校验器、反射调度和CC查询；不宣称所有供应入口均完成这两项校验。

## 必要结果

HashSet中的两个校验器无固定先后，局部CC先开关后供应商；标品查询独立。循环收集失败，外层catch可中断剩余方法。

本地写入、消息发送、任务返回及外围投影分别取证；此卡不以正常返回替代业务完成。

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/supplyplanmanage/service/SupplyWarehouseApiImpl.java`
- `item2/jzt-item-web/jzt-item-app/src/main/java/com/jzt/zhcai/item/supplyplanmanage/service/SupplyValidService.java`
- `item2/jzt-item-web/jzt-item-app/src/main/java/com/jzt/zhcai/item/supplyplanmanage/service/OrderValidMethodEnum.java`
- `item2/jzt-item-web/jzt-item-app/src/main/java/com/jzt/zhcai/item/supplyplanmanage/service/SupplyValidInvokeService.java`
- `item2/jzt-item-web/jzt-item-infras/src/main/java/com/jzt/zhcai/item/supplyplanmanage/remote/SupplyValidApiClient.java`

## 验证案例

见[生命周期验证矩阵](../verification/lifecycle-cases.md)。本轮为源码审校，未执行矩阵业务测试。

## 异常与补偿

两校验器为读取/返回错误的流程，不构成写事务；配置新增/修改实现不由该读取链路保证原子性。

缺参数会跳过相应校验；反射执行异常进入循环外catch并形成通用错误，不能等同全部校验已完成。远端调用、空数据和调用前配置读取异常需分别验证。

## 当前代码风险

缺参数会跳过相应校验；反射执行异常进入循环外catch并形成通用错误，不能等同全部校验已完成。远端调用、空数据和调用前配置读取异常需分别验证。

## 来源与冲突

当前源码优先；旧卡的全局顺序/事务/交付推论已纠正，旧审校历史和原声明证据保留。业务人员口径与运行证据未提供。

## 维护信息

- 最后核验：2026-09-19
- 关联规则：见生命周期页
- 关联需求：无
