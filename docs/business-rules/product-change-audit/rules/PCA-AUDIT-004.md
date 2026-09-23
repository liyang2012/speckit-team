# PCA-AUDIT-004 批量图片按人工审核配置或OCR结果分流

## 状态

有效。最后核验：2026-09-19。当前源码审校；运行行为未验证。

## 规则

已核对ZipUploadServiceImpl批量图片分支：经营模式命中需审核配置时创建PENDING_REVIEW记录，本分支不进行OCR自动通过。无需人工审核时遍历图片URL，OCR文本及分词每50项发敏感词检测；命中敏感词则REJECTED并阻止该商品图片更新，敏感词串最多截180字符；无敏感词的已检查图片置SYSTEM。

读取/OCR/检测任意异常也REJECTED，但统一文案“图片大于5M”，不能凭文案断定文件超限。每张下载有5MB检查。先批量写审核记录，再独立调用batchItemStoreFile更新允许通过的商品，不能将两次远程调用视为整体事务。单图上传也调用OCR，但不属于此批量审核记录流程。

## 适用范围

仅本文命名入口和所列条件；其他入口、数据库物理约束及运行投影需要分别验证。

## 必要结果

需人工审核的仍待审；自动拒绝的不加入图片更新集合。审核记录写入使用CC Mapper REPLACE INTO，不据此推断未核实的物理唯一键。

## 代码证据

- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/common/upload/service/ZipUploadServiceImpl.java`：本轮读取的当前实现。
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/change/service/ItemChangeAuditApiImpl.java`：本轮读取的当前实现。
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/change/ItemChangeAuditMapper.xml`：本轮读取的当前实现。

## 验证案例

见 `verification/lifecycle-cases.md` 中关联本规则的场景。案例是验收定义，本轮未执行业务请求或重跑历史业务测试。

## 异常与补偿

图片异常当前按驳回处理，可能误报5M；两个持久化调用间可部分完成，无此层跨调用原子性或自动补偿。运行审核服务与文件系统未验证。

## 当前代码风险

外部/OCR异常与文件超限共用驳回文案，排障需原异常证据；不能据空敏感词或SYSTEM证明外部识别覆盖完整。

## 来源与冲突

- 代码行为：本轮逐段读取以上当前源码，具体规则、事务、顺序、异常核验见结构化审校报告。
- 业务人员口径：未新增确认；历史口径不覆盖本轮观测到的源码变化。
- 需求或设计文档：不代替当前实现。
- 冲突：旧文档与当前源码的差异已按本文更正；尚未取得运行证据。

## 维护信息

- 最后核验：2026-09-19
- 关联需求：未新增
