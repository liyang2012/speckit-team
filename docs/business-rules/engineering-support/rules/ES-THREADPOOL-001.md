# ES-THREADPOOL-001 线程池样例参数、上下文包装与拒绝边界

## 状态

有效（声明源码范围）。最后核验：2026-09-19。运行效果未验证。

## 规则

Consumer ThreadPoolInitialize 定义 thirdItemThreadPool（5/10/30，60秒，未显式设置拒绝器）与 asyncExecutorPool（10/20/200，60秒，CallerRunsPolicy，关闭等待60秒）；它不是三个池都在同一文件。CC ExecutorPoolConfig 定义 logExecutor（10/20/200，60秒，CallerRunsPolicy，关闭等待60秒）。

Web 与 CC ThreadPoolUtil 静态池都是10/30/500、180秒、DiscardPolicy，Web 额外用 TtlExecutors 包装，CC 没有该包装。两者的懒初始化没有同步保护。front-server AsyncUtil 是10/30/500、180秒、DiscardPolicy，并在 submit 前用 RunnableWrapper 包装。

不能由这些样例宣称五仓统一三池职责、所有 @Async 指定池、所有 Future 异常都捕获，或 CallerRunsPolicy 保证任何状态下不丢任务。

## 适用范围

仅声明的五个配置/工具文件；MQ/Dubbo框架池、全库调用清单和运行上下文传播未验证。

## 必要结果

| 表面 | 必须成立的结果 |
|---|---|
| 源码声明 | 仅按上文文件/方法确认配置和处理分支；部署有效配置与运行结果独立核验 |

## 代码证据

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/threadpool/ThreadPoolInitialize.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/config/pool/ExecutorPoolConfig.java`
- `item2/jzt-item-web/jzt-item-app/src/main/java/com/jzt/zhcai/item/common/executor/ThreadPoolUtil.java`
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/common/executor/ThreadPoolUtil.java`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/common/thread/AsyncUtil.java`

## 验证案例

逐项检查上文配置值与分支；对实际环境检查配置来源、成功路径、失败传播和并发边界。本轮只读源码，未启动服务、未压测、未访问外部系统。

## 异常与补偿

DiscardPolicy 是显式拒绝策略；任务拒绝不能当成成功执行。未观察调用 Future 的全链路，不能保证异步异常一定被处理。

## 当前代码风险

仅声明的五个配置/工具文件；MQ/Dubbo框架池、全库调用清单和运行上下文传播未验证。

## 来源与冲突

GitNexus 定位与当前源码复核；历史全库/运行保证已收窄。业务口径与需求未提供，旧记录保留于 review.json history。

## 维护信息

- 最后核验：2026-09-19
- 关联规则：无
- 关联需求：无
