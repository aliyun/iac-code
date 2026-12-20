# PolarDB-X 建库模式与账号授权选型

本页面向在已有 PolarDB-X（2.0）实例上新建数据库、又希望建表少写分区语法的场景，说明 `ALIYUN::PolarDBX::Database` 的建库路径核对、`Mode` 条件化选择、字符集与账号授权、主键设计提醒与停手边界。产品入口见 [PolarDB-X 产品入口](knowledge://clouds/aliyun/products/polardbx/polardbx.md)。依据 [`ALIYUN::PolarDBX::Database` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-polardbx-database) 与 [PolarDB-X 产品说明](https://help.aliyun.com/zh/polardb/polardb-for-xscale/what-is-polardb-for-xscale/)。PolarDB-X 1.0（DRDS）的水平/垂直拆分是另一条建库路径，见 [拆分方式选型](knowledge://clouds/aliyun/products/polardbx/database-sharding.md)，不与本页模式互套。

本页只覆盖 PolarDB-X（2.0）建库路径：DRDS 的字段清单与“建库资源无返回属性”结论不适用于本资源，DRDS 路径的拆分、创建与查询专题只在走 DRDS 路径时读。本页已收录的字段、取值与返回属性可直接采用；未收录或与目标环境冲突的项按 [官方资料核对与未决边界](knowledge://clouds/aliyun/products/polardbx/lookup-order-and-retry.md) 核实并保留未决点。

## 何时采用

- 调用方明确要求在当前 PolarDB-X（2.0）实例上由本栈新建数据库（不是只读查询、也不是 DRDS 1.0 建库），且希望建表时少写分区语法。
- 实例已存在并由调用方提供实例标识；本资源不创建实例、网络或底层存储，也不能补救实例不存在。
- 只是评估产品/实例形态、升级或规格时，先回 [产品形态分层判断](knowledge://clouds/aliyun/products/polardbx/product-form-decisions.md)，不声明建库资源；调用方已点名由本栈建库则不必读该页。

## 先核对建库路径（停手边界）

实例标识必须对应已核实的 `ALIYUN::PolarDBX::Database` 建库路径。未确认目标实例属于该路径前，不把既有 DRDS 字段与账号权限缩写互套过来：

- 实例标识是 `DBInstanceId`，不是 DRDS 的 `DrdsInstanceId`；库名是 `DatabaseName`，不是 `DbName`/`DrdsDatabaseName`。
- 建库模式是 `Mode`（`auto`/`drds`），不是 DRDS `Type` 的 `HORIZONTAL`/`VERTICAL`；字符集是 `CharacterSetName`，不是 DRDS 的 `Encode`。
- 库级授权取值是 `AccountPrivilege` 的 `ReadWrite`/`ReadOnly`/`DMLOnly`/`DDLOnly`，不是 DRDS 实例级账号 `ALIYUN::DRDS::Account` 的 `R`/`W`/`DDL`/`DML` 缩写。
- **创建还是只读**：需求要求由栈新建数据库或创建时配置数据库时，类型是创建资源 `ALIYUN::PolarDBX::Database`，不是只读的 `DATASOURCE::DRDS::DrdsDB`，也不是 1.0 的 `ALIYUN::DRDS::DrdsDB`。

路径、字符集或账号授权未核实即停手，不改模板试探，也不凭 API/SDK 参数推断 ROS 属性。

## 按业务选择 Mode

`Mode` 可选，官方取值 `auto` 与 `drds`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-polardbx-database)）：

- **接受自动分区、希望建表少写分区语法 → `auto`**：该模式数据库支持自动分区，创建表时无需指定分区键。
- **已准备专用分库分表语法、需显式指定分片键 → `drds`**：该模式不支持自动分区，创建表时需使用专用的分库分表语法指定分库分表键。

判断与边界：

- 官方正文未给出省略 `Mode` 时的默认模式；模式影响建表语法，业务是否接受自动分区未确认前不推断默认值，业务已定模式时显式写入。
- `Mode` 与 `DatabaseDescription` 官方标为可选，按业务需要写入，不当作必填补齐。
- `Mode` 不可更新：建库后不能靠改模板属性在 auto/drds 间切换；有此诉求先停手核对替代路径（如新建库再迁移），不把改属性当可行更新。
- **auto 不等于免设计主键**：产品说明明确默认主键拆分可简化迁移，但仍需根据业务特点合理设计主键以避免性能瓶颈。auto 只是建表无需指定分区键，不是免去主键设计；主键设计是应用/表设计判断，不是建库参数能替代的。

## 必填输入与账号授权

官方属性表必填四项（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-polardbx-database)）；这是资源属性约束，不是模板参数键清单：

- `DBInstanceId`（String，不可更新）：已存在的 PolarDB-X 实例 ID。
- `DatabaseName`（String，不可更新）：数据库名。
- `CharacterSetName`（String，不可更新）：字符集。官方属性表与资源目录 schema 摘要一致给出 `utf8`、`gbk`、`latin1`、`utf8mb4`（schema 标为 `AllowedValues`），按业务数据的字符集在这四项内选定，不自行扩充；目标环境 schema 给出不同集合时以其为准。建库后不可改，字符集未定即停手确认，不先建库再改。
- `Accounts`（List，允许更新）：库级授权列表，每项必含 `AccountName`（获得该库授权的账号名）与 `AccountPrivilege`（权限，官方取值 `ReadWrite`、`ReadOnly`、`DMLOnly`、`DDLOnly`，两子项均允许更新）。授权取值是完整词，不是 `ALIYUN::DRDS::Account` 的 `R`/`W`/`DDL`/`DML` 缩写。子属性只有这两项：不写入 `ALIYUN::DRDS::Account` 的 `Password`、`DbPrivileges`（及其 `DbName`/`Privilege`），也不因为要授权就改用该账号资源或 `ALIYUN::DRDS::DrdsDB` 的 `AccountName`/`Password`。

可选属性：`Mode`（String，不可更新）见上节；`DatabaseDescription`（String，允许更新）。

账号存在性与归属：官方资源正文把 `AccountPrivilege` 描述为给“新创建的账号”授权，而资源目录摘要描述为填写“已有账号”，两处表述不一致。该歧义只影响环境侧前置核对（账号是否须先存在、由谁创建），不影响 `Accounts` 必填、也不影响每项必须给出 `AccountName` 与 `AccountPrivilege`：账号与权限已确定时逐项写入，不因这处表述差异省略必填项、留空或改用别的资源。需要确认账号在目标实例上是否存在、同名账号会被创建还是冲突时停手核实，不推断本资源会创建实例级账号。本资源只声明库级授权；实例级账号的新建与变更是另一类操作（DRDS 路径见 [账号创建与变更可行性](knowledge://clouds/aliyun/products/polardbx/account-update-decisions.md)），不在本资源职责内。

输入约束：四项必填各自绑定到本资源的对应属性，不借用另一资源的输入；字符集四值与授权四值是资源属性层的服务端约束，由 ROS 在属性处校验，不是调用方参数定义必须复制的白名单。账号口令等敏感值经输入传入，不在模板、输出或文档中硬编码。

## 返回值与输出

`Fn::GetAtt` 可返回 `CharacterSetName`、`DBInstanceId`、`DatabaseName`、`DatabaseDescription`、`Accounts`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-polardbx-database)）。

- 读取创建的数据库名称直接对创建资源经 `Fn::GetAtt` 取 `DatabaseName`，不用输入参数回显替代，也不直接 `Ref` 资源自身当库名。
- 不需要为读库名追加 `DATASOURCE::DRDS::DrdsDB`、`DependsOn` 或其他资源：那是 DRDS 只读查询资源，其输入 `DrdsDatabaseName` 与返回属性清单属于 DRDS 路径。“建库资源无返回属性、先创建再同库名查询并建立依赖”的结论只适用于 `ALIYUN::DRDS::DrdsDB`，见 [创建与查询操作决策](knowledge://clouds/aliyun/products/polardbx/database-operations.md)（DRDS 路径才读）。

## 报错核对顺序

报错时先改绑定，不靠增删资源、依赖或参数键试探：

- **输入参数报错**：先确认实例标识属于已核实的 PolarDB-X（2.0）建库路径；再逐个属性核对取值来源是否绑定到本资源字段、下游 `Ref`/`Fn::GetAtt` 是否仍指向同一资源；重点查是否误用另一资源的输入——`DrdsInstanceId`、`DbName`、`Encode`、`DrdsDatabaseName` 与 DRDS 权限缩写都不属于本资源。
- **类型报错**：`DBInstanceId`、`DatabaseName`、`CharacterSetName`、`Mode`、`DatabaseDescription` 为 String，`Accounts` 为 List；本资源必填项中没有整数属性，不把列表写成字符串，也不把 String 属性写成列表或对象。
- **输出报错**：创建与只读查询各自支持的返回属性不同——本资源上述五项可直接 `Fn::GetAtt`；`ALIYUN::DRDS::DrdsDB` 无返回属性，须另接数据源；`DATASOURCE::DRDS::DrdsDB` 的已核实返回清单见[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)。读“库名”用本资源 `DatabaseName`，不用 `Ref` 资源自身、输入参数回显或数据源的 `DrdsDatabaseName` 顶替。

## 变更与易错边界

- 允许更新：`Accounts`（含子项 `AccountName`/`AccountPrivilege`）与 `DatabaseDescription`；不可更新：`DBInstanceId`、`DatabaseName`、`CharacterSetName`、`Mode`。改模式、字符集、库名或实例先停手核对替代路径，不把改模板属性当原地更新。
- 常见误配：把 `DrdsInstanceId`/`DbName`/`Encode` 套到本资源；`AccountPrivilege` 填缩写；把 auto 当成无需设计主键；为读库名追加 DRDS 数据源与依赖；实例标识路径未核实就选资源。
- 本地未覆盖、与目标环境 schema 冲突或账号归属未核实时，按 [官方资料核对与未决边界](knowledge://clouds/aliyun/products/polardbx/lookup-order-and-retry.md) 记录未决点；资料临时不可用不改写已核实结论。

返回 [PolarDB-X 产品入口](knowledge://clouds/aliyun/products/polardbx/polardbx.md)。
