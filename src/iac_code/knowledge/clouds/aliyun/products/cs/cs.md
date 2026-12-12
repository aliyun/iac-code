# 容器服务 Kubernetes 版（ACK / CS）

容器服务 Kubernetes 版（ACK）用于创建和运维 Kubernetes 集群、节点池、集群组件安装、集群访问授权、Helm 应用部署与容器应用编排模板。托管集群的控制面由阿里云维护，ECS 工作节点由节点池管理；ASK（Serverless）形态不管理 ECS 工作节点。ROS 模板只是资源声明，不代表云端资源、凭证、权限、库存或应用部署结果已经验证。产品能力见 [ACK 产品文档](https://help.aliyun.com/zh/ack/)。

## 资源选型

| 业务目标 | ROS 类型 | 用途、依赖或选择条件 |
| --- | --- | --- |
| 新建托管版集群 | `ALIYUN::CS::ManagedKubernetesCluster` | 未指定通用类型时优先使用；输出 `ClusterId` 供节点池、授权与数据源引用，节点级配置交给节点池。见[创建集群](knowledge://clouds/aliyun/products/cs/cluster-creation.md)。 |
| 新建 Serverless 集群 | `ALIYUN::CS::ASKCluster` | 需要 ASK 形态且不管理 ECS 工作节点时使用；不搭配 `ALIYUN::CS::ClusterNodePool`，也不用节点池数据源充当节点来源。见[创建集群](knowledge://clouds/aliyun/products/cs/cluster-creation.md)。 |
| 用户明确指定通用集群类型 | `ALIYUN::CS::AnyCluster` | 仅在用户显式要求时使用；必填 `ClusterConfig` 承载集群形态与网络等配置。见[创建集群](knowledge://clouds/aliyun/products/cs/cluster-creation.md)。 |
| 管理集群工作节点 | `ALIYUN::CS::ClusterNodePool` | 为新建或既有集群声明独立节点池；必填 `ClusterId` 与 `ScalingGroup`，输出 `NodePoolId`。见[管理集群节点池](knowledge://clouds/aliyun/products/cs/node-pool-management.md)。 |
| 授予集群访问权限 | `ALIYUN::CS::GrantPermissions` | 为 RAM 用户或角色追加授权；只授权，不创建或修改集群，本类型无 `Fn::GetAtt` 返回属性。见[查询集群、获取凭证与授权](knowledge://clouds/aliyun/products/cs/cluster-access-and-query.md)。 |
| 按条件定位既有集群 | `DATASOURCE::CS::KubernetesClusters` | 只掌握名称、类型、形态或规格等筛选条件时先查询；返回 `ClusterIds` 与 `Clusters`。只引用已知 ID 时直接参数 `Ref`，不加数据源。见[查询集群、获取凭证与授权](knowledge://clouds/aliyun/products/cs/cluster-access-and-query.md)。 |
| 读取既有集群详情 | `DATASOURCE::CS::KubernetesCluster` | 已知集群 ID 但下游资源或栈输出需要 `MasterUrl`、`State`、`CurrentVersion`、`VpcId`、`SubnetCidr` 等详情时使用；`ClusterId`、`RefreshOptions` 可选且允许更新，刷新取 `Never`（默认）或 `Always`，`Fn::GetAtt` 仅限官方返回属性。见[查询集群、获取凭证与授权](knowledge://clouds/aliyun/products/cs/cluster-access-and-query.md)。 |
| 查询单个集群的节点池 | `DATASOURCE::CS::ClusterNodePools` | 必填 `ClusterId`，查询范围限单个集群；返回 `NodePoolIds` 与 `NodePools`，ASK 不适用。见[查询集群、获取凭证与授权](knowledge://clouds/aliyun/products/cs/cluster-access-and-query.md)。 |
| 获取集群访问凭证 | `DATASOURCE::CS::ClusterUserKubeconfig` | 必填 `ClusterId`；按内网/公网与有效期选择，返回的 `Config` 是敏感凭证。见[查询集群、获取凭证与授权](knowledge://clouds/aliyun/products/cs/cluster-access-and-query.md)。 |
| 部署容器应用到集群 | `ALIYUN::CS::ClusterApplication` | 把 Kubernetes YAML 字符串部署到 `ClusterId` 指定的集群（同栈新建资源引用或参数传入既有 ID）；必填 `ClusterId` 与 `YamlContent`，`ClusterId` 与 `DefaultNamespace` 不可更新，删除边界随 `CreationMode` 变化；只保存模板资产用 `ALIYUN::ACK::Template`，安装集群组件用 `ALIYUN::CS::ClusterAddons`。见[部署容器应用](knowledge://clouds/aliyun/products/cs/cluster-application.md)。 |
| 按 Chart 地址部署 Helm 应用 | `ALIYUN::CS::ApplicationDeployment` | 已有目标集群（同栈引用或参数传入既有 ID）时按 `ChartUrl` 把 Helm 应用部署到指定命名空间与应用名；官方属性表所列属性均不允许更新，须建栈前定案；`Fn::GetAtt` 返回 `TaskId`。部署 YAML 清单用 `ALIYUN::CS::ClusterApplication`，安装集群组件用 `ALIYUN::CS::ClusterAddons`。见[部署 Helm 应用](knowledge://clouds/aliyun/products/cs/helm-application-deployment.md)。 |
| 为既有集群安装组件 | `ALIYUN::CS::ClusterAddons` | 为同栈新建或参数传入的既有集群安装组件；必填 `ClusterId`（不可更新）与 `Addons`（可更新）。保留已装组件用 `InstalledIgnore=true`，覆盖已装配置用 `OverrideExisting=true`，两者互斥；删除仅卸载创建阶段安装的组件，默认 `RolePolicy` 自动创建并绑定管理员角色。见[安装集群组件](knowledge://clouds/aliyun/products/cs/cluster-addons.md)。 |
| 保存 Kubernetes 编排模板 | `ALIYUN::ACK::Template` | 管理容器服务编排模板资产；必填 `Template` 与 `TemplateName`，不是集群创建或应用部署资源。见[管理 Kubernetes 编排模板](knowledge://clouds/aliyun/products/cs/kubernetes-template.md)。 |

## 核心操作判断

- 复用与新建分开判断：已知集群、VPC、交换机、安全组或密钥对 ID 时用参数引用，不重复创建；只引用集群 ID 时不加数据源，按名称、类型等条件定位用列表查询，需要集群详情输出用单集群详情查询。同栈新建 VPC 或交换机时按 VPC 产品资源声明，集群与节点池引用的交换机必须属于同一 VPC。
- 同栈依赖要闭合：节点池、授权、kubeconfig、节点池与单集群详情数据源的 `ClusterId` 直接引用本模板集群资源或其 `ClusterId` 时形成隐式依赖；未直接引用时用 `DependsOn` 指向本模板资源。模板外集群不能作为 `DependsOn` 目标。
- 集群能力与节点池能力分开：托管集群声明控制面、集群级网络与组件；节点规格、磁盘、数量与伸缩写入节点池。ASK 不管理 ECS 节点，`AnyCluster` 的配置位于 `ClusterConfig` 内，三者不能互相套用属性。
- 凭据最小暴露：密钥对、密码与 kubeconfig 经参数传入，不硬编码；kubeconfig 写入 `Outputs` 会随资源栈输出暴露，仅在用户明确要求时输出。
- 字段以目标类型官方 schema 为准；本参考未覆盖或官方样例只给出部分取值的内容按常见示例处理，不写成完整枚举或校验白名单。资料冲突与查询入口见[字段核对与资料查询](knowledge://clouds/aliyun/products/cs/schema-lookup.md)。

## 官方入口

- [ACK 产品文档](https://help.aliyun.com/zh/ack/)
- [ManagedKubernetesCluster](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-managedkubernetescluster)
- [ClusterNodePool](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-clusternodepool)
- [ASKCluster](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-askcluster)
- [AnyCluster](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-anycluster#concept-2493842)
- [GrantPermissions](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-grantpermissions)
- [KubernetesClusters 数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-cs-kubernetesclusters)
- [KubernetesCluster 数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-cs-kubernetescluster)
- [ClusterNodePools 数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-cs-clusternodepools#concept-c5298c7)
- [ClusterUserKubeconfig 数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-cs-clusteruserkubeconfig)
- [ClusterApplication](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-clusterapplication)
- [ApplicationDeployment](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-applicationdeployment)
- [ClusterAddons](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-clusteraddons)
- [ACK Template 与 ROS 资源元数据](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype)
