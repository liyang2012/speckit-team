# PMD-IMG-001 门店商品主图来源及标品查询入口限制

## 状态

有效。最后核验：2026-09-19。当前源码审校；运行行为未验证。

## 规则

实际方法名为 getMasterImgByItemSotreIds（源码保留 Sotre 拼写）。img_source=1 先查对应 itemId 的主图，再按默认基本码主图回退；img_source=2 查商品自身未删除主图；其他来源不进入两分支，空商品输入或查无商品返回空 map。

但标品图片分支只遍历 getItemFileByItemStoreIds 返回的门店商品。该 SQL 左连默认版本主图后在 WHERE 要求 bf.is_delete=0，因此缺少默认主图的商品不进入循环，即使已经查到版本专属主图，也不会写入结果。存在默认主图时才在循环优先采用版本图，版本图 URL 空才退默认图。

## 适用范围

仅本文命名入口和所列条件；其他入口、数据库物理约束及运行投影需要分别验证。

## 必要结果

用返回 map 中是否包含商品及 URL 核对；缺图不自动生成占位，不等同文件不存在于所有表。

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemStoreFileApiImpl.java`：本轮读取的当前实现。
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/base/service/ItemBaseInfoDubboApiImpl.java`：本轮读取的当前实现。
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/base/ItemBaseFileMapper.xml`：本轮读取的当前实现。
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/store/ItemStoreFileMapper.xml`：本轮读取的当前实现。

## 验证案例

见 `verification/lifecycle-cases.md` 中关联本规则的场景。案例是验收定义，本轮未执行业务请求或重跑历史业务测试。

## 异常与补偿

查询只读，无写事务；Mapper/远程查询异常传播，无内部补偿。

## 当前代码风险

没有默认版本主图时，对应版本主图可被入口 SQL 遗漏；多个默认主图行按时间降序遍历并覆盖 map，不能认作严格取最新图。

## 来源与冲突

- 代码行为：本轮逐段读取以上当前源码，具体规则、事务、顺序、异常核验见结构化审校报告。
- 业务人员口径：未新增确认；历史口径不覆盖本轮观测到的源码变化。
- 需求或设计文档：不代替当前实现。
- 冲突：旧文档与当前源码的差异已按本文更正；尚未取得运行证据。

## 维护信息

- 最后核验：2026-09-19
- 关联需求：未新增
