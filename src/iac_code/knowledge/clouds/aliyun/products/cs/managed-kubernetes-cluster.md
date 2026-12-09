# ALIYUN::CS::ManagedKubernetesCluster 字段明细

返回主参考：[容器服务 Kubernetes 版（ACK / CS）](knowledge://clouds/aliyun/products/cs/cs.md)。本页补充托管集群资源的字段约束与网络规划规则，通用生成约束、依赖规则与核对清单以主参考为准。以下属性路径均相对该资源的 `Properties`，`[]` 表示列表项。

## 必填属性

| 属性 | 类型 | 约束 |
| --- | --- | --- |
| `Name` | String | 1~63 字符，可含英文字母、汉字、数字、短划线（-）；不可更新 |
| `VpcId` | String | 与 `VSwitchIds` 必须同时指定或同时留空；同时留空时系统自动创建 VPC，默认网段以官方文档为准；不可更新 |
| `VSwitchIds` | List | 绑定 Worker 节点的交换机列表，须属于 `VpcId` 所指 VPC，通常覆盖不同可用区；不可更新 |

文档属性表将 `VpcId`/`VSwitchIds` 标为必填，同时约束允许两者同时留空以触发自动创建 VPC。使用既有 VPC 时两者必须同时传入，不得只设置其中一个；只有需求明确允许自动新建网络资源时才可同时留空，生成模板时优先显式引用既有或新建 VPC/交换机。

## 网络规划（按网络插件条件生效）

- `Addons`（List，可更新）：组件对象列表，每项含 `Name`（String，列表项内必填）、`Config`（String，JSON 字符串，空配置写 `""`，不要写成 JSON 对象）、可选 `Disabled`（Boolean，`true` 表示禁用该组件的默认安装）、可选 `Version`（String，默认最新版本）。网络插件二选一：
  - Flannel：`[{"Name":"flannel","Config":""}]`；此时用 `ContainerCidr` 指定 Pod 网段，不得与 VPC 网段及 VPC 内已有集群网段冲突，创建成功后不能修改；`NodeCidrMask`（String，默认 25）仅对 Flannel 生效，决定每节点可分配 IP 数。
  - Terway：`[{"Name":"terway-eniip","Config":""}]`；此时必须指定 `PodVswitchIds`（List）：每个节点交换机所在可用区至少提供一个独立 Pod 交换机，Pod 交换机不能与节点交换机相同；官方建议选择网段掩码不大于 19 的交换机（建议而非硬性取值范围）。Pod IP 直接来自交换机网段，规划时预留足够地址。
  - 存储组件在 `csi-plugin`+`csi-provisioner` 与 `flexvolume` 中选择；Ingress 组件 `nginx-ingress-controller` 可通过 `Config` 配置，或以 `Disabled: true` 不安装。
- `ServiceCidr`（String）：Service 虚拟网段，不得与 VPC 网段及 Pod 网段冲突；自动创建 VPC 时的默认网段以官方文档为准，交付前离线核对与既有网络无冲突。
- `SecurityGroupId`（String）：绑定既有安全组。留空时由 `IsEnterpriseSecurityGroup`（Boolean）决定是否新建高级安全组，该开关仅在 `SecurityGroupId` 为空时生效，默认行为以目标官方 schema 为准。安装 Terway 的集群必须使用高级安全组。
- `SnatEntry`（Boolean）：既有 VPC 已可出公网时按用户要求设 false；VPC 不能出公网且需要公网出站时设 true 由集群配置 SNAT。与 `EndpointPublicAccess`（Boolean，API Server 公网端点，false 时仅创建私网 API Server）分别判断，互不替代；用户要求开启/关闭时显式写入，默认行为以目标官方 schema 为准。

## 常用可选属性（仅在用户要求或条件满足时写入）

| 属性 | 类型 | 说明与约束 |
| --- | --- | --- |
| `ClusterSpec` | String | `ack.pro.small`（ACK Pro）/ `ack.standard`（默认）；不可更新 |
| `KubernetesVersion` | String | 可更新；可选版本随时间、地域变化，与运行时兼容性需确认，使用前查目标 schema 或官方版本说明 |
| `KeyPair` / `LoginPassword` | String | 节点认证二选一；密码 8~30 字符，须同时包含字母、数字和特殊字符三项；凭据经参数传入，不硬编码 |
| `DeletionProtection` | Boolean | 集群删除保护，启用后集群不能被直接删除；可更新，默认行为以目标官方 schema 为准 |
| `RrsaConfig` | Map | `RrsaConfig.Enabled`（Boolean，提供该 Map 时必填）开启服务账号 RAM 角色（RRSA），用于 Pod 服务账号关联 RAM 角色；仅在需要 RRSA 时声明 |
| `ControlPlaneLogProject` | String | 控制面日志所用 SLS Project；用既有 Project 或留空由系统自动创建（官方命名形如 `k8s-log-{ClusterID}`）；可更新 |
| `ControlPlaneLogComponents` | List | 采集的控制面组件列表，默认 apiserver、kcm、scheduler；可更新 |
| `ControlPlaneLogTtl` | Number | 日志保留天数，可更新；日志启用与保留受实际服务支持及授权约束 |
| `ProxyMode` | String | kube-proxy 模式：`iptables`（默认）/ `ipvs` |
| `Runtime` | Map | 集群级容器运行时，ROS 子字段为 `Name`（必填）和 `Version`（可选）。与节点池 `KubernetesConfig.Runtime`/`RuntimeVersion`（String）层级与类型不同，勿混淆 |
| `ResourceGroupId` | String | 资源组，可更新 |
| `Tags` | List | 最多 20 组标签，可更新 |
| `TimeoutMins` | Number | 集群创建超时，默认 60 分钟 |
| `TimeZone` / `UserData` | String | 时区；实例自定义数据不超过 16 KB，官方文档说明无需 Base64 编码 |
| `NodePools` | List | 集群内联节点池定义，不可更新；列表项含 `ScalingGroup`（Map，必填）、`KubernetesConfig`、`NodePoolInfo`。内联 `ScalingGroup.DesiredSize`（Integer）表示期望节点数，`SystemDiskSize` 同样必填（40~500 GiB）；与独立节点池资源的顶层 `Count` 属不同 schema。需要独立管理节点池生命周期时改用 `ALIYUN::CS::ClusterNodePool` 资源 |
| `EncryptionProviderKey` | String | KMS 密钥加密数据盘，仅 ACK Pro 支持 |

其余未列字段（如 `AutoMode`、`MaintenanceWindow`、`DeleteOptions`、`IpStack`、`OsType`、`Platform`、`Taint`、`ZoneIds` 等）在任务需要时查询官方 schema 后使用，不凭 API/SDK 参数推断。

## 返回属性（Fn::GetAtt）

`ClusterId`、`TaskId`、`DefaultUserKubeConfig`、`PrivateUserKubConfig`（官方返回值列表即此拼写，取用前以目标 schema 核实）、`ScalingGroupId`、`ScalingRuleId`、`ScalingConfigurationId`、`Nodes`、`APIServerSLBId`、`IngressSLBId`、`WorkerRamRoleName`。属性名大小写敏感（如 `DefaultUserKubeConfig`）。

集群标识供节点池与数据源引用时使用 `ClusterId`；输出集群访问凭证时建议使用 `DATASOURCE::CS::ClusterUserKubeconfig` 数据源，以便控制内网/公网凭据与有效期，凭证输出来源按用户指定选择。最短依赖结构（占位符）：

```json
{
  "<节点池逻辑ID>": {
    "Type": "ALIYUN::CS::ClusterNodePool",
    "Properties": {
      "ClusterId": {"Ref": "<集群资源逻辑ID>"},
      "ScalingGroup": {
        "SystemDiskSize": {"Ref": "<系统盘大小 Number 参数>"},
        "VSwitchIds": [{"Ref": "<交换机 ID String 参数>"}]
      }
    }
  }
}
```

## 官方来源

- https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-managedkubernetescluster
- https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-cs-managedkubernetescluster
- [ROS CDK CS（版本 1.15.0，`Runtime` 序列化为 `Name` 和 `Version`）](https://www.npmjs.com/package/@alicloud/ros-cdk-cs/v/1.15.0)
- https://github.com/aliyun/ros-templates/blob/master/resources/cs/managed-kubernetes-cluster-case2.yml
