# PMD-SEARCH-002 门店商品批量查询按YJJ、旧标品、门店逐级取值

## 状态

有效。最后核验：2026-09-19。当前源码审校；运行行为未验证。

## 规则

ItemOutApi 薄转发至 ItemStoreInfoV2ApiImpl.queryItemStoreYjjBaseInfoCO。空列表、超过100个原始ID、null或非正数ID整批失败码-1；先限数量再按首次顺序去重。依次查询有效门店商品、有效本地标品、有效YJJ标品，在Java组合；没有三表单SQL左连接，也不转换活动品、不检查shelf_status。

返回 ItemStoreYjjBaseInfoCO 为扁平对象。itemStoreManufacturer/itemStoreSpecs 始终保存门店值；有YJJ时 hasYjjBaseInfo=true，普通manufacturer/specs等标品字段取YJJ；无YJJ有旧标品时false，普通字段取旧标品（itemAlias取relatedWord，未设置prescriptionClassifyText）；连旧标品都无时false，普通manufacturer/specs回退门店值。没有嵌套yjjBaseInfo或审计人时间字段。未命中/已删除门店商品省略，结果按输入首次顺序。

## 适用范围

仅本文命名入口和所列条件；其他入口、数据库物理约束及运行投影需要分别验证。

## 必要结果

分别检查门店原值、当前选中的标品字段与hasYjjBaseInfo；false不等同于无返回资料。

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/outapi/ItemOutApiImpl.java`：本轮读取的当前实现。
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/v2/service/ItemStoreInfoV2ApiImpl.java`：本轮读取的当前实现。
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/outapi/dto/ItemStoreYjjBaseInfoCO.java`：本轮读取的当前实现。
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/store/ItemStoreInfoMapper.xml`：本轮读取的当前实现。
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/base/ItemBaseInfoMapper.xml`：本轮读取的当前实现。
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/yjj/YjjBaseInfoMapper.xml`：本轮读取的当前实现。

## 验证案例

见 `verification/lifecycle-cases.md` 中关联本规则的场景。案例是验收定义，本轮未执行业务请求或重跑历史业务测试。

## 异常与补偿

参数失败不查库，空门店结果为空集合；多次查询无统一快照事务，DB异常传播，不吞为空成功。

## 当前代码风险

已记录为当前查询边界：多次查询间可能读取不同时点；真实请求、索引与发布兼容未验证。

## 来源与冲突

- 代码行为：本轮逐段读取以上当前源码，具体规则、事务、顺序、异常核验见结构化审校报告。
- 业务人员口径：未新增确认；历史口径不覆盖本轮观测到的源码变化。
- 需求或设计文档：不代替当前实现。
- 冲突：旧文档与当前源码的差异已按本文更正；尚未取得运行证据。

## 维护信息

- 最后核验：2026-09-19
- 关联需求：未新增
