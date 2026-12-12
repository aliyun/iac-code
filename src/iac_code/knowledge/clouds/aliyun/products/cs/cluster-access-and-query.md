# 查询集群、获取凭证与授权

返回主参考：[容器服务 Kubernetes 版（ACK / CS）](knowledge://clouds/aliyun/products/cs/cs.md)。本页覆盖 `DATASOURCE::CS::ClusterUserKubeconfig`、`DATASOURCE::CS::KubernetesClusters`、`DATASOURCE::CS::ClusterNodePools` 与 `ALIYUN::CS::GrantPermissions`；集群与节点池创建见对应专题。

## 何时查询或授权

- 已知集群 ID 并由调用方传入时，直接声明 String 参数并 `Ref`，不要为同一个 ID 再添加 `DATASOURCE::CS::KubernetesClusters`；只有按名称、类型、形态或规格等条件定位集群时才使用该数据源。
- 查询单个集群下的节点池用 `DATASOURCE::CS::ClusterNodePools`；需要集群访问凭证用 `DATASOURCE::CS::ClusterUserKubeconfig`；需要为 RAM 用户或角色授予集群权限用 `ALIYUN::CS::GrantPermissions`。三者职责不同，不能互相替代。
- 控制台需要选择既有 ACK 集群 ID 时，参数可使用 `AssociationProperty: ALIYUN::CS::Cluster::ClusterId`，联动筛选通过 `AssociationPropertyMetadata` 常见键如 `RegionId`、`ClusterState` 提供。仅在用户要求或确需控制台选择时写入；未给出的键与完整枚举以[官方取值表](https://help.aliyun.com/zh/ros/cs-resources)为准。

## 集群列表查询

`DATASOURCE::CS::KubernetesClusters`（[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-cs-kubernetesclusters)）：

- 常用筛选属性均为可选：`ClusterType` 常见取值如 `Kubernetes`、`ManagedKubernetes`、`Ask`、`ExternalKubernetes`；`ClusterSpec` 与 `Profile` 仅 `ClusterType` 为 `ManagedKubernetes` 时区分规格与形态；`Name` 为集群名过滤。查询 Serverless 集群时，`ClusterType` / `Profile` 取值取决于创建时指定的形态。
- 返回 `ClusterIds`（List）与 `Clusters`（List）；`ClusterIds` 可配合选择函数取出单个集群 ID。`Clusters` 元素常见含 `ClusterId`、`Name`、`RegionId`、`State`、`ClusterType`、`ClusterSpec`、`Profile`、`VpcId`、`VSwitchId` 等字段，完整结构以官方文档为准。
- 该数据源没有 `Names` 返回值；不要对官方未列出的属性使用 `Fn::GetAtt`，也不要凭惯例臆造其他数据源类型名。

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
- 显式授权与部署时的自动授权是两回事：`ALIYUN::CS::ClusterApplication` 与 `ALIYUN::CS::ClusterAddons` 的默认 `RolePolicy` 会自动创建并绑定管理员角色，不需要该行为时显式设 `None`，见[部署容器应用](knowledge://clouds/aliyun/products/cs/cluster-application.md)与[安装集群组件](knowledge://clouds/aliyun/products/cs/cluster-addons.md)。
- 本类型官方 `Fn::GetAtt` 返回值为「无」，需要输出时用 `Ref` 引用该资源本身，不要臆造 `PermissionId` 等属性。授权是否生效取决于 RAM 用户/角色存在性和执行账号权限，模板静态校验不能证明已授权。

## 条件化查询与边界

- 按环境或模式只执行部分查询时，可在数据源与输出上使用 ROS `Condition`；条件成立时 `ClusterId` 等必填属性仍须完整，条件不成立时不查询、不输出。条件定义与适用语法见[ROS Conditions](https://help.aliyun.com/zh/ros/user-guide/conditions)。
- 数据源查询发生在资源栈执行时；生成模板不代表已取得集群、节点池或凭证，也不预设数量、状态或具体 ID。网段冲突、实例可用性、权限、库存与部署结果需结合真实环境确认。

官方依据：[ClusterUserKubeconfig](https://help.aliyun.com/zh/ros/developer-reference/datasource-cs-clusteruserkubeconfig)、[KubernetesClusters](https://help.aliyun.com/zh/ros/developer-reference/datasource-cs-kubernetesclusters)、[ClusterNodePools](https://help.aliyun.com/zh/ros/developer-reference/datasource-cs-clusternodepools#concept-c5298c7)、[GrantPermissions](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-grantpermissions)、[AssociationProperty 取值表](https://help.aliyun.com/zh/ros/cs-resources)。
