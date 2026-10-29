# GitNexus 自动补丁工具

该目录只负责给当前机器已经安装的 GitNexus 应用 `item-domain` 定制补丁，
不安装 GitNexus，不固定 pnpm，也不提供 GitNexus 启动包装器。

`1.6.12` 补丁包含 Dubbo、Kafka、RocketMQ、RabbitMQ、DataX、MyBatis（含 MyBatis Plus 通用 CRUD）和 XXL-Job extractor
扩展，以及 JavaScript、TypeScript、Vue Options API 的同名调用关系修复。
还包含 Vue/Nuxt 前端 HTTP 请求来源、对象成员、路径拼接与函数 UID 提取；
索引和 group 使用同一解析模块。需要网关改写或后端有歧义的请求只保留候选，
不会写成确定跨仓边。详见 [前端 HTTP 维护与回归](../gitnexus-patches/frontend-http/README.md)。
同时修正 `dist/cli/ai-context.js` 的 AGENTS 生成规则：按任务范围调用图分析、复用未变化的检查结果、对截断结果拆分补证，并使用项目约定的已安装 CLI。仅此说明模板变化不需要重建业务索引。

## 使用

将整个 `tools/gitnexus-runtime/` 目录复制到其他 macOS 或 Linux 机器，然后执行：

```bash
tools/gitnexus-runtime/apply-patch.sh
```

脚本会依次：

1. 通过 `gitnexus` 命令、`npm root -g` 或 `pnpm root -g` 自动定位安装目录。
2. 读取已安装 GitNexus 的版本，并选择 `patches/gitnexus@<version>.patch`。
3. 判断补丁是“已应用”“可应用”还是“存在冲突”；旧版补丁已应用时，逐文件确认并只补齐尚未应用的部分。
4. 应用前备份受影响的原文件。
5. 应用补丁，并执行反向补丁检查和 JavaScript 语法检查。

重复执行是安全的；补丁已经存在时不会再次修改文件。

## MyBatis Plus 表关系（1.6.12）

维护源码位于 `../gitnexus-patches/enhanced-extractors/mybatis-plus.js`，由既有
`MyBatisExtractor` 在 group 提取阶段调用。它复用 `custom::datax::table::<表名>`
契约：查询作为 consumer，写入作为 provider，`saveOrUpdate` / `saveOrUpdateBatch`
同时记录读写。每条关系绑定到**实际调用 CRUD 的 Java 方法**，附带实体、接收者类型、
CRUD 方法名和调用行；不是为外部依赖制造虚拟 Mapper 方法。

支持范围：

- 本仓源码内的 `BaseMapper<T>`、`IService<T>`、`ServiceImpl<M,T>`，以及能确定实体的
  本地泛型继承；通过全限定名、显式 import 或无歧义的通配 import 识别框架类型。
- Mapper 常用方法：`insert`、`update`、`updateById`、`delete`、`deleteById`、
  `deleteBatchIds`、`deleteByMap`，以及 `selectById`、`selectBatchIds`、`selectByMap`、
  `selectOne`、`selectCount`、`selectList`、`selectPage`、`selectMaps`、`selectMapsPage`、`selectObjs`。
- Service 常用方法：`save`、`saveBatch`、`saveOrUpdate`、`saveOrUpdateBatch`，
  `update`、`updateById`、`updateBatchById`，`remove`、`removeById`、`removeByIds`、`removeByMap`，
  以及 `getById`、`listByIds`、`listByMap`、`getOne`、`getMap`、`getObj`、`count`、
  `list`、`page`、`listMaps`、`listObjs`、`pageMaps`。方法集合核对了本机缓存的官方 3.4.2 源码。
- 类型明确的字段、参数、局部变量，以及 ServiceImpl 的隐式调用、`this`、
  `baseMapper`、`this.baseMapper`、`getBaseMapper()`；保留局部、循环、catch、lambda 遮蔽。
- 实体使用官方 `@TableName("表名")` 或 `@TableName(value="表名")` 的显式字面量；
  表名按既有 XML/DataX 契约去 schema、转小写。`keepGlobalPrefix=true` 或无法静态确定时跳过。
- 自定义同名方法和 XML 覆盖优先：不再假定它们执行 Plus 默认 CRUD；XML 沿用原提取方式。
- 使用真实图谱的文件、方法名和 0 基起始行解析调用方 UID；重载分别绑定。
  图谱没有对应方法时保留空 UID，不制造节点。group 去重仅为新增 Plus 契约扩展到方法和操作，
  保留同一文件的不同 CRUD 入口，其他契约保持原去重规则。

边界：不推测缺失 `@TableName` 时的命名策略或全局前缀，不解析注解常量、外部 JAR
中的自定义泛型基类、嵌套/匿名类、构造器中的调用、显式 super 调用及方法引用，不还原 Wrapper 条件、链式 Wrapper、
动态 SQL、字段映射、逻辑删除 SQL 或运行时拦截器改写。自定义同名重载按方法名保守排除。
本阶段记录的是静态表访问关系，不是实际执行 SQL、物理删除或跨数据库隔离的运行证明。
解析错误、读取失败和超过 GitNexus 现有文件大小限制会打印跳过警告，不静默当作完整覆盖。

完整补丁同时支持官方基线安装、已有前端 HTTP 补丁升级、前端 HTTP 之前的旧补丁升级和重复执行。
升级所需的 `patches/legacy/gitnexus@1.6.12-before-mybatis-plus.patch`、
`patches/gitnexus@1.6.12-mybatis-plus-upgrade.patch` 和前端升级文件须随整个目录复制。
未知冲突仍拒绝写入。旧版本补丁没有新增 Plus 能力。

应用后重新连接 GitNexus MCP，使新进程加载运行时。**替换运行时不会更新已保存的 group 契约**；
经用户明确要求后，执行 `gitnexus group sync item-domain --exact-only --verbose` 生成新表关系。
仅此提取器变化不需要重建单仓基础索引；若调用方源码超出已有索引基准，UID 可能为空，
基础索引刷新仍须按工作区授权及统一脚本处理。

回归（`GITNEXUS_ROOT` 指向隔离测试安装或待验证安装）：

```bash
GITNEXUS_ROOT=/path/to/gitnexus node tools/gitnexus-patches/enhanced-extractors/test-mybatis-plus.mjs
GITNEXUS_ROOT=/path/to/gitnexus node tools/gitnexus-patches/enhanced-extractors/test-enhanced-extractors.mjs
GITNEXUS_ROOT=/path/to/gitnexus node tools/gitnexus-runtime/test-apply-patch.mjs
```

Plus 回归包含真实 Java 索引管线及临时 LadybugDB 的调用方绑定，临时文件和数据库会清理；
安装回归在临时副本验证检查只读、备份、完整性、幂等和冲突拒绝，不修改提供的安装目录。

## 指定安装目录

自动定位失败时，可以显式指定：

```bash
tools/gitnexus-runtime/apply-patch.sh \
  --root /path/to/lib/node_modules/gitnexus
```

也可以使用环境变量：

```bash
GITNEXUS_ROOT=/path/to/gitnexus \
  tools/gitnexus-runtime/apply-patch.sh
```

## 只检查

```bash
tools/gitnexus-runtime/apply-patch.sh --check
```

- 返回 `0`：补丁已经应用。
- 返回 `2`：补丁尚未全部应用，但可以安全补齐。
- 返回其他非零值：版本不受支持、目录不可写或补丁存在冲突。

## 版本支持

当前包含 `GitNexus 1.6.9`、`1.6.10`、`1.6.11`、`1.6.12` 补丁。其他版本会安全退出，不会尝试强制应用。
升级 GitNexus 后，需要先生成并验证对应的
`patches/gitnexus@<新版本>.patch`，再把补丁文件随脚本一起复制。

`1.6.11` 补丁保留上游 GraphQL 配置和提取流程；Dubbo、DataX 契约先写入
单仓暂存集合，所有提取器成功后才统一保存，兼容上游的单仓失败处理语义。

### 1.6.11 调用关系修复

已将 `../gitnexus-official-1.6.11-call-resolution-runtime-patch/` 中的 13 个运行时
文件合入 `patches/gitnexus@1.6.11.patch`，与原有 13 个 extractor 相关文件互不重叠。
复制本目录即可使用，不依赖原交付目录或其压缩包。`1.6.9`、`1.6.10` 补丁未改动。

修复导入函数与实例方法同名时的错误调用边：裸调用 `detail()` 按词法作用域解析，
`this.detail()` 保留实例方法调用；真实局部绑定仍能遮蔽同名导入。
来源交付版本为 `official-1.6.11-call-resolution-runtime.1`，源码提交为
`2f9bb2de14c8e0145c4da93fdd5a0b00c1a84889`。源码和测试修改可在原交付目录的
`gitnexus-official-v1.6.11-source.patch` 中审查。

无论是官方安装、已应用旧版 extractor 补丁，还是仅应用调用关系补丁，均使用上面的
同一个入口。只有每个文件都能确认“已应用”或“可应用”时才会写入；同一个文件内的
部分补丁状态或其他冲突会拒绝应用。

前端 HTTP 扩展支持完整的已知旧 1.6.12 补丁升级：安装器先检查
`patches/legacy/gitnexus@1.6.12-before-frontend-http.patch` 已应用，再预检
`patches/gitnexus@1.6.12-frontend-http-upgrade.patch` 差量，全部通过后才备份和写入。
这些文件须与完整版本补丁一起复制；任意部分冲突仍拒绝写入。

应用后需重启 GitNexus/MCP 进程，再重建受影响的 JS/TS/Vue 项目索引。替换运行时
不会自动修正已有索引中的调用边；只有跨仓关系受影响时才需要重新同步 group。

维护时可在工作区根目录对隔离安装运行调用关系回归：

```bash
GITNEXUS_ROOT=/path/to/isolated/gitnexus \
  node tools/gitnexus-patches/call-resolution/test-call-resolution.mjs
```

该测试直接执行运行时解析管线，检查 JS/TS 的导入、别名、命名空间、`this`、局部
遮蔽和错误自调用，以及 Vue Options API 的同名调用。此次合并已在隔离副本验证
上述场景，并通过原有 Dubbo wildcard、DataX、RabbitMQ、MyBatis、XXL-Job 回归。
安装流程验证覆盖官方基线、旧 extractor 补丁、仅调用关系补丁、两者均已应用，
以及冲突拒绝写入；这不代表已有业务项目索引已重建或 group 已重新同步。

### 1.6.12 适配与外置索引

`1.6.12` 在官方发行包上重新生成补丁，保留新增的 group 外置存储归属校验、
JS/TS/Vue 的模块级导入约束与 wildcard re-export 行为。原有 extractor 和
同名调用修复继续生效。升级验证包含 Dubbo、DataX、RabbitMQ、MyBatis、XXL-Job
和 JS/TS/Vue 运行时回归。

dev2 当前的 9 个项目使用官方 `GITNEXUS_STORAGE_ROOT` 目录布局：

```text
dev2/.gitnexus/<repo-basename>-<canonical-path-hash>/
```

全局 registry 记录各项目的 `storagePath`，因此已注册仓库直接运行普通
`gitnexus analyze`、`gitnexus status` 和 MCP 查询即可找到外置索引。
批量重建脚本 `tools/gitnexus-reindex.sh` 会设置工作区索引根；首次索引其他
检出目录时，用绝对路径指定 `GITNEXUS_STORAGE_ROOT`。无需修改全局 shell 或
把本机 dev2 路径强加给其他工作区。`GITNEXUS_STORAGE_PATH` 优先级更高且指向
单个完整索引，禁止将它设为多个项目共用的根目录。

迁移备份保存在 `dev2/.gitnexus/backups/migration-20260914/`，包含原索引、
registry、contracts 和逐文件校验记录。机器级 registry/group 仍保留在
`~/.gitnexus/`。旧 MCP 连接若仍持有迁移前的缓存，应重新连接；新进程会读取
已更新的 registry。

本机此次升级还涉及 LadybugDB 存储版本 `43 → 42`：旧索引无法由当前引擎直接
读取，因此迁移后用 1.6.12 重建了全部 7 个结构索引，并恢复原有向量索引。
嵌入缓存版本同时由 v4 变为 v5；复用 Java 向量前，逐条验证旧输入哈希、两版
分块、结构成员提取和最终嵌入文本一致，其余输入由官方 `embeddings sync`
重新计算。CC 迁移前的向量数为 0，本次保留该基线。

本次验证结果保存在 `.gitnexus/verification-1.6.12/completion-report.json`：
7 个索引均为 `up-to-date`，Java PDG 基础块可查询；group 为 15,567 个契约、
7,916 条 exact 关系，无缺失或不可读仓库。仓库/契约关系未减少，44 条关系的
入口代表引用更新后已检查对应源文件和名称。维护及 Wiki 路径测试 46 项通过，
文档检查 21 项通过，当前会话和新 MCP 进程均完成查询验证。

官方外置存储说明见 [GitNexus v1.6.12 发布说明](https://github.com/abhigyanpatwari/GitNexus/releases/tag/v1.6.12)。

脚本依赖目标机器已有 `node`、`git` 和 `gitnexus`。如果 GitNexus 安装目录
需要管理员权限，请使用有写权限的账号执行，或通过 `--root` 指定目录后提升权限。
