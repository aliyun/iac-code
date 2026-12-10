# 日志服务 SLS

日志服务 SLS 是阿里云的云原生观测与分析平台，为 Log、Metric、Trace 等数据提供大规模、低成本、实时的平台化服务，一站式覆盖数据采集、加工、存储、查询与分析、可视化、告警、消费与投递（[什么是日志服务](https://help.aliyun.com/zh/sls/what-is-log-service)，[产品文档](https://help.aliyun.com/zh/sls/)）。用 ROS 管理 SLS 时先决定项目从哪里来，再规划日志库的存储与写入能力，最后按查询需求配置索引。

## 核心选型

- **项目从哪里来**：新建项目用 `ALIYUN::SLS::Project`；在已有项目下新增日志库或索引时直接以项目名绑定，不在栈内重复创建项目；只需读取已有项目的事实（地域、状态、配额、资源组等）而不改动它，用 `DATASOURCE::SLS::Project`。三种方式的适用条件、创建期选项与绑定写法见[日志项目的创建、复用与查询](knowledge://clouds/aliyun/products/sls/project-management.md)。
- **存储与写入**：日志库的类型、保留策略、分区与端上直采取舍见[日志库的存储与写入配置](knowledge://clouds/aliyun/products/sls/logstore-storage.md)。
- **查询与分析**：让数据可查、可分析见[索引与查询分析配置](knowledge://clouds/aliyun/products/sls/index-query.md)。
- **下游能力边界**：投递与告警构建在项目、日志库与查询分析之上，基于查询分析的告警还依赖索引生效与日志库的查询分析能力。投递、告警的 ROS 资源类型与字段不在已核实来源内，涉及时先查[官方 ROS 资源目录](https://help.aliyun.com/zh/ros/developer-reference/)确认 schema，不得凭 API/SDK 名称推断。

## 资源用途与依赖

依赖链：`ALIYUN::SLS::Project` → `ALIYUN::SLS::Logstore` → `ALIYUN::SLS::Index`。一个项目可含多个日志库，日志库必须归属一个项目，一个日志库至多对应一个索引。

### ALIYUN::SLS::Project

日志数据的顶层容器与隔离边界。必填 `Properties.Name`，命名有字符、首尾与长度约束（见专题）；`DataRedundancyType` 在创建时选择数据冗余方式（`LRS`/`ZRS`）。公布的返回属性仅 `Name`，是同栈 Logstore、Index 的 `ProjectName` 来源。命名细节、创建期选项与复用判断见[日志项目的创建、复用与查询](knowledge://clouds/aliyun/products/sls/project-management.md)，完整定义见[官方 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sls-project)。

### ALIYUN::SLS::Logstore

日志的存储与读写单元，必须归属一个项目，必填 `Properties.ProjectName`、`Properties.LogstoreName`；项目须先存在或由同栈 Project 提供。影响选型的条件：`Mode` 决定查询分析能力，保留策略在有限天数 `TTL` 与永久保存 `PreserveStorage` 之间取舍，分区自动分裂 `AutoSplit` 与上限 `MaxSplitShard` 须配套，`EnableTracking` 控制 WebTracking 端上直采。返回属性为 `LogstoreName`、`ProjectName`。各项取值约束与易错点见[日志库的存储与写入配置](knowledge://clouds/aliyun/products/sls/logstore-storage.md)，完整定义见[官方 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sls-logstore)。

### ALIYUN::SLS::Index

为一个项目中的一个日志库建立查询索引，必填 `Properties.ProjectName` 与 `Properties.LogstoreName`，两者须指向同一项目下的同一个日志库。全文索引（`FullTextIndex`）与字段索引（`KeyIndices`）至少启用一种；同一日志库已有索引时管理现有栈资源而不是重复创建。官方未公布 Index 的返回属性，模板输出应改绑 Project 或 Logstore 的真实返回值。索引结构与分析开关的判断见[索引与查询分析配置](knowledge://clouds/aliyun/products/sls/index-query.md)，完整定义见[官方 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sls-index)。

### DATASOURCE::SLS::Project

只读查询一个已存在的项目，不创建、不修改资源，目标项目须先于本栈存在。必填 `ProjectName`；可输出 `Region`、`Status`、`Quota`、`DataRedundancyType`、`ResourceGroupId` 等事实，适合在复用项目前核对地域与状态或供输出展示；`RefreshOptions` 控制栈更新时是否刷新数据源。用法与完整输出清单见[日志项目的创建、复用与查询](knowledge://clouds/aliyun/products/sls/project-management.md)，完整定义见[官方 schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-sls-project)。

## 关键操作判断

- 区分四个层面：资源创建（ROS 部署）、写入采集（采集规则、WebTracking、SDK 写入等需另行配置）、索引查询（先有索引且已写入数据，查询才有结果）、投递与告警（下游能力）。部署项目或日志库不代表已有日志流入。
- 资源名称与数据查询表达式分开：`Name`、`ProjectName`、`LogstoreName` 与资源逻辑 ID 是资源标识，用于定位与 `Ref`/`Fn::GetAtt` 引用；SLS 搜索/SQL 分析语句和 `KeyIndices` 中的字段名是数据面表达式，不得填入资源命名属性或用作逻辑 ID。
- 单次场景的取值（保留天数、分区数、是否建索引、某种 `Mode` 等）是场景级决策，不构成产品全局限制；用户未要求的可选能力不默认补齐，用户以文字明确指定的模式或规格应显式写入对应属性。
- 离线校验只能核对模板结构、属性约束与引用表达式合法，不宣称库存、权限、部署或运行时健康已验证；地域一致性、写入权限等属部署前核对项。

## 导航与查询顺序

- [产品知识与专题导航](knowledge://clouds/aliyun/products/index.md)
- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)：模板结构与 `Ref`/`Fn::GetAtt` 通用规则
- [模板参数规范（AssociationProperty、Label、分组）](knowledge://clouds/aliyun/products/ros/template-parameters.md)

先读本页确定选型，再按主题读上述同目录专题；通用 ROS 规则见前两条导航。本页与专题未覆盖的字段、枚举或版本差异，用 `aliyun_doc_search`（ROS 类目 `category_id=28850`）或各资源的官方 schema 核对，不得凭记忆或 API/SDK 参数名推断 ROS 属性名与层级。文档检索遇临时故障时回退到本页与随任务提供的离线官方资料，未确认字段注明「未确认，以目标官方 schema 为准」，不据此认定资源类型不受支持；查询 schema 属编写期核对，不同于部署或库存调用，是否允许以当前任务约束为准。
