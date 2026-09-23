# 经营范围校验的前台V2与Consumer边界与税务分类可选缓存与字典查询差异

## 入口与处理过程

`CB-JSP-001`：前台V2平台先行、已建采且filter2才店铺，新分类fallback；Consumer无该fallback；状态11只拒绝不重置成功。 Consumer店铺失败continue，平台在后；Listener itemId和commonName可先后都调用，桥接聚合挂网分类非简码。

`CB-DICT-001`：true默认仅税务内存，false Redis24h；一般字典名称map内存优先，反向map直DB，枚举不是运行全量。 税务miss才DB构树回填；名称字典内存异常/空查DB但不回填，init false没有实际读Redis。

## 完成条件

源码分支和操作先后已核验；DB/Redis/ES及MQ外部结果须分别观察，不以返回值或消息发送充当投影成功。

## 失败与补偿

DTO校验无持久化事务；桥接服务先删后批量插无整体事务。 空范围拒绝，桥接无标品/分类早返回可能留旧值；重消费3仅日志，不保证必补。

只读数据库+缓存回填，不存在跨实例或Redis/DB一致性事务保证。 税务Redis异常不降级；排序wrapper未传查询；字典内存异常捕获再DB，不能混同两入口。

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/dictitem/service/TaxClassifyDubboApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/dictitem/service/DictitemDubboApiImpl.java`
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/config/enums/DictitemTypeEnum.java`
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/config/enums/NonCategoryDictItemEnum.java`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/jspclassify/service/impl/JspClassifyServiceImpl.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/service/JspClassifyDubboApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/common/rocketmq/consumer/core/CommonNameUpdateJspClassifyListener.java`
- `item2/jzt-item-cc/jzt-item-infra/src/main/java/com/jzt/zhcai/item/saleclassify/service/impl/SaleClassifyCommonNameServiceImpl.java`

## 关联规则

- [CB-JSP-001](../rules/CB-JSP-001.md)
- [CB-DICT-001](../rules/CB-DICT-001.md)
