# 新建 ACK 托管集群（ALIYUN::CS::ManagedKubernetesCluster）

返回主参考：[容器服务 Kubernetes 版（ACK / CS）](knowledge://clouds/aliyun/products/cs/cs.md)。

该资源创建 ACK 托管版集群：控制面由 ACK 托管运维，工作节点的计算、磁盘与数量由节点池承担。需要自管 ECS 工作节点、按节点池扩缩时选它；完全不管理节点时改用 [ASK / Serverless 集群](knowledge://clouds/aliyun/products/cs/ask-cluster.md)。本页只讲影响设计与排查的判断，字段全量定义以官方 schema 为准。

## 先定网络插件，再定网段

- 网络插件经 `Addons` 列表二选一：Flannel 写 `[{"Name":"flannel","Config":""}]`，Terway 写 `[{"Name":"terway-eniip","Config":""}]`。列表项 `Name` 必填，`Config` 是 JSON 字符串（空配置写 `""`，不要写成 JSON 对象），可选 `Disabled: true` 表示不安装该组件、`Version` 默认最新版本。
- 选 Flannel 就要规划 `ContainerCidr`（Pod 网段）：不得与 VPC 网段及 VPC 内既有集群网段冲突，创建成功后不能修改。`NodeCidrMask`（String，默认 25）仅对 Flannel 生效，决定每节点可分配 IP 数。
- 选 Terway 必须提供 `PodVswitchIds`：每个节点交换机所在可用区至少提供一个独立 Pod 交换机，Pod 交换机不能与节点交换机相同，官方建议选择网段掩码不大于 19 的交换机（建议而非硬性取值范围）。Pod IP 直接来自交换机网段，规划时预留足够地址；Terway 集群必须使用高级安全组。
- `ServiceCidr` 是 Service 虚拟网段，不得与 VPC 网段及 Pod 网段冲突；自动创建 VPC 时的默认网段以官方文档为准。
- 存储组件在 `csi-plugin`+`csi-provisioner` 与 `flexvolume` 之间选择；Ingress 组件 `nginx-ingress-controller` 可用 `Config` 配置，或以 `Disabled: true` 不安装。

## 网络归属：复用既有还是自动新建

- `Name`（1~63 字符，可含英文字母、汉字、数字、短划线）、`VpcId`、`VSwitchIds` 在官方属性表中标为必填且不可更新；同时官方约束允许 `VpcId` 与 `VSwitchIds` 同时留空以触发自动创建 VPC。
- 复用既有网络时两者必须同时传入，不得只设置其中一个；优先显式引用既有或新建的 VPC/交换机，只有需求明确允许自动新建网络时才同时留空。交换机须属于 `VpcId` 所指 VPC，通常覆盖不同可用区。

## 安全组与公网访问是两个独立决定

- `SecurityGroupId` 绑定既有安全组；留空时由 `IsEnterpriseSecurityGroup` 决定是否新建高级安全组，该开关仅在 `SecurityGroupId` 为空时生效，默认行为以官方 schema 为准。
- `SnatEntry`（是否为 VPC 配置出公网 SNAT）与 `EndpointPublicAccess`（API Server 公网端点，`false` 时仅创建私网 API Server）互不替代：VPC 已可出公网时 `SnatEntry` 按用户要求设 `false`，VPC 不能出公网又需要公网出站时设 `true`；是否需要公网端点另行判断。用户要求开启或关闭时显式写入。

## 规格、版本与节点认证

- `ClusterSpec` 取 `ack.pro.small`（ACK Pro）或 `ack.standard`（默认标准版），不可更新；用户指定 Pro 时显式写入。`EncryptionProviderKey`（KMS 密钥加密数据盘）仅 ACK Pro 支持。
- `KubernetesVersion` 可更新，可选版本随时间与地域变化，与运行时的兼容性需确认。`ProxyMode` 取 `iptables`（默认）或 `IPVS`。
- 节点认证 `KeyPair` 与 `LoginPassword` 二选一；密码 8~30 字符且须同时包含字母、数字和特殊字符，凭据经参数传入，不硬编码。
- 集群级 `Runtime` 是 Map，子字段为 `name`、`version`；节点池的 `KubernetesConfig.Runtime`/`RuntimeVersion` 是 String，层级与类型都不同，勿混淆。

## 内联节点池还是独立节点池

- 集群属性 `NodePools`（List）内联定义节点池，随集群一次性创建且不可更新；列表项含 `ScalingGroup`（Map，必填）、`KubernetesConfig`、`NodePoolInfo`。内联 `ScalingGroup.DesiredSize` 表示期望节点数，`SystemDiskSize` 同样必填（40~500 GiB）。
- 需要独立生命周期、更新节点数量或伸缩组配置时，改用独立的 [ALIYUN::CS::ClusterNodePool](knowledge://clouds/aliyun/products/cs/cluster-node-pool.md)（节点数写在顶层 `Count`）。两者属不同 schema，不得凭字段名混用层级。

## 日志、运维与其他能力（按需启用）

- 需要 Pod 服务账号关联 RAM 角色时声明 `RrsaConfig`，其 `Enabled` 在提供该 Map 时必填。
- 控制面日志：`ControlPlaneLogProject` 用既有 SLS Project 或留空由系统自动创建（官方命名形如 `k8s-log-{ClusterID}`）；`ControlPlaneLogComponents` 默认采集 apiserver、kcm、scheduler；`ControlPlaneLogTtl` 为保留天数。三者可更新，日志启用与保留受实际服务支持及授权约束。
- `DeletionProtection` 启用后集群不能被直接删除（可更新）；`TimeoutMins` 为创建超时，默认 60 分钟；`Tags` 最多 20 组；`ResourceGroupId` 可更新；`TimeZone` 为时区；`UserData` 不超过 16 KB，官方说明无需 Base64 编码。
- 其余字段（如 `AutoMode`、`MaintenanceWindow`、`DeleteOptions`、`IpStack`、`OsType`、`Platform`、`Taint`、`ZoneIds`）在任务需要时查官方 schema 后使用，不凭 API/SDK 参数推断 ROS 层级。

## 返回与下游引用

- 返回属性（`Fn::GetAtt`，大小写与拼写敏感）：`ClusterId`、`TaskId`、`DefaultUserKubeConfig`、`PrivateUserKubConfig`（官方返回值即此拼写，无 e）、`ScalingGroupId`、`ScalingRuleId`、`ScalingConfigurationId`、`Nodes`、`APIServerSLBId`、`IngressSLBId`、`WorkerRamRoleName`。
- 集群标识供节点池与数据源引用时用 `ClusterId`；输出访问凭证建议经 [DATASOURCE::CS::ClusterUserKubeconfig](knowledge://clouds/aliyun/products/cs/cluster-access.md) 控制内网/公网与有效期，来源按用户指定选择。kubeconfig 类返回值属敏感凭证，仅在明确要求时输出并控制共享范围。
- 节点池引用集群的最短局部结构（占位符）：

```yaml
Properties:
  ClusterId:
    Ref: <集群资源逻辑ID>
```

## 官方资料

- https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-managedkubernetescluster
- https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-cs-managedkubernetescluster
- 官方示例：https://github.com/aliyun/ros-templates/blob/master/resources/cs/managed-kubernetes-cluster-case2.yml
