# 批量图片人工与自动审核分流

## 触发条件与入口

需审配置命中→PENDING；否则逐图下载/OCR/敏感词→拒绝或SYSTEM→先批量写审核记录→再更新允许通过的图片。

## 核心业务对象

对象、条件和范围与下列关联规则一致；入口同名不意味着跨仓自动汇聚。

## 正常处理过程

### PCA-AUDIT-004

已核对ZipUploadServiceImpl批量图片分支：经营模式命中需审核配置时创建PENDING_REVIEW记录，本分支不进行OCR自动通过。无需人工审核时遍历图片URL，OCR文本及分词每50项发敏感词检测；命中敏感词则REJECTED并阻止该商品图片更新，敏感词串最多截180字符；无敏感词的已检查图片置SYSTEM。

读取/OCR/检测任意异常也REJECTED，但统一文案“图片大于5M”，不能凭文案断定文件超限。每张下载有5MB检查。先批量写审核记录，再独立调用batchItemStoreFile更新允许通过的商品，不能将两次远程调用视为整体事务。单图上传也调用OCR，但不属于此批量审核记录流程。

## 状态变化与必要结果

需人工审核的仍待审；自动拒绝的不加入图片更新集合。审核记录写入使用CC Mapper REPLACE INTO，不据此推断未核实的物理唯一键。

## 失败表现

图片异常当前按驳回处理，可能误报5M；两个持久化调用间可部分完成，无此层跨调用原子性或自动补偿。运行审核服务与文件系统未验证。

## 重试与补偿

本轮未执行运行请求，也未证明外部投影最终完成。重试必须依据具体调用方或消费者实现，不由 MQ 名称推断。

## 并发、顺序与幂等

外部/OCR异常与文件超限共用驳回文案，排障需原异常证据；不能据空敏感词或SYSTEM证明外部识别覆盖完整。

## 关联规则

`PCA-AUDIT-004`

## 代码证据

- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/change/ItemChangeAuditMapper.xml`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/change/service/ItemChangeAuditApiImpl.java`
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/common/upload/service/ZipUploadServiceImpl.java`

## 验证案例

见 verification/lifecycle-cases.md。2026-09-19 为源码审校日期，不是运行验证日期。
