# POOL-EXPORT-001 商品池导出列选择、独立预检与 V2 游标参数

## 状态

有效（当前源码范围）。最后核验：2026-09-19。运行行为未验证。

## 规则

`getHeaders` 在 supplierId 非空时将首列标题改为“上下架状态”，否则为“状态”；NO_TAB 时不加入 distributionChannel 列，其他 Tab 加入。实现没有按“智药通”值二次过滤商品记录，列选择也不能证明所有导出表面的脱敏。

`downloadCheck` 是独立预检入口：设置 pageIndex=1、pageSize=10000、补 branchId；仅枚举中列出的上架/待上架/NO_TAB/预警/未动销/效期/下架分支查数量并调用 DownLoadConfig.downLoadCheck。count=0 或 >10000 抛错，其余通过。不能由此证明每个导出请求都先调用预检。

`jzzcDownload` 的 NO_TAB 分支查询数据并按模式选择普通或三方表头，返回 records/headers/页信息。V2 downloadExcel 把 echoInfo 转为 searchAfter；仅输入 pageSize=1 且 pageIndex=1 时请求总数，随后将 pageIndex 重置为 1，返回新 echoInfo 供调用方继续分页。

## 适用范围

声明的表头、V1 任务回调/独立预检和 V2 导出方法；任务调度、文件落盘与重试策略在外部。

## 必要结果

| 表面 | 必须成立的结果 |
|---|---|
| 当前入口 | NO_TAB 的普通表头不含销售渠道列；命中预检分支时执行 0/10000 边界；V2 保留游标续传参数。 |

## 代码证据

- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemStoreInfoController.java#ItemStoreInfoController#getHeaders`
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemStoreInfoController.java#ItemStoreInfoController#jzzcDownload`
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemStoreInfoController.java#ItemStoreInfoController#downloadCheck`
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemStoreInfoV2Controller.java#ItemStoreInfoV2Controller#downloadExcel`
- `item2/jzt-item-web/jzt-item-app/src/main/java/com/jzt/zhcai/item/common/DownLoadConfig.java`

## 验证案例

NO_TAB 比对 headers 中 distributionChannel 缺失，但不据此断言渠道行删除；预检 count=0/1/10000/10001；V2 pageSize/pageIndex=(1,1) 与其他组合验证 needTotalCount 和 echoInfo。

以上为源码导出的待执行案例，本轮未执行业务测试。

## 异常与补偿

预检抛 ItemException；任务中心是否重试、是否始终执行预检以及文件最终生成均未在证据中保证。

## 当前代码风险

独立预检不等于所有导出入口的总量硬门禁；searchAfter 参数支持也不等于内存安全或并发快照保证。

## 来源与冲突

- 代码行为：GitNexus 定位后阅读上述当前源码。
- 业务人员口径、需求文档：未提供。
- 历史 Wiki 的超范围保证已按源码收窄，原审校记录保留于 review.json history。

## 维护信息

- 最后核验：2026-09-19
- 关联规则：无
- 关联需求：无
