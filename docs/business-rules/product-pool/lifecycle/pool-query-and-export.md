# 商品池查询与导出生命周期

## 触发条件与入口

V1 /item/store/list、/item/store/count 与导出预检/任务回调；V2 列表与导出是独立入口。三方独立商品池尚未由本生命周期证明。

## 核心业务对象

ItemStoreListQO、ItemStoreListV2QO、ItemStoreListCountCO、ItemStoreListExcel。

## 正常处理过程

1. V1 检查 tabType；storeId 为空且非三方时用请求条件查销售店铺集合。此方法未证明登录身份强制绑定，见 POOL-AUTH-001。
2. 已上架/待上架与显式状态互斥则返回空分页；销售范围查询可能已经发生。未动销检查 pageIndex > 20000，见 POOL-TAB-001。
3. 应用服务先查同步开关、再查商品与活动；控制器对非空 V1 列表继续补订单、销量、比价等。V2 只在开关开启时补比价，见 POOL-AGG-001。
4. V1 count 逐项统计 onShelf、toOnShelf、firstMarketingReview、inventoryWarning；筛选维度并不完全相同，immovablePin 固定 0，见 POOL-COUNT-001。
5. 导出预检独立执行且只覆盖声明 Tab；NO_TAB 普通表头省略销售渠道列，V2 接收/返回游标。不能据此宣称按渠道值过滤商品或所有导出强制预检，见 POOL-EXPORT-001。

## 状态变化与必要结果

返回查询 DTO 或导出页数据。源码未证明跨服务统一快照、所有远程失败可降级、外围身份权限或任务中心最终文件交付。

## 失败表现

缺 tabType、未动销 pageIndex 超限、命中预检且计数 0/>10000 会抛业务异常；订单/比价等调用没有统一局部 catch，可能阻断响应。

## 重试与补偿

本入口未提供统一重试/补偿协议；调用方重试、任务中心调度与文件交付需独立运行证据。

## 并发、顺序与幂等

源码按各卡声明顺序读取；不同查询时点可发生状态变化，不能称跨服务快照一致。

## 关联规则

`POOL-AUTH-001`、`POOL-TAB-001`、`POOL-COUNT-001`、`POOL-AGG-001`、`POOL-EXPORT-001`

## 代码证据

- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemStoreInfoController.java#ItemStoreInfoController#findItemStoreList`
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemStoreInfoV2Controller.java#ItemStoreInfoV2Controller#findItemStoreList`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemStoreInfoApiImpl.java#ItemStoreInfoApiImpl#findItemPoolCount`
