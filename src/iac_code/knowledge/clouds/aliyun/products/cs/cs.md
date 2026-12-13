# 容器服务 Kubernetes 版（ACK / CS）

容器服务 Kubernetes 版（ACK）用于创建和运维 Kubernetes 集群、节点池、集群组件、访问授权、Helm 应用与编排模板。托管集群控制面由阿里云维护，ECS 工作节点由节点池管理。

## 资源选型

| 业务目标 | ROS 类型 | 用途、依赖或选择条件 |
| --- | --- | --- |
| 新建托管版集群 | `ALIYUN::CS::ManagedKubernetesCluster` | 未指定形态时优先使用；输出 `ClusterId` 供下游引用，节点级配置交给节点池。见[创建集群](knowledge://clouds/aliyun/products/cs/cluster-creation.md)。 |
| 新建边缘托管版集群 | `ALIYUN::CS::ManagedEdgeKubernetesCluster` | 仅明确需要边缘托管形态时使用，否则优先标准托管版；`Name` 与 `Addons` 不可更新，初始组件建栈前定案。见[创建边缘托管版集群](knowledge://clouds/aliyun/products/cs/edge-cluster-creation.md)。 |
| 新建 Serverless 集群 | `ALIYUN::CS::ASKCluster` | 需要 ASK 形态且不管理 ECS 工作节点时使用；不搭配 `ALIYUN::CS::ClusterNodePool` 或节点池数据源。见[创建集群](knowledge://clouds/aliyun/products/cs/cluster-creation.md)。 |
| 用户明确指定通用集群类型 | `ALIYUN::CS::AnyCluster` | 仅在显式要求时使用；必填 `ClusterConfig` 承载形态与网络等配置。见[创建集群](knowledge://clouds/aliyun/products/cs/cluster-creation.md)。 |
| 管理集群工作节点 | `ALIYUN::CS::ClusterNodePool` | 为新建或既有集群声明独立节点池；必填 `ClusterId` 与 `ScalingGroup`，输出 `NodePoolId`。见[管理集群节点池](knowledge://clouds/aliyun/products/cs/node-pool-management.md)。 |
| 授予集群访问权限 | `ALIYUN::CS::GrantPermissions` | 为 RAM 用户或角色追加授权；只授权，不创建或修改集群，无 `Fn::GetAtt` 返回属性。见[查询集群、获取凭证与授权](knowledge://clouds/aliyun/products/cs/cluster-access-and-query.md)。 |
| 按条件定位既有集群 | `DATASOURCE::CS::KubernetesClusters` | 按名称、类型、形态等条件定位集群；返回 `ClusterIds` 与 `Clusters`。见[查询集群、获取凭证与授权](knowledge://clouds/aliyun/products/cs/cluster-access-and-query.md)。 |
| 读取既有集群详情 | `DATASOURCE::CS::KubernetesCluster` | 已知集群 ID 且需 `MasterUrl`、`State` 等运行详情时用，只读；刷新策略与返回属性见专题。见[查询集群、获取凭证与授权](knowledge://clouds/aliyun/products/cs/cluster-access-and-query.md)。 |
| 查询单个集群的节点池 | `DATASOURCE::CS::ClusterNodePools` | 必填 `ClusterId`，查询范围限单个集群；返回 `NodePoolIds` 与 `NodePools`，ASK 不适用。见[查询集群、获取凭证与授权](knowledge://clouds/aliyun/products/cs/cluster-access-and-query.md)。 |
| 获取集群访问凭证 | `DATASOURCE::CS::ClusterUserKubeconfig` | 必填 `ClusterId`；按内网/公网与有效期选择，返回的 `Config` 是敏感凭证。见[查询集群、获取凭证与授权](knowledge://clouds/aliyun/products/cs/cluster-access-and-query.md)。 |
| 查询集群内 Kubernetes 资源 | `DATASOURCE::CS::ClusterApplicationResources` | 读集群内指定 `Kind` 的对象（如 Service、ConfigMap）供下游或输出引用；`ClusterId` 必填不可更新，输出经 `Response`。见[查询集群内 Kubernetes 资源](knowledge://clouds/aliyun/products/cs/cluster-application-resources.md)。 |
| 部署容器应用到集群 | `ALIYUN::CS::ClusterApplication` | 把 Kubernetes YAML 字符串部署到 `ClusterId` 指定的集群；必填 `ClusterId` 与 `YamlContent`，`ClusterId` 与 `DefaultNamespace` 不可更新，删除边界随 `CreationMode` 变化。见[部署容器应用](knowledge://clouds/aliyun/products/cs/cluster-application.md)。 |
| 按 Chart 地址部署 Helm 应用 | `ALIYUN::CS::ApplicationDeployment` | 按 `ChartUrl` 部署 Helm 应用，`Namespace`/`Name`/`Type`（仅 `helm`）必填；全部属性不可更新须建栈前定案，输出仅 `TaskId`。见[部署 Helm 应用](knowledge://clouds/aliyun/products/cs/helm-application-deployment.md)。 |
| 部署 Helm 应用（需冲突策略/就绪等待） | `ALIYUN::CS::ClusterHelmApplication` | 按 `ChartUrl` 向既有集群部署 Helm 应用；必填 `ClusterId`/`ChartUrl`/`Name`，`IgnoreExisting` 定同名冲突策略（默认同名报错、不可更新），`WaitUntil` 等待就绪，默认 `RolePolicy` 绑定管理员角色。见[排查 Helm 应用部署故障](knowledge://clouds/aliyun/products/cs/helm-application-troubleshooting.md)与[官方 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-clusterhelmapplication)。 |
| 为既有集群安装组件 | `ALIYUN::CS::ClusterAddons` | 为既有或同栈新建集群补装组件，建群初始组件写在集群自身 `Addons`；必填 `ClusterId`（不可更新）与 `Addons`（可更新）；保留/覆盖策略互斥不可更新，删除边界与默认授权副作用见专题。见[安装集群组件](knowledge://clouds/aliyun/products/cs/cluster-addons.md)。 |
| 保存 Kubernetes 编排模板 | `ALIYUN::ACK::Template` | 管理容器服务编排模板资产；必填 `Template` 与 `TemplateName`，不是集群创建或应用部署资源。见[管理 Kubernetes 编排模板](knowledge://clouds/aliyun/products/cs/kubernetes-template.md)。 |

## 核心操作判断

- 复用与新建分开判断：已知集群、网络、安全组或密钥对 ID 用参数引用，不重复创建；只引用集群 ID 不加数据源。同栈新建网络按 VPC 产品资源声明，交换机须属于集群所在 VPC。
- 同栈依赖要闭合：`ClusterId` 直接引用本模板集群资源或其返回值时形成隐式依赖；未直接引用时用 `DependsOn` 指向本模板资源，模板外集群不能作为 `DependsOn` 目标。
- 集群与节点池能力分开：集群声明控制面、集群级网络与组件；节点规格、磁盘、数量与伸缩写入节点池。各集群类型 schema 独立（`AnyCluster` 配置在 `ClusterConfig` 内），不互相套用属性。
- 凭据最小暴露：密钥对、密码与 kubeconfig 经参数传入，不硬编码；敏感凭据仅在用户明确要求时写入输出。
- 字段核对、部分取值、冲突与临时失败重试见[字段核对与资料查询](knowledge://clouds/aliyun/products/cs/schema-lookup.md)。

## 官方入口

- [ACK 产品文档](https://help.aliyun.com/zh/ack/)
- [ManagedKubernetesCluster](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-managedkubernetescluster)
- [ManagedEdgeKubernetesCluster](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-managededgekubernetescluster)
- [ClusterNodePool](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-clusternodepool)
- [ASKCluster](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-askcluster)
- [AnyCluster](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-anycluster#concept-2493842)
- [GrantPermissions](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-grantpermissions)
- [KubernetesClusters 数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-cs-kubernetesclusters)
- [KubernetesCluster 数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-cs-kubernetescluster)
- [ClusterNodePools 数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-cs-clusternodepools#concept-c5298c7)
- [ClusterUserKubeconfig 数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-cs-clusteruserkubeconfig)
- [ClusterApplicationResources 数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-cs-clusterapplicationresources)
- [ClusterApplication](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-clusterapplication)
- [ApplicationDeployment](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-applicationdeployment)
- [ClusterAddons](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-clusteraddons)
- [ACK Template 与 ROS 资源元数据](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype)
