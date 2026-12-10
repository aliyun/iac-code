# 企业级分布式应用服务 EDAS

EDAS（Enterprise Distributed Application Service）是应用托管与微服务管理 PaaS 平台，支持 Spring Cloud、Dubbo 等微服务运行环境，覆盖应用开发、部署、监控与运维（[什么是 EDAS](https://help.aliyun.com/zh/edas/product-overview/what-is-edas)）。本页面向 ROS 原生模板的生成与离线校验，覆盖集群与计算、自定义地域查询、应用分组与泳道组织；离线校验通过不代表云端部署、权限或运行时状态已验证。

## 导航

- [产品导航](knowledge://clouds/aliyun/products/index.md)：产品归属不明时先查此页。
- [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)：ROS 函数、条件部署与依赖声明的通用写法。
- [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)：模板参数规范（Required、NoEcho、AssociationProperty 等）。

## 核心选型

- 新建集群用 `ALIYUN::EDAS::Cluster`；把已有 ECS 实例导入已有集群用 `ALIYUN::EDAS::ClusterMember`（不创建集群与实例）；只查询集群清单用 `DATASOURCE::EDAS::Clusters`。约束、输出与片段见[集群创建、查询与 ECS 导入](knowledge://clouds/aliyun/products/edas/cluster-and-members.md)。
- 只查询既有自定义地域（自定义命名空间）、按环境条件决定是否查询与回传结果，用 `DATASOURCE::EDAS::UserDefineRegions`；它只查询，不创建命名空间。见[自定义地域查询与环境选择](knowledge://clouds/aliyun/products/edas/userdefine-regions.md)。
- 在已有应用下建部署分组用 `ALIYUN::EDAS::DeployGroup`；把自定义命名空间下的已有应用组织进泳道组用 `ALIYUN::EDAS::SwimmingLaneGroup`；两者都不创建应用。见[部署分组与泳道组](knowledge://clouds/aliyun/products/edas/deploy-groups-and-swimlanes.md)。
- **专题速查**：[EDAS 产品能力与选型](knowledge://clouds/aliyun/products/edas/product-capabilities.md)、[创建 EDAS 集群](knowledge://clouds/aliyun/products/edas/cluster-creation.md)、[查询已有 EDAS 集群](knowledge://clouds/aliyun/products/edas/cluster-query.md)。

## 关键约束与资源关系

- `LogicalRegionId` 指自定义命名空间，格式 `物理地域:自定义命名空间标识`；必填性因资源而异：`Cluster` 中可选、`DATASOURCE::EDAS::Clusters` 中为过滤条件、`SwimmingLaneGroup` 中必填，不得跨资源套用口径。
- 自定义命名空间不由上述资源创建；命名空间清单用 `DATASOURCE::EDAS::UserDefineRegions` 查询（输出 `Ids`、`UserDefineRegions`），再供集群落位、泳道组或集群过滤使用。部署分组经 `AppId` 关联应用，离线摘要未给出其对命名空间或集群的直接引用字段，查询结果不直接填入部署分组属性。
- 集群标识区分单复数：`Cluster` 输出 `ClusterId`（单值），`Clusters` 数据源输出 `ClusterIds`（列表）；数据源返回的是查询时刻的清单，不等价于同模板新建的单个集群。取新建集群标识直接对集群资源用 `Fn::GetAtt`。
- 应用标识与集群标识不可混用：`DeployGroup.AppId`、`SwimmingLaneGroup.AppIds`/`EntryApp` 填应用 ID，不是 `ClusterId`/`ClusterIds`。
- 条件依赖：`Cluster.NetworkMode=2`（VPC）时 `VpcId` 必填，`NetworkMode=1`（经典网络）时不需要。
- 无引用关系但需要先后顺序（如先建集群再查询）时，用 `DependsOn` 显式声明；`Fn::GetAtt` 引用资源输出会形成隐式依赖。

## 操作决策

- 复用与同栈创建：集群、应用、命名空间已存在时经参数传 ID；同模板新建时经引用形成依赖；数据源查询只用于按条件过滤获取清单，过滤条件与刷新时序以官方文档核实。
- 只写用户要求、必填或条件必填的属性，不主动补可选默认值；用户明确指定的模式或规格即使等于默认值也显式写入。
- 字段查证顺序：本页与对应专题 → 目标资源官方文档或 ROS `GetResourceType` schema。摘要未覆盖的字段（嵌套结构、默认值、完整枚举）不得凭字段名或 API/SDK 参数推断，无法确认时明确标注未确认。各专题附对应官方资源定义链接。
- 查证受阻不等于字段不存在：`GetResourceType` 元数据临时不可用或文档检索网络失败，只说明该次查询未完成，不能据此判定资源类型、属性或 API 不受支持。短暂等待后重试同一查询一次；仍失败则保留“未确认”标注并给出官方资源定义入口，不推断必填性、枚举或默认值。
