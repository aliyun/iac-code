# DataWorks 平台能力与选型

产品入口见[大数据开发治理平台 DataWorks 产品入口](knowledge://clouds/aliyun/products/dataworks/dataworks.md)。

## 何时采用 DataWorks

适合需要在多种大数据与 AI 计算服务之间统一完成数据集成、大数据 AI 一体化开发、数据分析和主动式数据资产治理的场景，例如数据仓库、数据湖、湖仓一体和 Data+AI 方案的全生命周期管理，能力介绍见[什么是 DataWorks](https://help.aliyun.com/zh/dataworks/user-guide/what-is-dataworks)。若只需要创建或调整计算引擎、网络等底层云资源，应使用对应产品的 ROS 资源；DataWorks 通用资源组的创建由 `ALIYUN::DataWorks::ResourceGroup` 承载，见[创建 DataWorks 通用资源组](knowledge://clouds/aliyun/products/dataworks/create-resource-group.md)。

DataWorks 不是 MaxCompute、E-MapReduce、Hologres、Flink、AnalyticDB、StarRocks、PAI 等计算引擎的替代品。上述引擎是官方资料中的常见示例，不是完整支持清单；做引擎选型时以当前[DataWorks 产品文档](https://help.aliyun.com/zh/dataworks/)为准。

## 能力边界

- 平台能力覆盖数据集成、开发、分析与治理的协同管理，不等于底层引擎的容量、版本或网络配置已经自动满足业务要求。
- 官方产品能力包含权限管控等数据安全能力；工作空间成员授权属于平台权限管控场景，由 `ALIYUN::DataWorks::ProjectMember` 承载，见[配置 DataWorks 工作空间成员授权](knowledge://clouds/aliyun/products/dataworks/workspace-member-authorization.md)。
- 调度任务、数据集成任务、数据治理配置等超出本目录已覆盖 ROS 资源的范围；涉及具体 ROS 字段时先查目标资源 schema。
- 当前 `ALIYUN::DataWorks::Project` schema 摘录未包含引擎绑定字段；创建或绑定引擎时先查对应引擎资源与 DataWorks 产品文档，不要把引擎参数塞进 Project。

## ROS 资源入口

- 创建工作空间使用 `ALIYUN::DataWorks::Project`，用于承载开发、调度、权限与治理相关配置；详细判断见[《创建 DataWorks 工作空间》](knowledge://clouds/aliyun/products/dataworks/create-workspace.md)。
- 创建 DataWorks 通用资源组使用 `ALIYUN::DataWorks::ResourceGroup`，创建前需定稿付费模式、`PrePaid` 条件下的 CU 规格与默认网络绑定；详细判断见[《创建 DataWorks 通用资源组》](knowledge://clouds/aliyun/products/dataworks/create-resource-group.md)。
- 为已存在工作空间管理既有租户成员的工作空间角色使用 `ALIYUN::DataWorks::ProjectMember`，它不创建空间、RAM 用户或租户身份；详细判断见[《配置 DataWorks 工作空间成员授权》](knowledge://clouds/aliyun/products/dataworks/workspace-member-authorization.md)。
- 为 DataWorks 网络资源配置目的路由使用 `ALIYUN::DataWorks::Route`；详细判断见[《创建 DataWorks 网络路由》](knowledge://clouds/aliyun/products/dataworks/create-network-route.md)。
- 把已确认的资源组绑定到工作空间使用 `ALIYUN::DataWorks::ResourceGroupRelation`，它只表达绑定关系，不创建空间或资源组；详细判断见[《工作空间与资源组关联》](knowledge://clouds/aliyun/products/dataworks/workspace-resource-group-relation.md)。
