# 创建托管版 ACK 集群

返回[容器服务 Kubernetes 版（ACK / CS）主参考](knowledge://clouds/aliyun/products/cs/cs.md)。本页说明 `ALIYUN::CS::ManagedKubernetesCluster` 的采用条件、依赖与会影响设计或排查结论的字段；完整属性、枚举与嵌套结构按[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-managedkubernetescluster)核对，不要按 API 或 SDK 参数推断 ROS 层级。

## 何时采用

需要 ACK 托管控制面并以 ECS 节点运行工作负载时，优先使用 `ALIYUN::CS::ManagedKubernetesCluster`。需要 Serverless 形态时改用 `ALIYUN::CS::ASKCluster`；用户明确要求通用类型时改用 `ALIYUN::CS::AnyCluster`。节点计算、磁盘与数量交给 `ALIYUN::CS::ClusterNodePool`；只有节点池随集群一次性创建且不需要独立更新时，才考虑本资源的内联 `NodePools`。

## 网络与依赖判断

- `Name` 必填，官方约束为 1~63 个字符，可含英文字母、汉字、数字和短划线。
- 复用既有网络时 `VpcId` 与 `VSwitchIds` 必须同时指定，只设置其中一个会破坏成对约束；官方 schema 允许两者同时留空以自动创建 VPC，此时默认网段仍需与既有网络规划核对。`VSwitchIds` 须属于同一 VPC，通常覆盖不同可用区。
- 网络插件通过 `Addons` 列表声明，列表项内使用 `Name` 与 `Config`；`Config` 是 JSON 字符串，空配置写 `""`，不要写成对象。
  - Flannel 常见写法为 `flannel`，并要求规划 `ContainerCidr`：Pod 网段不得与 VPC 网段或 VPC 内既有集群网段冲突，创建后不能修改；`NodeCidrMask` 仅影响 Flannel 的每节点 IP 分配。
  - Terway 常见写法为 `terway-eniip`，并要求 `PodVswitchIds`：每个节点交换机所在可用区至少要有一个独立 Pod 交换机，Pod 交换机不能与节点交换机相同；官方建议交换机网段掩码不大于 19。安装 Terway 的集群必须使用高级安全组。
- `ServiceCidr` 是 Service 虚拟网段，不得与 VPC 网段及 Pod 网段冲突；自动创建 VPC 时的默认网段以官方文档为准。
- `SecurityGroupId` 绑定既有安全组；留空时才由 `IsEnterpriseSecurityGroup` 决定是否新建高级安全组，两个条件不能互相替代。
- `SnatEntry` 解决 VPC 出公网 SNAT，`EndpointPublicAccess` 控制 API Server 公网端点。二者独立判断：VPC 已可出公网且无需集群代建 SNAT 时可关闭前者；是否开放 API Server 公网访问取决于后者。选择公网 kubeconfig 前确认公网端点已开启。

## 会改变配置的条件

- `ClusterSpec` 常见示例为 `ack.pro.small`（ACK Pro）与 `ack.standard`（标准版），创建后不可更新；用户指定规格时即使等于服务默认值也显式写入。
- `KubernetesVersion` 可更新，可选版本随时间与地域变化；节点池 `KubernetesConfig.Runtime` 与 `RuntimeVersion` 必须与集群版本兼容。本资源集群级 `Runtime` 是 Map（子字段 `name`、`version`），与节点池的字符串字段层级不同，不要混淆。
- 节点认证在 `KeyPair` 与 `LoginPassword` 中二选一；密码须满足官方长度与字符组合要求（常见约束为 8~30 位且包含字母、数字和特殊字符），凭据经参数传入，不硬编码。
- `RrsaConfig` 仅在需要 Pod 服务账号关联 RAM 角色时声明；提供该 Map 时其 `Enabled` 必填。
- `EncryptionProviderKey` 使用 KMS 密钥加密数据盘，仅适用于 Pro 集群。
- 控制面日志、kube-proxy 模式、资源组、标签、超时时间等字段只在需求或条件满足时写入；取值与可更新性按官方 schema 核对。

## 返回值与排查边界

`Fn::GetAtt` 常用返回包括 `ClusterId`、`TaskId`、`DefaultUserKubeConfig`、`PrivateUserKubConfig`、`ScalingGroupId`、`ScalingRuleId`、`ScalingConfigurationId`、`Nodes`、`APIServerSLBId`、`IngressSLBId`、`WorkerRamRoleName`。后续节点池或数据源依赖使用 `ClusterId`；`TaskId` 是创建任务标识。`PrivateUserKubConfig` 为官方拼写，取用前仍以目标 schema 核实。凭证类返回值敏感，通常改用 `DATASOURCE::CS::ClusterUserKubeconfig` 控制来源与有效期。

常见排错入口：集群创建失败先核对 VPC/交换机归属、网段冲突、Terway Pod 交换机覆盖、安全组类型、规格库存与账号权限；应用运行异常时区分集群创建结果与工作负载部署结果，模板静态校验不能证明后两者。

## 官方来源

- https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-managedkubernetescluster
- https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-cs-managedkubernetescluster
- https://github.com/aliyun/ros-templates/blob/master/resources/cs/managed-kubernetes-cluster-case2.yml
