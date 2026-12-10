# 企业级分布式应用服务 EDAS

企业级分布式应用服务 EDAS 是一站式应用托管与微服务管理 PaaS，覆盖应用部署、运行、监控和运维，支持 Spring Cloud、Dubbo 等微服务运行环境（[官方产品概述](https://help.aliyun.com/zh/edas/product-overview/what-is-edas)）。在阿里云 ROS 中编排 EDAS 时，先决定新建集群、复用已有集群还是只查询集群清单，再决定应用和部署分组是否同栈创建。

本页是产品入口，只保留选型、跨资源判断和导航。字段条件、默认值和版本差异放在同目录专题，并以官方资源文档为准；模板通过校验不代表云端资源存在、权限可用或应用部署成功。

## 核心选型

- `ALIYUN::EDAS::Cluster`：新建 EDAS 集群，可用 `Fn::GetAtt` 获取 `ClusterId`、`ClusterName`、`ClusterType`、`IaasProvider`。需要由当前栈管理集群生命周期，或后续应用需要明确的同栈集群 ID 时采用；后续要用 `ALIYUN::EDAS::Application` 创建 ECS 集群应用时，选择 `ClusterType=2`。详见[创建 EDAS 集群](knowledge://clouds/aliyun/products/edas/create-cluster.md)，完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-edas-cluster#concept-2454976)。
- `DATASOURCE::EDAS::Clusters`：查询存量 EDAS 集群清单，只读不创建，返回 `ClusterIds` 与 `Clusters`。适合按命名空间或资源组筛选集群，或把清单交给后续逻辑判断；它返回的是列表，不能替代同栈新建集群的单个 `ClusterId`。详见[查询 EDAS 集群清单](knowledge://clouds/aliyun/products/edas/lookup-clusters.md)，完整定义见[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-edas-clusters#concept-4537355)。
- `ALIYUN::EDAS::Application`：在 ECS 集群中创建应用，输出 `AppId` 与 `Port`。目标集群可来自同栈 `ALIYUN::EDAS::Cluster` 的 `ClusterId`，也可由调用方传入既有集群 ID；应用已存在时复用 `AppId`，不要为了创建分组重复建应用。详见[管理 EDAS 应用与部署分组](knowledge://clouds/aliyun/products/edas/manage-application-and-group.md)，完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-edas-application)。
- `ALIYUN::EDAS::DeployGroup`：在指定 `AppId` 的应用下创建部署分组，输出 `Id`、`AppId`、`GroupName`。它只创建分组，不创建应用或集群；应用分组能力适用于 ECS 环境，不要直接外推到 Kubernetes。详见[管理 EDAS 应用与部署分组](knowledge://clouds/aliyun/products/edas/manage-application-and-group.md)，完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-edas-deploygroup#concept-2454932)。

## 跨资源判断

- 同栈完整链路：`ALIYUN::EDAS::Cluster` 输出 `ClusterId`，传给 `ALIYUN::EDAS::Application`；应用输出 `AppId`，传给 `ALIYUN::EDAS::DeployGroup`。`ClusterId`、`AppId` 和部署分组 `Id` 分别标识集群、应用和分组，不能互换。
- 同栈创建时优先用资源输出建立引用；复用已有集群或应用时，由调用方提供对应 ID，并用 `String` 参数承载。
- 需要同栈新建集群的确定 ID 时，直接对该集群资源使用 `Fn::GetAtt` 获取 `ClusterId`。数据源返回的是过滤后的清单，不保证只包含目标集群，也不保证查询时序。
- 只有数据源查询必须晚于集群创建时，才对数据源声明 `DependsOn`；资源间没有引用或顺序要求时，不要为了排序追加依赖。

## 相关入口

- [产品导航](knowledge://clouds/aliyun/products/index.md)：产品归属不明时先查此页。
- [ROS 模板指南](knowledge://clouds/aliyun/products/ros/ros-template.md)：常用函数、条件部署和依赖声明。
- [模板参数指南](knowledge://clouds/aliyun/products/ros/template-parameters.md)：参数类型、`AssociationProperty`、`Label` 和分组。
