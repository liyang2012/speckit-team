# 门店商品主图读取

## 触发条件与入口

getMasterImgByItemSotreIds 按来源分组→版本主图与默认主图查询→按默认主图返回行组装，或查商品自有主图。本篇仅确认读取链，批量上传另见变更审核能力。

## 核心业务对象

对象、条件和范围与下列关联规则一致；入口同名不意味着跨仓自动汇聚。

## 正常处理过程

### PMD-IMG-001

实际方法名为 getMasterImgByItemSotreIds（源码保留 Sotre 拼写）。img_source=1 先查对应 itemId 的主图，再按默认基本码主图回退；img_source=2 查商品自身未删除主图；其他来源不进入两分支，空商品输入或查无商品返回空 map。

但标品图片分支只遍历 getItemFileByItemStoreIds 返回的门店商品。该 SQL 左连默认版本主图后在 WHERE 要求 bf.is_delete=0，因此缺少默认主图的商品不进入循环，即使已经查到版本专属主图，也不会写入结果。存在默认主图时才在循环优先采用版本图，版本图 URL 空才退默认图。

## 状态变化与必要结果

用返回 map 中是否包含商品及 URL 核对；缺图不自动生成占位，不等同文件不存在于所有表。

## 失败表现

查询只读，无写事务；Mapper/远程查询异常传播，无内部补偿。

## 重试与补偿

本轮未执行运行请求，也未证明外部投影最终完成。重试必须依据具体调用方或消费者实现，不由 MQ 名称推断。

## 并发、顺序与幂等

没有默认版本主图时，对应版本主图可被入口 SQL 遗漏；多个默认主图行按时间降序遍历并覆盖 map，不能认作严格取最新图。

## 关联规则

`PMD-IMG-001`

## 代码证据

- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/base/ItemBaseFileMapper.xml`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/store/ItemStoreFileMapper.xml`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/base/service/ItemBaseInfoDubboApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemStoreFileApiImpl.java`

## 验证案例

见 verification/lifecycle-cases.md。2026-09-19 为源码审校日期，不是运行验证日期。
