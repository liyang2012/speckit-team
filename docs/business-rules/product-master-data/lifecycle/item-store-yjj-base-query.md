# 批量商品的标品字段选择

## 触发条件与入口

ItemOutApi.queryItemStoreYjjBaseInfoByItemStoreIds→queryItemStoreYjjBaseInfoCO：参数校验→去重→门店/旧标品/YJJ分步查→按原始首次顺序组成扁平对象。

## 核心业务对象

对象、条件和范围与下列关联规则一致；入口同名不意味着跨仓自动汇聚。

## 正常处理过程

### PMD-SEARCH-002

ItemOutApi 薄转发至 ItemStoreInfoV2ApiImpl.queryItemStoreYjjBaseInfoCO。空列表、超过100个原始ID、null或非正数ID整批失败码-1；先限数量再按首次顺序去重。依次查询有效门店商品、有效本地标品、有效YJJ标品，在Java组合；没有三表单SQL左连接，也不转换活动品、不检查shelf_status。

返回 ItemStoreYjjBaseInfoCO 为扁平对象。itemStoreManufacturer/itemStoreSpecs 始终保存门店值；有YJJ时 hasYjjBaseInfo=true，普通manufacturer/specs等标品字段取YJJ；无YJJ有旧标品时false，普通字段取旧标品（itemAlias取relatedWord，未设置prescriptionClassifyText）；连旧标品都无时false，普通manufacturer/specs回退门店值。没有嵌套yjjBaseInfo或审计人时间字段。未命中/已删除门店商品省略，结果按输入首次顺序。

## 状态变化与必要结果

分别检查门店原值、当前选中的标品字段与hasYjjBaseInfo；false不等同于无返回资料。

## 失败表现

参数失败不查库，空门店结果为空集合；多次查询无统一快照事务，DB异常传播，不吞为空成功。

## 重试与补偿

本轮未执行运行请求，也未证明外部投影最终完成。重试必须依据具体调用方或消费者实现，不由 MQ 名称推断。

## 并发、顺序与幂等

已记录为当前查询边界：多次查询间可能读取不同时点；真实请求、索引与发布兼容未验证。

## 关联规则

`PMD-SEARCH-002`

## 代码证据

- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/outapi/dto/ItemStoreYjjBaseInfoCO.java`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/base/ItemBaseInfoMapper.xml`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/store/ItemStoreInfoMapper.xml`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/yjj/YjjBaseInfoMapper.xml`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/outapi/ItemOutApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/v2/service/ItemStoreInfoV2ApiImpl.java`

## 验证案例

见 verification/lifecycle-cases.md。2026-09-19 为源码审校日期，不是运行验证日期。
