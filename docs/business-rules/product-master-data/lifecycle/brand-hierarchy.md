# 品牌直接层级维护

## 触发条件与入口

editBrand 新建时初始化状态；updateBrandStatus 查询品牌→禁用自身及直接子级，或检查父状态后启用自身。两入口不是统一业务事务。

## 核心业务对象

对象、条件和范围与下列关联规则一致；入口同名不意味着跨仓自动汇聚。

## 正常处理过程

### PMD-BRAND-001

禁用品牌时在同一事务更新自身及 parent_brand_no 等于其 brandNo 的直接子品牌，不递归所有后代。启用子品牌仅在父记录存在且状态为禁用时拒绝；父记录不存在会放行。启用父品牌不启用子品牌。

新建时无 parentBrandNo 默认启用；有父记录继承父状态；填写父编码但找不到父记录则禁用。编辑已有品牌走 updateById，不重新执行新增初始化。

## 状态变化与必要结果

观察自身与直接子级状态。不存在的目标品牌返回成功且不写；brandNo 为空也不执行状态更新。

## 失败表现

updateBrandStatus 有 @Transactional；异常传播。editBrand 无对应整体事务注解，名称重复检查返回失败。

## 重试与补偿

本轮未执行运行请求，也未证明外部投影最终完成。重试必须依据具体调用方或消费者实现，不由 MQ 名称推断。

## 并发、顺序与幂等

层级操作不是递归；创建缺父禁用而启用缺父放行，属于当前边界，实际孤立层级数据未验证。

## 关联规则

`PMD-BRAND-001`

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/brand/sercive/BrandApiImpl.java`

## 验证案例

见 verification/lifecycle-cases.md。2026-09-19 为源码审校日期，不是运行验证日期。
