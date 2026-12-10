# 日志服务 SLS

日志服务 SLS 是阿里云云原生观测与分析平台，为 Log、Metric、Trace 等数据提供大规模、低成本、实时的平台化服务，一站式覆盖数据采集、加工、存储、查询与分析、可视化、告警、消费与投递（[什么是日志服务](https://help.aliyun.com/zh/sls/what-is-log-service)、[产品文档](https://help.aliyun.com/zh/sls/)）。本页适用于以 ROS 原生模板编写或核对 SLS 资源，给出资源选型、依赖与操作判断；具体配置约束在同目录专题中按需读取。本页只支撑模板生成与离线校验，不宣称部署、库存、权限或运行时健康已验证。

## 资源场景与选型

| 场景 | 资源类型 | 用途与关键条件 |
|---|---|---|
| 新建项目并纳入栈生命周期 | `ALIYUN::SLS::Project` | 创建日志项目，必填 `Properties.Name`，命名须满足官方约束；仅公布输出 `Name`，是同栈日志库、索引取得项目名的来源。命名与配置判断见[创建或复用项目](knowledge://clouds/aliyun/products/sls/create-or-reuse-project.md)与[官方 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sls-project#concept-2325580) |
| 只读查询已有项目属性 | `DATASOURCE::SLS::Project` | 读取既有项目的资源组、配额、状态等属性用于输出或下游决策，必填 `Properties.ProjectName`，目标须已存在；不创建、不修改资源，也不能用来“确保项目存在”。刷新策略与十项公布输出见[创建或复用项目](knowledge://clouds/aliyun/products/sls/create-or-reuse-project.md)与[官方 schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-sls-project) |
| 在已有或新建项目下承载日志写入 | `ALIYUN::SLS::Logstore` | 创建日志库，必填 `ProjectName`、`LogstoreName`，须归属一个项目；保留策略、分区与日志库类型影响写入、查询与成本。决策见[配置日志存储与查询](knowledge://clouds/aliyun/products/sls/configure-storage-and-query.md)与[官方 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sls-logstore) |
| 让日志可查询、可分析 | `ALIYUN::SLS::Index` | 为日志库创建索引，必填 `ProjectName`、`LogstoreName`，共同定位同一项目下的一个日志库，须与目标日志库一致；全文索引与字段索引至少启用一种，未公布返回属性。索引组合与结构见[配置日志存储与查询](knowledge://clouds/aliyun/products/sls/configure-storage-and-query.md)与[官方 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sls-index) |

项目三分决策：项目不存在且需要 ROS 管理其生命周期时新建 `ALIYUN::SLS::Project`；项目已存在、只需把项目名传给下游资源时经字符串参数 `Ref` 复用，不重复创建 Project；还需要读取资源组、配额、状态等属性时用 `DATASOURCE::SLS::Project` 只读查询。取舍与项目名接线见[创建或复用项目](knowledge://clouds/aliyun/products/sls/create-or-reuse-project.md)。

## 资源依赖与能力分层

- 依赖链：Project → Logstore → Index。一个 Project 下可创建多个 Logstore，Logstore 必须归属一个 Project；Index 由 `ProjectName` 与 `LogstoreName` 共同定位同一项目下的一个日志库。
- 分四层判断：资源创建（ROS 部署声明）、写入采集（数据流入需另行配置采集）、索引查询（Index 决定哪些字段可查询、可分析，采集写入数据后查询才有结果）、投递与告警（下游能力，依赖已有数据与查询分析能力）。部署 Logstore 本身不表示已有日志流入，边界见[配置日志存储与查询](knowledge://clouds/aliyun/products/sls/configure-storage-and-query.md)。

## 模板校验

模板结构、`Ref` / `Fn::GetAtt` 合法目标、条件与参数元数据等通用 ROS 校验按[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)与[模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)执行；SLS 专属字段名、条件约束与输出绑定以上述专题和官方 schema 为准。

## 专题导航

- [创建或复用项目](knowledge://clouds/aliyun/products/sls/create-or-reuse-project.md)：新建/复用/只读查询决策、项目命名与归属、数据源刷新策略与输出绑定。
- [配置日志存储与查询](knowledge://clouds/aliyun/products/sls/configure-storage-and-query.md)：保留策略、分区与写入、日志库类型、索引结构、改绑边界与易错差异。
- [产品知识与专题导航](knowledge://clouds/aliyun/products/index.md)
