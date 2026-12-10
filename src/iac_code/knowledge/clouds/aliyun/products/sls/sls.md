# 日志服务 SLS

日志服务 SLS 是阿里云云原生观测与分析平台，为 Log、Metric、Trace 等数据提供大规模、低成本、实时的平台化服务，一站式覆盖数据采集、加工、存储、查询与分析、可视化、告警、消费与投递（[什么是日志服务](https://help.aliyun.com/zh/sls/what-is-log-service)、[产品文档](https://help.aliyun.com/zh/sls/)）。本页适用于以 ROS 原生模板（`ROSTemplateFormatVersion` 为 `2015-09-01`）编写或核对 SLS 资源，支撑模板生成与离线校验，不宣称部署、库存、权限或运行时健康已验证。

## 核心选型

| 场景 | 资源类型 | 关键约束与专题 |
|---|---|---|
| 新建项目并纳入栈生命周期 | `ALIYUN::SLS::Project` | 必填 `Properties.Name`；命名与配置判断见[创建或复用项目](knowledge://clouds/aliyun/products/sls/create-or-reuse-project.md)与[官方 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sls-project#concept-2325580) |
| 只读查询已有项目属性 | `DATASOURCE::SLS::Project` | 必填 `Properties.ProjectName`，目标须已存在；不创建、不修改资源，见[创建或复用项目](knowledge://clouds/aliyun/products/sls/create-or-reuse-project.md)与[官方 schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-sls-project) |
| 在已有或新建项目下承载日志写入 | `ALIYUN::SLS::Logstore` | 必填 `ProjectName`、`LogstoreName`；存储与写入决策见[配置日志存储与查询](knowledge://clouds/aliyun/products/sls/configure-storage-and-query.md) |
| 让日志可查询、可分析 | `ALIYUN::SLS::Index` | 必填 `ProjectName`、`LogstoreName`；索引结构见[配置日志存储与查询](knowledge://clouds/aliyun/products/sls/configure-storage-and-query.md) |

项目三分决策：项目不存在且需要 ROS 管理其生命周期时新建；项目已存在、只把项目名传给下游资源时用参数 `Ref` 复用，不重复创建 Project；还需要读取资源组、配额、状态等属性时用 `DATASOURCE::SLS::Project` 查询。取舍细节见[创建或复用项目](knowledge://clouds/aliyun/products/sls/create-or-reuse-project.md)。

## 关键约束速览

以下为影响设计的关键约束摘要，适用条件、摘录出入与完整定义见对应专题和官方 schema：

- 项目 `Name`：仅小写字母、数字、连字符（`-`），须以小写字母或数字开头和结尾；长度与唯一性完整约束以[官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sls-project#concept-2325580)为准。
- 数据源 `RefreshOptions`：官方资源定义给出的 `AllowedValues` 为 `Always` / `Never`，`Never` 表示栈更新时不刷新；取值语义见[官方定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-sls-project)。
- 日志库保留：`TTL` 取值 1–3600 天；永久保存用 `PreserveStorage=true`，此时 `TTL` 不生效（[官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sls-logstore)）。
- 索引：全文索引与字段索引至少启用一种；Index 未公布返回属性（[官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sls-index)）。

## 资源依赖与能力分层

- 依赖链：Project → Logstore → Index。一个 Project 下可建多个 Logstore；Index 由 `ProjectName` 与 `LogstoreName` 共同定位同一项目下的一个日志库。
- 分四层判断：资源创建（ROS 部署）、写入采集（数据流入需另行配置采集）、索引查询（Index 决定哪些字段可查询、可分析，有数据写入后查询才有结果）、投递与告警（下游能力，依赖已有数据与查询分析能力）。部署 Logstore 本身不表示已有日志流入。

## 引用与输出判断

- `Ref` 的合法目标是已声明资源、已声明参数或 ROS 伪参数；`Fn::GetAtt` 只能取已声明资源公布的返回属性，不能以参数或伪参数为被取属性的资源。两者目标集合不同，不得混用。
- 下游 `ProjectName` 来源：已有项目用参数并经 `Ref` 绑定；同栈新建项目用 `Fn::GetAtt` 取 Project 的 `Name`，同时建立依赖。
- 输出绑定真实返回属性：Project 公布 `Name`；Logstore 公布 `LogstoreName`、`ProjectName`；Index 未公布返回属性，输出改绑项目或日志库的返回值；`DATASOURCE::SLS::Project` 的输出属性清单见[创建或复用项目](knowledge://clouds/aliyun/products/sls/create-or-reuse-project.md)。
- 需要调用方提供的项目名等外部输入应参数化并用 `Ref` 绑定，不硬编码业务名称；参数类型、`AssociationProperty`、约束与默认值按用户要求设置，不主动添加，规范见[模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。

## 编写判断与字段核对

- 用户以文字明确指定的模式、规格或取值（如日志库类型）应显式写入对应 ROS 属性，即使与服务默认值相同；只补充必填、条件必填或用户要求的属性，不主动补齐可选默认值。
- 字段核对顺序：本入口与专题 → 官方 ROS 资源文档/schema → 仍无法确认时明确标注未确认项，不得凭记忆或 API/SDK 参数习惯推断 ROS 属性名与嵌套层级。
- 查询官方 schema 元数据（如 ROS `GetResourceType`）属于编写期核对手段，不同于部署或库存调用，是否允许以当前任务约束为准。元数据临时不可用不构成资源类型不受支持的证据，应改用已提供的官方字段继续编写并标注未确认项。
- 单次场景的取值（保留天数、分区数、某阶段是否建索引）不构成产品全局限制，不得固化为通用规则。
- 采集写入、投递、告警的 ROS 资源字段本知识库未覆盖；编写相关模板前查询官方 ROS 资源文档确认 schema，无法确认时明确说明。

## 相关页面

- [创建或复用项目](knowledge://clouds/aliyun/products/sls/create-or-reuse-project.md)：新建/复用/查询决策、命名与归属约束、数据源刷新策略与输出绑定。
- [配置日志存储与查询](knowledge://clouds/aliyun/products/sls/configure-storage-and-query.md)：保留策略、分区与写入、日志库类型、索引结构与易错边界。
- [产品知识与专题导航](knowledge://clouds/aliyun/products/index.md)
- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)
- [模板参数规范（AssociationProperty、Label、分组）](knowledge://clouds/aliyun/products/ros/template-parameters.md)
