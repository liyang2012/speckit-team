# PR-STEP-001 起购、最小单位与当前步长合同

## 状态

有效。最后核验：2026-09-19（Codex 当前源码审校；未执行业务运行验收）。

## 规则

起购startNum和最小单位minUnit仍读取旧item_restrict的未删除行，与新明细客户范围独立。Web checkMinUnitFailReason要求大小包装都可拆零；允许小数时0<minUnit<=1且scale<=2，否则必须>=1整数。null拆零参数按0处理并拒绝配置。

CC V2/V3和front V2先把空/0包装归1：大包装非零且不可拆零优先，其次中包装不可拆零，否则默认中包装起购/加购、1减购。配置startNum在不可拆零包装上向上取倍数；未配置startNum而配置minUnit时据中包装取整。可拆零时minUnit覆盖加/减/可售单位。均可拆零而没有minUnit时中包装用于minUnit、减步长1，允许小数的canSaleNum/市场最小单位为0.01。

front末尾将addNum等于subtractNum（有minUnit分支也设置）；CC fillStepByMinUnit的非空minUnit分支提前return，不能笼统说所有入口最后均强制相等。CC V3直接修改所传包装对象，取同ID第一条；无map key的商品不返回，id→null仍有默认包装。CC商品组装先复制包装字段避免沿用旧计算值，查询成功且map非空后调用一次V3，空/失败响应保留已有商品结果。

front对外findStepInfo先从ES取包装，再统一查询，复用原算法并附specialTotalRestrictList；仅特殊总量不改变包装步长。当前没有findStepInfoWithRestrictRules专用合同。front商品组装透传到itemRestrictInfo.specialTotalRestrictList；CC商品组装单独specialTotalRestrictList。这些查询不计算剩余额度，也不证明库存状态已判8；原规则中该状态的具体调用证据已不足。

## 适用范围

当前列明入口与当前源码；数据库、缓存、消息和下游投影的运行结果未验证。

## 必要结果

| 条件 | 当前结果 |
|---|---|
| 大包装10不可拆，start12 | 起购向上取20 |
| 双可拆、minUnit0.25、无start | 起购与可售/步长按0.25 |
| 客户无额度但旧表有start/min | 商品级步长仍可补入 |
| 特殊总量0 | 透传列表，不把包装步长置0 |
| ES无包装商品 | front返回空map或跳过该商品 |

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictV2ApiService.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictApiImpl.java#ItemRestrictApiImpl#findStepInfoV3`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemStoreInfoEsApiImpl.java#ItemStoreInfoEsApiImpl#initRestrictInfo`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/store/ItemRestrictMapper.xml`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/restrict/service/impl/ItemRestrictServiceV2Impl.java`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/restrict/dubbo/ItemRestrictDubboImpl.java#ItemRestrictDubboImpl#findStepInfo`
- `item2/jzt-item-web/jzt-item-app/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictService.java#ItemRestrictService#checkMinUnitFailReason`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/SyncRestrictToEsListener.java`

## 验证案例

上述必要结果是源码推导的验证预期；验证矩阵见 `../verification/lifecycle-cases.md`，未执行。

## 异常与补偿

ES无包装不返回对应商品，front catch返回失败或原商品列表；消息ES投影需PR-SYNC单独验收，库存状态8现缺当前入口证据。

## 当前代码风险

CC直接步长接口会改输入对象；CC和front minUnit提前return细节不同。front组装catch可能返回部分更新商品。旧DTO特殊列表为null时front Dubbo直接new ArrayList可抛出异常，是否遇到该输入需验证。原“库存不足必设8”需重新定位实际状态计算链；不继续用已缩成委派的旧类作证据。

## 来源与冲突

- 当前代码为本轮事实来源；业务人员口径未提供，不将未经确认的业务意图写成已满足要求。
- 文档旧描述不符处按当前实现修正；运行行为未验证。

## 维护信息

- 审校者：Codex；核验日期：2026-09-19；依据：当前源码。
- 责任 Owner / Reviewer：待指定；本轮审校者不替代维护责任人。
