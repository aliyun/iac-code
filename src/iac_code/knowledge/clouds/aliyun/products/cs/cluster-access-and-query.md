# 查询集群、获取凭证与授权

返回主参考：[容器服务 Kubernetes 版（ACK / CS）](knowledge://clouds/aliyun/products/cs/cs.md)。本页覆盖 `DATASOURCE::CS::KubernetesCluster`、`DATASOURCE::CS::KubernetesClusters`、`DATASOURCE::CS::ClusterNodePools`、`DATASOURCE::CS::ClusterUserKubeconfig` 与 `ALIYUN::CS::GrantPermissions`；集群与节点池创建见对应专题。

## 何时查询或授权

- 集群查询按场景选型：已知集群 ID 且只需把该 ID 传给下游资源或输出时，直接声明 String 参数并 `Ref`，不追加任何集群数据源；只掌握名称、类型、形态或规格等条件时用 `DATASOURCE::CS::KubernetesClusters` 列表查询定位；已知集群 ID 但下游资源或栈输出需要读取集群运行详情（访问地址、状态、版本、网络、网段等）时，用 `DATASOURCE::CS::KubernetesCluster` 单集群详情查询，见下文。下游资源或栈输出需要读取集群内指定类型资源（如 Service、ConfigMap、Namespace）的信息时，用 `DATASOURCE::CS::ClusterApplicationResources`，见[查询集群内 Kubernetes 资源](knowledge://clouds/aliyun/products/cs/cluster-application-resources.md)。
- 查询单个集群下的节点池用 `DATASOURCE::CS::ClusterNodePools`；需要集群访问凭证用 `DATASOURCE::CS::ClusterUserKubeconfig`；需要为 RAM 用户或角色授予集群权限用 `ALIYUN::CS::GrantPermissions`。三者职责不同，不能互相替代。
- 控制台需要选择既有 ACK 集群 ID 时，参数可使用 `AssociationProperty: ALIYUN::CS::Cluster::ClusterId`，联动筛选通过 `AssociationPropertyMetadata` 常见键如 `RegionId`、`ClusterState` 提供。仅在用户要求或确需控制台选择时写入；未给出的键与完整枚举以[官方取值表](https://help.aliyun.com/zh/ros/cs-resources)为准。

## 集群列表查询

`DATASOURCE::CS::KubernetesClusters`（[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-cs-kubernetesclusters)）：

- 常用筛选属性均为可选：`ClusterType` 常见取值如 `Kubernetes`、`ManagedKubernetes`、`Ask`、`ExternalKubernetes`；`ClusterSpec` 与 `Profile` 仅 `ClusterType` 为 `ManagedKubernetes` 时区分规格与形态；`Name` 为集群名过滤。查询 Serverless 集群时，`ClusterType` / `Profile` 取值取决于创建时指定的形态。
- 返回 `ClusterIds`（List）与 `Clusters`（List）；`ClusterIds` 可配合选择函数取出单个集群 ID。`Clusters` 元素常见含 `ClusterId`、`Name`、`RegionId`、`State`、`ClusterType`、`ClusterSpec`、`Profile`、`VpcId`、`VSwitchId` 等字段，完整结构以官方文档为准。
- 该数据源没有 `Names` 返回值；不要对官方未列出的属性使用 `Fn::GetAtt`，也不要凭惯例臆造其他数据源类型名。
- 按条件定位到集群后仍需读取单集群详情输出时，改用下文的单集群详情查询。

## 单集群详情查询

`DATASOURCE::CS::KubernetesCluster`（[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-cs-kubernetescluster)）按已知集群 ID 查询单个既有集群的运行详情，供下游资源或栈输出引用，例如读取 `MasterUrl`（集群访问地址）、`State`（运行状态）、`CurrentVersion`（当前版本）、`VpcId`、`VSwitchId`、`SecurityGroupId`、`SubnetCidr`（Pod 网络地址段）、`ExternalLoadbalancerId`（集群 Ingress SLB 实例）等，而不是只引用 ID。只读，不创建或修改集群。

- `ClusterId`（String，可选，允许更新）指定要查询的集群，可 `Ref` 调用方参数，也可引用同栈集群资源或其 `ClusterId`。官方文档未说明省略 `ClusterId` 时的查询行为，需要确定目标集群时显式传入，不推断为返回全部或任意集群。
- `RefreshOptions`（String，可选，允许更新）是资源栈更新时数据源的刷新策略，取 `Never`（默认值）：更新栈时从不刷新该数据源；`Always`：更新栈时始终刷新。需要跟踪集群变化（如升级后读取 `CurrentVersion`、伸缩后读取 `Size` 或 `State`）时选 `Always`；只读取建栈时即可确定的网络配置等静态详情时保持默认 `Never`。该策略只决定栈更新时是否重新查询，返回值仍是查询时刻的快照；选 `Never` 时不要把栈内旧查询值当作集群实时状态。
- `Fn::GetAtt` 只能使用官方列出的返回属性，常见如 `ClusterId`、`Name`、`State`、`CurrentVersion`、`InitVersion`、`NextVersion`、`MasterUrl`、`VpcId`、`VSwitchId`、`SecurityGroupId`、`SubnetCidr`、`ServiceCidr`、`ExternalLoadbalancerId`、`ResourceGroupId`、`ClusterType`、`ClusterSpec`、`Profile`、`Size`、`RegionId`、`ZoneId`、`DeletionProtection`、`Tags`、`Created`、`Updated`、`VSwitchIds`；完整列表与语义以官方文档为准，不按 API/SDK 返回字段臆造属性，也不要对本类型使用 `Clusters`、`ClusterIds`、`Config` 等未列出字段。导出网段时区分 `SubnetCidr`（Pod 网络地址段）与 `ServiceCidr`（Service 网段），按下游实际需要的网段选择输出属性，不要混用；两者语义与其余返回字段以官方文档为准。
- 输出引用最短片段（`ClusterDetail` 为该数据源的逻辑 ID，把访问地址与 Pod 网段写入栈输出；完整属性与可运行示例见官方文档）：

```json
"ClusterEndpoint": {"Value": {"Fn::GetAtt": ["ClusterDetail", "MasterUrl"]}},
"PodCidr": {"Value": {"Fn::GetAtt": ["ClusterDetail", "SubnetCidr"]}}
```

- 依赖闭合：`ClusterId` 直接引用同栈集群资源或其返回值时形成隐式依赖，查询发生在集群创建之后；未直接引用时用 `DependsOn` 指向本模板集群资源，模板外集群不能作为 `DependsOn` 目标，既有集群 ID 来自参数时不写 `DependsOn`。按环境或模式条件化查询时，本数据源与引用其返回属性的输出声明同一 `Condition`，见下文「条件化查询与边界」。
- 职责边界：集群访问凭证用 `DATASOURCE::CS::ClusterUserKubeconfig`，节点池用 `DATASOURCE::CS::ClusterNodePools`，本类型不返回 kubeconfig、节点池列表或集群内 Kubernetes 对象（后者用 `DATASOURCE::CS::ClusterApplicationResources`）；查询成功不代表集群健康或应用已部署。

## 节点池查询

`DATASOURCE::CS::ClusterNodePools`（[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-cs-clusternodepools#concept-c5298c7)）：

- 必填 `ClusterId`，可选 `RefreshOptions` 常见取值为 `Never`（默认不刷新）与 `Always`（栈更新时刷新）。查询范围限定在一个集群，不要臆造 `Ids`、`NameRegex` 或单数 `NodePoolId` 过滤字段。
- 返回 `NodePoolIds` 与 `NodePools`。单数 `NodePoolId` 是 `ALIYUN::CS::ClusterNodePool` 资源的返回属性；`NodePools` 元素内部字段需查官方数据源结构，不能按节点池资源属性或 API/SDK 参数推断。
- `ClusterId` 直接引用同栈集群资源或其返回值时形成隐式依赖；未直接引用时用 `DependsOn` 指向本模板集群资源。查询需覆盖同栈新建节点池时，同样在未直接引用节点池时显式依赖节点池。既有集群 ID 来自参数时不写 `DependsOn`。
- 该数据源适用于以节点池管理工作节点的 ACK 集群；ASK 不管理 ECS 工作节点，不适用。数据源只读，不能创建或修改节点池。

## 获取 kubeconfig

`DATASOURCE::CS::ClusterUserKubeconfig`（[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-cs-clusteruserkubeconfig)）：

- 必填 `ClusterId`；`PrivateIpAddress` 为 `false`（默认）时取公网连接 kubeconfig，为 `true` 时取内网连接 kubeconfig。选择公网凭证前确认 API Server 公网端点已开启；内网访问场景应取内网凭证。
- `TemporaryDurationMinutes` 常见范围为 15~4320 分钟；不指定时由系统确定有效期，实际过期时间以返回属性 `Expiration` 为准。返回属性为 `ClusterId`、`Config`、`Expiration`。
- `Config` 是敏感凭证，仅用户明确要求时写入输出并控制共享范围；不要写入日志或公开材料。查询成功也不代表集群健康或应用已部署。

## RAM 授权

`ALIYUN::CS::GrantPermissions`（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-grantpermissions)）：

- 必填 `Permissions`（List，官方摘要标注长度 0~20）与 `UserId`。列表项必填 `ClusterId`、`RoleName`、`RoleType`；常用 `RoleType` 为 `cluster`、`namespace`、`all-clusters`，`RoleName` 常见预置角色包括 `admin`、`ops`、`dev`、`restricted`，也可为自定义 ClusterRole 名称，完整可用值以官方 schema 为准。
- `RoleType` 为 `namespace` 时需要 `Namespace`；为 `all-clusters` 时列表项 `ClusterId` 传空字符串。可选字段 `IsCustom`、`IsRamRole`、`Namespace` 仅在用户要求或条件满足时写入。
- 权限列表可整体由 `Json` 参数传入；若列表项要引用本模板新建集群，则把该列表项内联在 `Properties.Permissions` 中，使 `Ref` 或 `Fn::GetAtt` 出现在模板正文。授权目标为既有集群时用参数引用，不重复创建集群。
- `UserId` 在官方中文页与 `GetResourceType` 摘要中的 RAM 用户/角色表述不一致；涉及 RAM 角色授权时结合 `IsRamRole` 并按目标 schema 确认，不猜测账号 ID。
- 显式授权与部署时的自动授权是两回事：`ALIYUN::CS::ClusterApplication`、`ALIYUN::CS::ClusterAddons` 与 `ALIYUN::CS::ClusterHelmApplication` 的默认 `RolePolicy` 会自动创建并绑定管理员角色，不需要该行为时显式设 `None`，见[部署容器应用](knowledge://clouds/aliyun/products/cs/cluster-application.md)、[安装集群组件](knowledge://clouds/aliyun/products/cs/cluster-addons.md)与[排查 Helm 应用部署故障](knowledge://clouds/aliyun/products/cs/helm-application-troubleshooting.md)。
- 本类型官方 `Fn::GetAtt` 返回值为「无」，需要输出时用 `Ref` 引用该资源本身，不要臆造 `PermissionId` 等属性。授权是否生效取决于 RAM 用户/角色存在性和执行账号权限，模板静态校验不能证明已授权。

## 条件化查询与边界

- 按环境或模式只执行部分查询时，可在数据源与输出上使用 ROS `Condition`；条件成立时 `ClusterId` 等必填属性仍须完整，条件不成立时不查询、不输出。条件定义与适用语法见[ROS Conditions](https://help.aliyun.com/zh/ros/user-guide/conditions)。
- 数据源查询发生在资源栈执行时；生成模板不代表已取得集群、节点池或凭证，也不预设数量、状态或具体 ID。网段冲突、实例可用性、权限、库存与部署结果需结合真实环境确认。

官方依据：[KubernetesCluster](https://help.aliyun.com/zh/ros/developer-reference/datasource-cs-kubernetescluster)、[ClusterUserKubeconfig](https://help.aliyun.com/zh/ros/developer-reference/datasource-cs-clusteruserkubeconfig)、[KubernetesClusters](https://help.aliyun.com/zh/ros/developer-reference/datasource-cs-kubernetesclusters)、[ClusterNodePools](https://help.aliyun.com/zh/ros/developer-reference/datasource-cs-clusternodepools#concept-c5298c7)、[GrantPermissions](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-grantpermissions)、[ClusterApplicationResources](https://help.aliyun.com/zh/ros/developer-reference/datasource-cs-clusterapplicationresources)、[AssociationProperty 取值表](https://help.aliyun.com/zh/ros/cs-resources)。
