# 搜索中心双路聚合

## 触发条件与入口

ItemOutApi.selectItemBase4Search→ItemStoreInfoV2ApiImpl→本地未绑定商品名查询→YJJ通用名候选→本地关联→字段去重合并→全部baseNo上架判断。

## 核心业务对象

对象、条件和范围与下列关联规则一致；入口同名不意味着跨仓自动汇聚。

## 正常处理过程

### PMD-SEARCH-001

selectItemBase4Search 请求或 itemName 空白返回 null，空品牌归空串。本地路匹配 item_base_info.item_name、品牌，要求未删除、默认版本且 yjj_info_id IS NULL，最多10000行。YJJ路先以 item_base_info_yjj.common_name 等于请求 itemName 及品牌查未删除候选，再用 yjj_info_id 批量关联未删除本地标品；绑定查询没有默认版本限制，最多10000条绑定结果。YJJ候选首查本身没有LIMIT，不能把10000说成全部中间读取上限。

本地结果先于YJJ结果，LinkedHashSet按字段去重并过滤空值；YJJ描述取YJJ、itemId/baseNo和禁销取绑定本地。两路都空返回null。isPutOn按全部baseNo查询存在未删除、shelf_status=3且distribution_channel以btwob开头的商品。超过3000条仅告警。不要将返回旧接口语义套用另一个selectItemBase4SearchV2。

## 状态变化与必要结果

聚合行数上限与中间候选规模分开；同一请求名在两路分别匹配商品名/通用名。禁销与可上架只代表对应SQL条件，非客户完整可购买校验。

## 失败表现

查询依次执行、未声明统一快照事务；任一SQL异常传播，不返回部分成功。运行性能/索引及搜索方兼容未验证。

## 重试与补偿

本轮未执行运行请求，也未证明外部投影最终完成。重试必须依据具体调用方或消费者实现，不由 MQ 名称推断。

## 并发、顺序与幂等

YJJ首查不截断，候选大时IN参数和内存可大于10000；多条查询间无一致快照保证。本轮仅文档核验，未执行EXPLAIN或真实请求。

## 关联规则

`PMD-SEARCH-001`

## 代码证据

- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/base/ItemBaseInfoMapper.xml`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/store/ItemStoreInfoMapper.xml`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/outapi/ItemOutApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/v2/service/ItemStoreInfoV2ApiImpl.java`

## 验证案例

见 verification/lifecycle-cases.md。2026-09-19 为源码审校日期，不是运行验证日期。
