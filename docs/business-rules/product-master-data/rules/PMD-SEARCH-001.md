# PMD-SEARCH-001 搜索中心本地商品名与YJJ通用名双路聚合

## 状态

有效。最后核验：2026-09-19。当前源码审校；运行行为未验证。

## 规则

selectItemBase4Search 请求或 itemName 空白返回 null，空品牌归空串。本地路匹配 item_base_info.item_name、品牌，要求未删除、默认版本且 yjj_info_id IS NULL，最多10000行。YJJ路先以 item_base_info_yjj.common_name 等于请求 itemName 及品牌查未删除候选，再用 yjj_info_id 批量关联未删除本地标品；绑定查询没有默认版本限制，最多10000条绑定结果。YJJ候选首查本身没有LIMIT，不能把10000说成全部中间读取上限。

本地结果先于YJJ结果，LinkedHashSet按字段去重并过滤空值；YJJ描述取YJJ、itemId/baseNo和禁销取绑定本地。两路都空返回null。isPutOn按全部baseNo查询存在未删除、shelf_status=3且distribution_channel以btwob开头的商品。超过3000条仅告警。不要将返回旧接口语义套用另一个selectItemBase4SearchV2。

## 适用范围

仅本文命名入口和所列条件；其他入口、数据库物理约束及运行投影需要分别验证。

## 必要结果

聚合行数上限与中间候选规模分开；同一请求名在两路分别匹配商品名/通用名。禁销与可上架只代表对应SQL条件，非客户完整可购买校验。

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/outapi/ItemOutApiImpl.java`：本轮读取的当前实现。
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/v2/service/ItemStoreInfoV2ApiImpl.java`：本轮读取的当前实现。
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/base/ItemBaseInfoMapper.xml`：本轮读取的当前实现。
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/store/ItemStoreInfoMapper.xml`：本轮读取的当前实现。

## 验证案例

见 `verification/lifecycle-cases.md` 中关联本规则的场景。案例是验收定义，本轮未执行业务请求或重跑历史业务测试。

## 异常与补偿

查询依次执行、未声明统一快照事务；任一SQL异常传播，不返回部分成功。运行性能/索引及搜索方兼容未验证。

## 当前代码风险

YJJ首查不截断，候选大时IN参数和内存可大于10000；多条查询间无一致快照保证。本轮仅文档核验，未执行EXPLAIN或真实请求。

## 来源与冲突

- 代码行为：本轮逐段读取以上当前源码，具体规则、事务、顺序、异常核验见结构化审校报告。
- 业务人员口径：未新增确认；历史口径不覆盖本轮观测到的源码变化。
- 需求或设计文档：不代替当前实现。
- 冲突：旧文档与当前源码的差异已按本文更正；尚未取得运行证据。

## 维护信息

- 最后核验：2026-09-19
- 关联需求：未新增
