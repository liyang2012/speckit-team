# CB-DICT-001 税务分类可选缓存与字典查询差异

## 状态

有效；2026-09-19依据当前源码修正。运行效果未验证。

## 规则

versionFlag.taxClassifyFlag只控制TaxClassifyDubboApiImpl的税务分类列表：true读取CommonMemoryCacheApi，false读Redis TAX_CLASSIFY_KEY。对应缓存为空才查询DB，构树并写回所选缓存；Redis回填TTL24小时。查询为空直接返回空列表。读取Redis/JSON解析没有统一catch降级DB，因此“连接失败自动直查”不成立。

getInitTaxClassifyList只在flag=true时读取DB并刷新内存；flag=false分支没有Redis取值，局部字符串仍空，不是Redis初始化入口。源码构造的排序wrapper没有传给selectList(null)，不可承诺DB返回已按税务码排序。

DictitemDubboApiImpl.getNameCodeMapByTypeCode独立：类型空返回空map；先从内存字典map按类型前缀筛选，非空直接返回；异常或空结果再查DB，未在此回填缓存。getCodeNameMapByTypeCode直接查DB。不能将税务分类开关外推为全部字典双缓存开关。

DictitemTypeEnum是已声明类型集合（如经营范围、剂型、管理类型、包装、税率、风险策略），不代表运行库全部字典。NonCategoryDictItemEnum保留冷链商品、冷藏西药/器械、除胰岛素冷藏、冷冻、冷链食品的固定映射，实际准入在CB-JSP-001入口分别判断。

### 配置依赖

| 配置 Key | 源码默认值 | 生效条件 | 影响 | 证据引用 |
|---|---|---|---|---|
| `versionFlag.taxClassifyFlag` | `true` | 税务分类列表查询 | true内存、false Redis；不能证明实例一致或实时刷新 | `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/dictitem/service/TaxClassifyDubboApiImpl.java` |

部署值与缓存内容未验证。

## 适用范围

- 包含：本卡明确列出的方法、配置声明和分支。
- 排除：其他同名服务的未读实现、外部运行状态、未指定的全局业务保证。

## 必要结果

本卡的分支、执行顺序及失败边界与源码一致；需要分别验证DB、缓存、消息和下游投影的实际结果。当前源码核验不代表运行验收完成。

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/dictitem/service/TaxClassifyDubboApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/dictitem/service/DictitemDubboApiImpl.java`
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/config/enums/DictitemTypeEnum.java`
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/config/enums/NonCategoryDictItemEnum.java`

## 验证案例

见 [生命周期验证矩阵](../verification/lifecycle-cases.md) 的 `CB-DICT-001` 场景。未运行的业务案例不得记为已通过。

## 异常与补偿

Redis失败无自动DB兜底；初始化false分支与未生效的排序wrapper需要专项复核。内存跨实例刷新时效和Redis有效值均未验证。

## 当前代码风险

Redis失败无自动DB兜底；初始化false分支与未生效的排序wrapper需要专项复核。内存跨实例刷新时效和Redis有效值均未验证。 责任待确认；需要指定输入与对应状态/消息证据复核，不计作已解决。

## 来源与冲突

- 当前源码为实现依据，GitNexus仅定位；旧版超出实现的描述已修订。
- 原正文/审校记录保存在v3.7.0基线和review历史；未提供业务人员确认，代码风险是否需改变行为待确认。
- 中间件未连接，物理DDL未查验，部署配置和调度执行未验证。

## 维护信息

- 最后核验：2026-09-19
- 关联规则：`CB-BRAND-001`、`CB-SC-001`、`CB-JSP-001`、`CB-TAG-001`、`CB-ACTIVE-001`
- 关联需求：无
