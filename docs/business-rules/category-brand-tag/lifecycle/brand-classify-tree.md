# 品牌状态的直接子级联动与新增继承与平台挂网分类物理删除、排序与经营简码检查

## 入口与处理过程

`CB-BRAND-001`：状态仅直接子级联；父缺失启用分支允许、新增却设0；名称是应用查重。 先读品牌→改当前→按parent更新直接子；树只根加直接子，无递归全部后代。

`CB-SC-001`：平台删除检查直接子和商品关系，不检查简码关系；SQL物理删除；排序根节点按level1。 检查→分类写→删旧简码→插新→事件；详情Redis未中→标品baseNo→关联→10分钟回填。

## 完成条件

源码分支和操作先后已核验；DB/Redis/ES及MQ外部结果须分别观察，不以返回值或消息发送充当投影成功。

## 失败与补偿

updateBrandStatus有事务而editBrand无；状态操作没有活动MQ调用。 空品牌成功，缺父例外；编码do-while无硬界限，去掉并发唯一及MQ补偿承诺。

保存/删方法无@Transactional，分类及简码关系多步+消息不能视为一体。 不存在返回失败，Redis无catch降级，删后发送异常可能已提交；残余简码关系和竞态留风险。

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/brand/sercive/BrandApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/saleclassify/service/SaleClassifyDubboApiImpl.java`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/saleClassify/SaleClassifyMapper.xml`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/saleClassify/SaleClassifyRefMapper.xml`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/saleClassify/SaleClassifyJspRefMapper.xml`

## 关联规则

- [CB-BRAND-001](../rules/CB-BRAND-001.md)
- [CB-SC-001](../rules/CB-SC-001.md)
