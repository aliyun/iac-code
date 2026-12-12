# 云数据库ClickHouse

云数据库ClickHouse 是开源列式数据库 ClickHouse 的阿里云托管服务，面向联机分析处理（OLAP），支持 SQL 查询，基于大宽表的聚合分析性能突出，具备高压缩比、多核并行计算与向量化执行等特性。产品分企业版与社区兼容版，两版功能与内核不同，选型前先对照官方版本说明（[什么是云数据库ClickHouse](https://help.aliyun.com/zh/clickhouse/product-overview/what-is-apsaradb-for-clickhouse)、[产品文档](https://help.aliyun.com/zh/clickhouse/)）。

本页是 ROS 原生模板（`ROSTemplateFormatVersion: 2015-09-01`）中 ClickHouse 资源的入口，覆盖 `ALIYUN::ClickHouse::SynDb` 与 `DATASOURCE::ClickHouse::DBCluster` 的用途、依赖与影响选型的约束；字段结构、变更步骤与输出清单在同目录专题按需读取。

## 核心选型

- 版本：`ALIYUN::ClickHouse::SynDb` 的官方定义是“云数据库ClickHouse社区兼容版同步任务”，用 ROS 编排 RDS MySQL 到 ClickHouse 的同步面向社区兼容版；企业版集群的迁移方案须另查产品文档，不能照搬该资源的约束。
- 复用已有实例还是同栈创建：这两个类型都不创建底层实例。集群与 RDS 实例必须已存在——同栈创建时用 `Ref` / `Fn::GetAtt` 把实例 ID 传给同步任务形成依赖，并为实例配置删除保护；跨栈或外部复用时由参数传入 ID，并把实例生命周期留在其所属栈。
- 是否引入数据源查询：只有需要既有集群的连接串、端口、规格、版本等事实时才声明 `DATASOURCE::ClickHouse::DBCluster`；已知集群 ID 时直接传参即可，数据源不是必需步骤。
- 存量栈改同步配置：SynDb 全部属性“允许更新”均为否，改账号口令、同步表清单、限流或忽略开关都不能指望原地更新，需新建任务承接新配置再稳妥下线旧任务。先分清变更层级：只改写模板引用（如把 `CkPassword` 的 `Ref` 指向另一已声明参数）不触发云端变更，按需求保留其余字段即可，不必新建任务；对已上线栈执行更新才走新建承接路径。见[同步任务配置变更与既有实例保护](knowledge://clouds/aliyun/products/clickhouse/syndb-change-and-protection.md)。

## 资源用途与依赖

### ALIYUN::ClickHouse::SynDb：RDS MySQL 到社区兼容版的同步任务

把已有 RDS MySQL 实例中的指定表同步到已有 ClickHouse 社区兼容版集群，不创建集群或实例。必填共 8 项：`DbClusterId`（指向已有集群）、`RdsId`（指向已有 RDS 实例）、两侧账号口令（`CkUserName`/`CkPassword`、`RdsUserName`/`RdsPassword`）、`SkipUnsupported` 与 `SynDbTables`。`SkipUnsupported` 必须显式布尔（`true` 忽略不支持同步的表结构，`false` 不忽略），`SynDbTables` 是列表且最多 10 项，项内含必填 `Schema` 与 `Tables`。连接与限流为可选：`ClickhousePort`、`RdsPort`、`RdsVpcId`、`RdsVpcUrl`、`LimitUpper`（每秒最多同步行数）。输出为 `SynDbs`、`DbClusterId`、`RdsId`。所有属性均不允许更新，这决定了存量栈只能走新建承接路径，变更步骤与既有实例保护见[同步任务配置变更与既有实例保护](knowledge://clouds/aliyun/products/clickhouse/syndb-change-and-protection.md)。字段结构、敏感值处理与最小片段见[同步任务字段核对](knowledge://clouds/aliyun/products/clickhouse/syndb-sync-fields.md)，完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-clickhouse-syndb)。

### DATASOURCE::ClickHouse::DBCluster：已有集群信息查询

按 `Properties.DBClusterId`（大写 B）只读查询一个已有集群的详情，不创建、不修改集群；在 `Resources` 中声明，输出经 `Fn::GetAtt` 像普通资源属性一样使用。可选 `RefreshOptions` 控制栈更新时是否刷新，`AllowedValues` 为 `Always`、`Never`（`Never` 表示更新时不刷新，默认值官方摘录未给出）。输出共 41 项，覆盖身份归属、网络连接、规格引擎、计费生命周期与能力开关，可把既有集群事实喂给同步任务或其他资源。其属性与输出用 `DBClusterId`，而 SynDb 用 `DbClusterId`，拼写不可互换。输出分组与选择见[已有集群信息查询](knowledge://clouds/aliyun/products/clickhouse/dbcluster-datasource.md)，完整定义见[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-clickhouse-dbcluster)。

## 关键约束与易错边界

- 拼写：`DbClusterId`（SynDb）与 `DBClusterId`（数据源）指同一集群 ID 但不可互换；`ClickhousePort` 是小写 h；数据源输出前缀 `DB`/`Db` 不统一，须逐字对照官方清单。
- `SkipUnsupported` 是必填布尔而非可省略开关；`SynDbTables` 是列表且上限 10 项，不是逗号分隔字符串或无上限列表。
- 不可更新是 SynDb 的产品级约束，影响所有云端配置变更路径；是否触发替换更新、云端结果如何，以官方文档与 ROS `GetResourceType` 核实为准，不预设替换效果。
- 数据源只查询、SynDb 只同步，二者都不创建底层实例；本页不覆盖其他 ClickHouse 资源类型，不据此推断产品整体能力范围。
- 摘录未展开的结构（`SynDbTables` 项内 `Tables` 明细、`SynDbs` 结构、可选属性默认值与范围、`RefreshOptions` 默认值、数据源 `Ref` 返回值）用 ROS `GetResourceType`（`product="ros"`、`action="GetResourceType"`，指定 `ResourceType`）或官方文档确认，不填猜测值。

## 导航

- 字段语义与官方示例：用 `aliyun_doc_search`（ROS 传 `category_id=28850`）或官方帮助文档核对；仍未覆盖的字段以 `GetResourceType` 实时结果为准，不填猜测值。
- 通用模板写法与参数元数据：见官方[ROS 模板结构](https://help.aliyun.com/zh/ros/user-guide/template-structure)与[Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)（含 `NoEcho`、`AssociationProperty`、`AssociationPropertyMetadata`）。
- 既有实例保护与变更预览：[ROS 资源（DeletionPolicy）](https://help.aliyun.com/zh/ros/user-guide/resources)、[替换更新](https://help.aliyun.com/zh/ros/user-guide/perform-a-replacement-update-for-a-stack-resource)、[更改集](https://help.aliyun.com/zh/ros/user-guide/create-a-change-set)、[启用删除保护](https://help.aliyun.com/zh/ros/user-guide/enable-deletion-protection)。
