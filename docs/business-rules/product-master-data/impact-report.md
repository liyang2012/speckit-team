# product-master-data 反向影响索引报告

- schema_version: 1
- wiki_revision: 5
- paths: 18
- symbols: 45
- tables: 22
- topics: 15
- entrypoints: 12
- external_rules: 0
- unmapped_signals: 0

## 未映射信号

- 无。

## 跨能力规则依赖

- 无。

## 跨能力数据依赖

| 依赖方向 | 本能力组件 | 外部能力 | 依赖类型 |
|---|---|---|---|
| 出向 | `SalesApplyToErpRocketService` → ERP | ERP 系统 | MQ 消息通知 |
| 出向 | 标品编辑 7+ MQ 消息 | ES 同步 / 三方同步 / 图片同步 | MQ 消息通知 |
| 入向 | ERP 回执 MQ | ERP 系统 | MQ 消费（触发门店商品创建） |
| 双向 | 品牌状态联动 | category-brand-tag | 同库表引用 |
| 出向 | 经营简码分类 | category-brand-tag | 分类数据引用 |
