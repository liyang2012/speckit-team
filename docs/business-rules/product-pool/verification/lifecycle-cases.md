# 商品池生命周期验证矩阵

本轮仅源码审校，以下测试尚未执行；真实身份隔离、外围降级与任务交付需另外验证。

| 编号 | 场景 | 关联规则 | 前提 | 动作 | 观察点 | 结果 |
|---|---|---|---|---|---|---|
| POOL-V-001 | 店铺范围装配 | `POOL-AUTH-001` | storeId 为空、非三方 | 查 V1 列表 | 销售查询参数和 storeIds | 按请求参数装配；不据此确认可信身份 |
| POOL-V-002 | 身份边界 | `POOL-AUTH-001` | 请求 supplierId/storeId | 检查完整鉴权链 | 拦截器与数据库范围 | 待运行验证；本控制器不强制绑定登录身份 |
| POOL-V-003 | 已上架互斥 | `POOL-TAB-001` | tabType=1,shelfStatus=1 | 查列表 | 商品服务调用 | 返回空分页；前置销售调用可能已发生 |
| POOL-V-004 | 待上架互斥 | `POOL-TAB-001` | tabType=4,shelfStatus=3 | 查列表 | 商品服务调用 | 返回空分页 |
| POOL-V-005 | 未动销页码 | `POOL-TAB-001` | tabType=3 | pageIndex=20000/20001 | 异常 | 仅后者触发页码门禁 |
| POOL-V-006 | 分项计数 | `POOL-COUNT-001` | 供应商/经营模式/isDuplicate 条件 | count | wrapper 与首营 SQL | 各筛选口径按卡；immovablePin=0 |
| POOL-V-007 | 聚合与失败 | `POOL-AGG-001` | V1非空，V2比价开关 | 返回/抛错 | 外调次数和异常 | V1多源；V2可选比价；无统一降级承诺 |
| POOL-V-008 | 表头与预检 | `POOL-EXPORT-001` | NO_TAB，count边界 | headers与downloadCheck | 字段与异常 | 省略渠道列；0/10001拒绝，1/10000通过 |
| POOL-V-009 | 游标 | `POOL-EXPORT-001` | V2 echoInfo，页参数 | downloadExcel | needTotalCount/searchAfter | 仅(1,1)请求总数；回传下一游标 |

## 执行记录

2026-09-19：当前源码逐卡核对，未执行业务测试、未访问外部系统。
