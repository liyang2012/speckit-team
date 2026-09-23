# 标品与商品主数据生命周期验证矩阵

| 编号 | 场景 | 关联规则 | 前提 | 动作 | 观察点 | 结果 |
|---|---|---|---|---|---|---|
| PMD-V-001 | 标品编辑正常保存 | `PMD-BASE-001`,`PMD-BASE-002` | 标品存在，修改关联词/卖点 | saveItemBaseInfo | 主表与条件事件 | 同baseNo属性更新，通知按实际分支条件触发 |
| PMD-V-002 | 标品编辑多版本影响 | `PMD-BASE-001` | base_no 有默认版本和区域版本 | 编辑关联词 | `item_base_info` 两个版本 | 两个版本关联词都被更新 |
| PMD-V-003 | 品牌集合清空 | `PMD-BASE-001` | 原有品牌关联，新集合为空 | 编辑品牌 | 主表与关联表 | 主表品牌清空，旧关联未删除；登记风险 |
| PMD-V-004 | 禁用父品牌级联 | `PMD-BRAND-001` | 父品牌 A 启用，子品牌 B 启用 | 禁用 A | `item_brand_classify` | A 和 B 都被禁用 |
| PMD-V-005 | 启用子品牌需父品牌启用 | `PMD-BRAND-001` | 父品牌 A 禁用 | 启用 B | API 响应 | 阻断，"请先启用上级品牌" |
| PMD-V-006 | 版本主图优先 | `PMD-IMG-001` | 来源1，默认主图与版本专属主图均存在 | 查询主图 | 返回map | 循环内使用版本图 |
| PMD-V-007 | 图片来源标品回退 | `PMD-IMG-001` | img_source=1，无版本专属图片 | 查询主图 | 返回图片 | 回退到默认版本图片 |
| PMD-V-008 | 图片来源商品模式 | `PMD-IMG-001` | img_source=2 | 查询主图 | 返回图片 | 从 item_store_file 返回 |
| PMD-V-009 | 化学药自动分类 | `PMD-CLASSIFY-001` | 普通或进口，批文含H、阿莫西林 | fillJpsNo | 返回CO | 0101；本方法不写库 |
| PMD-V-010 | 胰岛素自动分类 | `PMD-CLASSIFY-001` | 普通药品，approval_no 以 H 开头，通用名含"胰岛素" | fillJpsNo | jsp_classify_no | 0110 |
| PMD-V-011 | 三方厂家自动审核 | `PMD-MANU-001` | 三方申码中新厂家 | thirdAddManufacture | `item_third_manufacture` | 写入，manufacture_status=2 |
| PMD-V-012 | 通知失败边界 | `PMD-BASE-002` | 本地提交后首个事件抛异常 | 模拟afterCommit | 后续事件与DB | DB已提交；后续发送可能未执行；本轮未运行 |
| PMD-V-013 | 缺默认主图但有版本图 | `PMD-IMG-001` | 来源1，版本图存在、默认主图不存在 | 查询主图 | SQL返回集合和map | 商品未进入组装循环；不能保证返回版本图 |
| PMD-V-014 | 新建品牌状态继承 | `PMD-BRAND-001` | 父品牌已禁用 | 新建子品牌 | `item_brand_classify` | 新品牌状态继承父品牌（禁用） |
| PMD-V-015 | 本地路有效命中 | `PMD-SEARCH-001` | 默认未删、本地item_name匹配、yjj_info_id为空 | selectItemBase4Search | 聚合DTO | 本地描述和身份返回；isPutOn按btwob前缀上架SQL |
| PMD-V-016 | YJJ路有效命中 | `PMD-SEARCH-001` | YJJ common_name匹配，关联未删除本地非默认标品 | selectItemBase4Search | 聚合DTO | 非默认关联也返回；身份来自本地描述来自YJJ |
| PMD-V-017 | YJJ匹配与删除边界 | `PMD-SEARCH-001` | 分别只有item_name匹配、未关联、YJJ删除、本地删除 | selectItemBase4Search | 分步查询 | 仅商品名命中但通用名不符不进YJJ路；无有效关联不返回 |
| PMD-V-018 | 搜索查询双路聚合 | `PMD-SEARCH-001` | 本地和 YJJ 同时命中，字段含重复和新增值 | selectItemBase4Search | 字段顺序、去重、baseNo 集合 | 本地值在前、YJJ 新值在后；全部 baseNo 参与上架判断 |
| PMD-V-019 | 批量有效YJJ | `PMD-SEARCH-002` | 门店与旧标品和YJJ均有效 | 批量查询 | 扁平字段 | itemStore字段门店值；manufacturer/specs等取YJJ，hasYjjBaseInfo=true |
| PMD-V-020 | 批量无有效YJJ | `PMD-SEARCH-002` | YJJ无效，分别有/无有效旧标品 | 批量查询 | 扁平字段 | 有旧标品取旧字段；否则普通厂家规格回退门店；flag=false |
| PMD-V-021 | 批量参数、去重与顺序 | `PMD-SEARCH-002` | 准备空、非法、101 条、重复、乱序和未命中 ID | queryItemStoreYjjBaseInfoByItemStoreIds | 错误码、Mapper 调用、结果顺序 | 非法整批返回 -1 且不查库；重复只返回一次，未命中省略，命中项按首次输入顺序 |
| PMD-V-022 | 上下架与活动品边界 | `PMD-SEARCH-002` | 有效但未上架门店商品；传入活动商品 ID | queryItemStoreYjjBaseInfoByItemStoreIds | SQL 条件和关联身份 | 不按 shelf_status 过滤；不转换原商品，严格按传入 ID 当前 item_id 关联 |

## 验证边界

2026-09-19 已按当前源码修正场景定义，未执行上述业务测试或真实请求。版本条件、MQ 调用和审核返回不自动证明并发互斥、投影交付或业务成功。运行验证须逐条记录输入、规则、目标数据、失败和最终结论。
