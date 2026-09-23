# 经营简码选择与独立厂家维护

## 触发条件与入口

fillJpsNo 是分类计算/查询入口；thirdAddManufacture 是独立厂家新增编辑入口，二者不声明直接调用顺序。

## 核心业务对象

对象、条件和范围与下列关联规则一致；入口同名不意味着跨仓自动汇聚。

## 正常处理过程

### PMD-CLASSIFY-001

fillJpsNo 返回分类对象，本方法不写 item_base_info。空分类/批文/通用名按空串处理，按 else-if 首个命中选择：进口或普通药品且批文包含 H、通用名不在 JpsOneFlag 排除项时为0101；符合国药准字S或开头S且非胰岛素为0104；国药准字Z/B/C或开头Z为0105；胰岛素配H为0110、配S/J为0111；指定终止妊娠名称配H及药品类别为0112。

另有中药材0201、饮片0202、食品0403/0404/0405/0409、器械0501与130223、化妆品0601、消毒用品0603。未匹配且批准文号非空，会查同批准文号、默认版本、经营简码与文本非空的最新创建标品兜底；该查询没有显式 is_delete 条件。兜底也未命中才返回未填分类。

### PMD-MANU-001

thirdAddManufacture 的请求或厂家名称为空返回失败。无 manufactureId 时新增，manufacture_status=2，备注“系统自动审核（新品审核）”；有 ID 时按主键更新名称、拼音首字母编码及修改人/时间，不重新设置审核状态。manufacture_nm 和 manu_memory_code 均取拼音首字母。

getManufactureListForThird 用 Mapper UNION ALL 合并未删除 ERP 厂家与未删除且 status=2 的三方厂家；支持名称/编码模糊条件并分页，UNION ALL 不去重。

## 状态变化与必要结果

返回值反映当前顺序匹配或历史兜底；是否保存由调用方决定，不能说调用 fillJpsNo 已写库。

新增检查自动审核字段；编辑检查原状态保持。列表展示只证明查询过滤，不证明申码全链完成。

## 失败表现

只读计算/兜底查询无独立写事务；数据库异常传播，无内部重试。

单次 Mapper 写入，没有此方法级整体事务/自动重试；数据库异常传播，更新行数未用来判定成功。

## 重试与补偿

本轮未执行运行请求，也未证明外部投影最终完成。重试必须依据具体调用方或消费者实现，不由 MQ 名称推断。

## 并发、顺序与幂等

JpsOneFlag 排除项缺少后续0112分支列出的“地诺前列酮”；普通/进口、H批文且仅该名称时先命中0101。历史兜底也未显式过滤删除标品。应确认业务口径，当前不改代码。

该入口不查名称重复，查询 UNION ALL 不去重；是否有数据库约束及实际重复数据本轮未查库确认。

## 关联规则

`PMD-CLASSIFY-001`, `PMD-MANU-001`

## 代码证据

- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/dictitem/ItemThirdManufactureMapper.xml`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/base/service/ItemBaseInfoPendingDubboApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/dictitem/service/ManufactureDubboApiImpl.java`

## 验证案例

见 verification/lifecycle-cases.md。2026-09-19 为源码审校日期，不是运行验证日期。
