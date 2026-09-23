# FQ-CACHE-001 详情缓存命中条件、ES兜底与写回边界

## 状态

有效（当前源码范围）。最后核验：2026-09-20（补充真实入口方法名；复用源码未变的2026-09-19完整审校）。运行行为未验证。

## 规则

详情读取入口为 `ItemLimitSaleEsHandler#getItemDetailFromEs`；在 physicalDelProp.isSearchEnabled=true 时委托 `ItemLimitSaleEsV2Handler#getItemDetailFromEs`。V1/V2 的 Redis基础+限销管道读取都受 itemDetailNewVersionFlag 控制；基础键存在即可解析 DTO，限销键不存在也会移除缺失ID，不是要求两个键都命中。转换失败的局部catch不覆盖管道读取和前面的JSON解析。

V2 对剩余ID：无名称/厂家条件使用 Jest MultiGet；有条件使用 size=2000 的_search，按ID和名称/厂家构造过滤。主索引仍缺失的ID先查 ITEM_ACTIVE_DEL 标记，仅有标记者查备份索引。V2名称不等于ES8。回写受同一开关控制，局部catch写失败。

saveRedis按字段集合拆info/limit：distribution_channel字符串以btwob开头时SET不带过期，否则86400秒。initRestrictEsInfo将DTO中数值为0的月/周/日数量次数、orderCount、minUnit、startNum置null；它处理DTO，不能声称写回的原始Map字段一定已归null。

EsFactory总连接/单route默认均20并传入构造器。ItemStoreInfoEsServerImpl.joinSearchEs的is_delete/is_sale/is_erp_sale过滤属于另一个查询构造器，不能套入V2详情查询。

## 适用范围

仅声明入口和查询构造器；无响应小于10ms承诺，不以缓存存在证明DB/ES/Redis一致。

## 必要结果

| 表面 | 必须成立的结果 |
|---|---|
| 当前入口 | 按本卡分支条件组装/返回，不将局部成功或配置存在当作全链路保证 |

## 代码证据

- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/store/service/impl/ItemLimitSaleEsHandler.java`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/store/service/impl/ItemLimitSaleEsV2Handler.java`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/common/utils/EsFactory.java`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/store/service/impl/ItemStoreInfoEsServerImpl.java`

## 验证案例

按本卡的正常分支、空值、条件临界值、远程异常与并发重入分别观察返回值和状态；明确区分空结果与异常。本轮只做源码审校，未执行业务测试。

## 异常与补偿

Redis读取或ES请求异常没有本方法统一fallback/返回部分结果保证；只有DTO转换及最终Redis回写有局部catch。

## 当前代码风险

Redis读取或ES请求异常没有本方法统一fallback/返回部分结果保证；只有DTO转换及最终Redis回写有局部catch。

## 来源与冲突

GitNexus定位（接口分派为lower-bound时继续读源码）与上述当前源码；历史外推已纠正，原审校历史保留。业务口径与需求未提供。

## 维护信息

- 最后核验：2026-09-20（真实方法名局部复核；四份源码指纹与2026-09-19完整审校一致，其余结论复用）
- 关联规则：无
- 关联需求：无
