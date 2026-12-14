# 创建集群：托管版、ASK 与通用类型选择

返回主参考：[容器服务 Kubernetes 版（ACK / CS）](knowledge://clouds/aliyun/products/cs/cs.md)。本页覆盖 `ALIYUN::CS::ManagedKubernetesCluster`、`ALIYUN::CS::ASKCluster` 与 `ALIYUN::CS::AnyCluster` 的选型、依赖与条件约束；节点池见[管理集群节点池](knowledge://clouds/aliyun/products/cs/node-pool-management.md)，查询与授权见[查询集群、获取凭证与授权](knowledge://clouds/aliyun/products/cs/cluster-access-and-query.md)。

## 何时采用

- 需要托管控制面并管理 ECS 工作节点时，优先用 `ALIYUN::CS::ManagedKubernetesCluster`；节点级规格、磁盘、数量与伸缩放在 `ALIYUN::CS::ClusterNodePool` 或托管集群内联 `NodePools`，不写回集群资源顶层。
- 采用 Serverless 形态且不管理 ECS 工作节点时，用 `ALIYUN::CS::ASKCluster`；不添加节点池，也不使用托管集群的节点认证、Pod 交换机与内联节点池约束。纳管既有线上集群或经栈更新改配置时，更新边界、删除保护与关联资源去留见[ASK 集群配置迁移与既有资源保护](knowledge://clouds/aliyun/products/cs/ask-migration-and-protection.md)。
- 只有用户明确要求通用集群类型时，才用 `ALIYUN::CS::AnyCluster`；配置集中在必填 `ClusterConfig`，内部字段按本类型官方 schema 核对。
- 用户明确需要 Kubernetes 边缘托管形态时，改用 `ALIYUN::CS::ManagedEdgeKubernetesCluster`，其 `Name`、`Addons` 约束与初始组件决策按边缘类型自身官方文档核对，见[创建边缘托管版集群](knowledge://clouds/aliyun/products/cs/edge-cluster-creation.md)；未指明形态时仍优先本页的托管版。

## 依赖与网络规划

- 托管集群 `Name` 必填，常见约束为 1~63 个字符；`VpcId` 与 `VSwitchIds` 要么同时指定以复用既有网络，要么同时留空由服务创建网络。只设置其中一个违反成对约束。交换机必须属于同一 VPC，通常覆盖不同可用区；自动创建网络的默认网段以官方文档为准。
- ASK `Name` 常见约束为 1~63 个字符且不得以短划线开头；复用网络时 `VpcId` 与 `VSwitchIds` 成对传入，`VSwitchIds` 常见长度为 1~3。省略两者自动建网时必须提供 `ZoneId`。
- ASK 官方属性摘要中只有 `Name` 标注必填，`ClusterSpec`、`VpcId`、`VSwitchIds`、`ZoneId`、`DeletionProtection`、`DeleteOptions` 等均为可选；可选不等于无约束，成对网络、自动建网的 `ZoneId` 属条件必填，官方 `VSwitchIds` 说明另标注“创建零节点的托管版集群时该字段必填”，按目标形态核对。调用方另行指定的属性照常显式写入，不因可选而省略。见[ASKCluster 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-askcluster)。
- 托管集群网络插件经 `Addons` 列表配置，列表项的 `Config` 是字符串，空配置写 `""`，不要写成对象。Flannel 常见写法为 `flannel`，需规划 `ContainerCidr`，该网段不得与 VPC 网段及 VPC 内既有集群网段冲突，创建后不可修改；`NodeCidrMask`（常见默认 25）仅对 Flannel 生效，决定每节点可分配 IP 数。
- 集群建成后需要在既有集群上安装或补装组件时，用 `ALIYUN::CS::ClusterAddons`，见[安装集群组件](knowledge://clouds/aliyun/products/cs/cluster-addons.md)，不为此改动或重建集群资源；集群创建期的 `Addons` 列表只承载建群时的初始组件配置。
- Terway 常见写法为 `terway-eniip`，必须提供 `PodVswitchIds`：每个节点交换机所在可用区至少一个独立 Pod 交换机，且不能与节点交换机相同；官方建议交换机网段掩码不大于 19，这是规划建议，不是校验白名单。
- `ServiceCidr` 是 Service 虚拟网段，不得与 VPC 网段和 Pod 网段冲突。安装 Terway 的集群必须使用高级安全组；`SecurityGroupId` 复用既有安全组，留空时才由 `IsEnterpriseSecurityGroup` 决定是否新建高级安全组。
- `SnatEntry` 只表示是否为 VPC 配置出公网 SNAT，`EndpointPublicAccess` 只控制 API Server 公网端点；两者分别按出站网络与访问入口判断，互不替代。ASK 官方属性表标注 `EndpointPublicAccess` 默认 `true`，即默认开启公网 API Server 访问；不需要公网入口时在建群前显式置 `false`，该属性不可更新，建群后不能经栈更新开启或关闭，变更路径见[ASK 配置迁移与资源保护](knowledge://clouds/aliyun/products/cs/ask-migration-and-protection.md)。托管集群的 `Name`、`VpcId`、`VSwitchIds`、`ClusterSpec` 与 Flannel 的 `ContainerCidr` 创建后不可更新，需在建栈前定案。

## 条件字段与易错边界

- `ClusterSpec` 常见取值为 `ack.pro.small`（ACK Pro）与 `ack.standard`（标准版）；ASK 官方属性表标注取值可为空，为空即创建标准托管集群。这两个常见取值不构成完整校验白名单，不据此追加调用方未要求的 `AllowedValues`。用户指定规格时即使等于服务默认值也显式写入。`EncryptionProviderKey` 仅专业版集群支持。
- ASK 的 `ServiceDiscoveryTypes` 常见取值为 `CoreDNS` 与 `PrivateZone`，官方摘要标注列表长度 1~2；选择 `PrivateZone` 前须启用 PrivateZone 服务，并用 `PrivateZone` 布尔属性控制开关。服务发现方式不可更新，须建栈前定案。`IpStack` 常见取值为 `ipv4` 与 `ipv6`。
- 仅在需要 Pod 服务账号关联 RAM 角色时声明 `RrsaConfig`，提供该 Map 时必须设置 `Enabled`。
- 托管集群节点认证 `KeyPair` 与 `LoginPassword` 二选一；密码须满足官方复杂度要求，凭据经参数传入，不硬编码。集群级 `Runtime` 是 Map，与节点池 `KubernetesConfig.Runtime` / `RuntimeVersion` 的层级和类型不同。
- `AnyCluster` 的 `ClusterConfig` 内部键常见示例包括 `cluster_type`、`vpcid`、`vswitch_ids`，这些是配置对象内部键而非 ROS 顶层属性。用户整体经 `Json` 参数传入时，`Properties` 只写 `ClusterConfig` 引用，不替调用方展开或补值。
- 常用返回是 `ClusterId`（供节点池、授权与数据源引用）与 `TaskId`。kubeconfig 类返回值（如 `DefaultUserKubeConfig` 与官方拼写为 `PrivateUserKubConfig` 的内网凭证）敏感，仅在用户明确要求时输出；完整返回列表以官方资源文档为准。ASK 官方资源页列出的返回属性为 `ClusterId`、`TaskId`、`APIServerSLBId`、`IngressSLBId`、`Nodes`、`ScalingGroupId`、`ScalingConfigurationId`、`ScalingRuleId`、`WorkerRamRoleName` 与上述两个 kubeconfig 属性；ASK 返回 `Nodes`、`ScalingGroupId` 不表示它能管理 ECS 工作节点或搭配节点池。
- 三个类型属不同 schema：ASK 官方属性表未列出 `ContainerCidr`、`PodVswitchIds`、`KeyPair`、`LoginPassword` 与内联 `NodePools`，不要从托管集群搬用；`AnyCluster` 也不要拆开 `ClusterConfig` 去套用专用类型字段。

官方依据：[ManagedKubernetesCluster](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-managedkubernetescluster)、[ASKCluster](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-askcluster)、[AnyCluster](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-anycluster#concept-2493842)、[ACK 产品文档](https://help.aliyun.com/zh/ack/)。
