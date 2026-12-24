# PolarDB-X 建库模式与账号授权选型

本页自足覆盖 `ALIYUN::PolarDBX::Database` 在已有 PolarDB-X 2.0 实例上建库的字段、授权、返回与变更边界，足以完成绑定与输出核对；只读查询、1.0（DRDS）建库或形态/升级评估不适用，已有 2.0 库的配置迁移与旧库保护另见[2.0 既有数据库配置迁移与旧库保护](knowledge://clouds/aliyun/products/polardbx/database-existing-config-migration.md)，实例不存在时本资源无法补救，回[产品入口](knowledge://clouds/aliyun/products/polardbx/polardbx.md)。依据 [`ALIYUN::PolarDBX::Database` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-polardbx-database) 与 [PolarDB-X 产品说明](https://help.aliyun.com/zh/polardb/polardb-for-xscale/what-is-polardb-for-xscale/)。

## 查阅与工具边界

本页已覆盖建库所需的类型、字段、绑定与输出核对；无本地缺口或目标环境冲突时，不再发起官方资料检索、`GetResourceType` 或遍读其他专题。确有新增缺口才进入[官方资料核对与未决边界](knowledge://clouds/aliyun/products/polardbx/lookup-order-and-retry.md)，并按该页核对与停手规则处理。

## 字段对照（防跨资源误用）

- 实例标识是 `DBInstanceId`（非 `DrdsInstanceId`）；库名是 `DatabaseName`（非 `DbName`/`DrdsDatabaseName`）。
- 模式是 `Mode`（`auto`/`drds`，非 DRDS `Type` 的 `HORIZONTAL`/`VERTICAL`）；字符集是 `CharacterSetName`（非 `Encode`）。
- 库级授权用 `AccountPrivilege` 完整词，非 `ALIYUN::DRDS::Account` 的 `R`/`W`/`DDL`/`DML` 缩写。
- 由栈新建或创建时配置数据库用本创建资源，不用只读 `DATASOURCE::DRDS::DrdsDB`，也不用 1.0 的 `ALIYUN::DRDS::DrdsDB`。

## 按业务选择 Mode

`Mode` 可选、不可更新，官方取值只有 `auto` 与 `drds`：接受自动分区、建表少写分区语法选 `auto`（创建表无需指定分区键）；已备专用分库分表语法、需显式分片键选 `drds`（不支持自动分区，建表须用专用分库分表语法指定分库分表键）。官方未给出省略 `Mode` 时的默认模式，未确认不推断，已定模式显式写入；建库后不能靠改模板在 auto/drds 间切换。**auto 不等于免设计主键**：默认主键拆分可简化迁移，仍需按业务合理设计主键以避免性能瓶颈（应用/表设计判断，建库参数替代不了）。

## 必填输入与账号授权

官方属性表必填四项（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-polardbx-database)）；这是资源属性约束，不是模板参数键清单：

- `DBInstanceId`（String，不可更新）：已存在的 PolarDB-X 2.0 实例 ID。
- `DatabaseName`（String，不可更新）：数据库名。
- `CharacterSetName`（String，不可更新）：官方属性表与资源目录 schema 一致给出 `utf8`、`gbk`、`latin1`、`utf8mb4`（schema 标 `AllowedValues`），按业务数据在这四项内选定，不自行扩充；目标环境 schema 不同以其为准。建库后不可改，字符集未定即停手确认。
- `Accounts`（List，允许更新）：库级授权列表，每项必含 `AccountName`（获授权账号名）与 `AccountPrivilege`（官方取值 `ReadWrite`、`ReadOnly`、`DMLOnly`、`DDLOnly`），两子项均允许更新。子属性只有这两项：不写入 `ALIYUN::DRDS::Account` 的 `Password`、`DbPrivileges`（及其 `DbName`/`Privilege`），也不因要授权改用该账号资源或 `ALIYUN::DRDS::DrdsDB` 的 `AccountName`/`Password`。

可选属性：`Mode`（String，不可更新，见上节）、`DatabaseDescription`（String，允许更新），按业务需要写入，不当必填补齐。

账号归属未决：官方正文说给“新创建的账号”授权，资源目录摘要说填“已有账号”。这只影响环境侧前置核对（账号是否须先存在、由谁创建），不影响 `Accounts` 必填与每项两子项：账号与权限已定就逐项写入，不省略、不留空、不改用别的资源；需确认账号存在性或同名冲突时停手核实，不推断本资源会创建实例级账号。

输入约束：四项必填各自绑定本资源属性，不借用另一资源输入；下游 `Ref`/`Fn::GetAtt` 仍指向同一资源。调用方点名由某参数提供 `Accounts`（或其他属性）取值时，按其指定的对象与形式绑定：参数本身就是账号列表（Json/List 形状）就直接 `Ref` 该参数并保持形状，不自行假设它是含 `Accounts` 键的包装对象而加 `Fn::Select` 取子键，仅当调用方数据契约明确给出包装键名时才嵌套取值。切换输入来源只换绑定目标，调用方要求保留的旧参数照原样保留；其余参数命名、属性表达式与下游引用逐项回读，确认没改形状、没误接另一资源输入。字符集四值与授权四值是属性层服务端约束，由 ROS 在属性处校验；资源定义的枚举/`AllowedValues` 不自动成为调用方参数的取值限制，除非调用方明确给出。必填属性参数化时以无 `Default` 表达必填；调用方说“必填参数/无默认值”不等于要求写 `Required` 键。`Required` 只影响控制台展示、不参与校验，除非调用方明确点名该键或控制台展示元数据，否则不写（[ROS 模板参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。口令等敏感值经输入传入，不在模板、输出或文档硬编码。

## 返回值与输出

`Fn::GetAtt` 可返回 `CharacterSetName`、`DBInstanceId`、`DatabaseName`、`DatabaseDescription`、`Accounts`。读创建的库名直接对创建资源 `Fn::GetAtt` 取 `DatabaseName`，不用输入参数回显，也不直接 `Ref` 资源自身当库名；无需为此追加 `DATASOURCE::DRDS::DrdsDB`、`DependsOn` 或其他资源。“建库资源无返回属性、先创建再同库名查询并建依赖”只适用于 `ALIYUN::DRDS::DrdsDB`。

## 报错核对顺序

报错先改绑定，不靠增删资源、依赖或参数键试探：

- **输入参数**：先确认实例标识属于已核实的 2.0 建库路径，再按字段对照逐项核对取值来源与下游引用是否仍绑定本资源，重点查是否误用另一资源输入、属性表达式是否偏离调用方点名的绑定对象与形式。
- **类型**：`DBInstanceId`、`DatabaseName`、`CharacterSetName`、`Mode`、`DatabaseDescription` 为 String，`Accounts` 为 List；必填项无整数属性，不把列表写成字符串，也不把 String 写成列表或对象。
- **输出**：创建与只读查询支持的返回属性不同；读库名用本资源 `DatabaseName`（清单见上节），不用 `Ref` 资源自身、输入参数回显或数据源 `DrdsDatabaseName` 顶替。

## 变更与易错边界

不可更新项有改动诉求先停手核对替代路径（如新建库再迁移），不把改模板属性当原地更新；允许更新项按栈更新提交。目标是既有 2.0 库时，先按[2.0 既有数据库配置迁移与旧库保护](knowledge://clouds/aliyun/products/polardbx/database-existing-config-migration.md)决策先后判停：不可更新项立即停手保护旧库，仅可更新项才核实本栈归属；允许更新项仅对已核实本栈管理的对象处理。未覆盖或与目标环境 schema 冲突时保留未决点、不猜默认值、不放宽校验；本页已标注的未决点只影响环境侧前置确认，不影响字段绑定与输出核对，无需另读核对页。
