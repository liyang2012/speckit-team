# FQ-RATE-001 PC/APP频控检查、非原子重置与验证码边界

## 状态

有效（当前源码范围）。最后核验：2026-09-19。运行行为未验证。

## 规则

PC/APP使用独立key前缀，检查userBasicId为空返回null；先读已有ISLIMIT并返回其存储值，再INCR日计数（>=阈值写1），最后分钟RRateLimiter获取许可失败写2。计数前3次设置24小时TTL；分钟速率配置由各实例的checkTime字段按超过60秒检查，不保证每个用户都立即更新。检查catch Exception后返回null，Redisson异常不等于取许可false。

解锁方法依次删除分钟限流器、删除当天计数、以Random.nextInt(日阈值/2)生成计数、设置24小时过期、删除ISLIMIT。这些是多步操作，不是事务；阈值小于2可能使随机上界非法。

SlipValidateController检查入参后委托旧/新service。旧service明确验签非100返回失败，新service需校验时非T001返回失败；但两版验证码RPC catch后都会继续解锁，因此不能写“只有验证成功才解锁”。新版还受校验开关控制。旧版传companyId给重置，新版传userBasicId，两者身份维度不同。

## 适用范围

仅声明的PC/APP检查和解锁/验证码入口；外围认证、验证码供应商行为、并发及运行策略未验证。

## 必要结果

| 表面 | 必须成立的结果 |
|---|---|
| 当前入口 | 按本卡分支条件组装/返回，不将局部成功或配置存在当作全链路保证 |

## 代码证据

- `item-front/item-front-web/src/main/java/com/jzt/zhcai/item/front/store/service/impl/PcRateLimitServiceImpl.java`
- `item-front/item-front-web/src/main/java/com/jzt/zhcai/item/front/store/service/impl/AppRateLimitServiceImpl.java`
- `item-front/item-front-web/src/main/java/com/jzt/zhcai/item/front/store/controller/SlipValidateController.java`
- `item-front/item-front-web/src/main/java/com/jzt/zhcai/item/front/store/service/impl/SlipValidateServiceImpl.java`

## 验证案例

按本卡的正常分支、空值、条件临界值、远程异常与并发重入分别观察返回值和状态；明确区分空结果与异常。本轮只做源码审校，未执行业务测试。

## 异常与补偿

检查异常返回null；解锁多步失败可能留下部分状态，不保证TTL自动恢复全部状态。验证码异常继续解锁属于已确认源码风险，本轮不改业务代码。

## 当前代码风险

检查异常返回null；解锁多步失败可能留下部分状态，不保证TTL自动恢复全部状态。验证码异常继续解锁属于已确认源码风险，本轮不改业务代码。

## 来源与冲突

GitNexus定位（接口分派为lower-bound时继续读源码）与上述当前源码；历史外推已纠正，原审校历史保留。业务口径与需求未提供。

## 维护信息

- 最后核验：2026-09-19
- 关联规则：无
- 关联需求：无
