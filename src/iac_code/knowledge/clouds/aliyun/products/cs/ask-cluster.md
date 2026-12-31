# 创建 ASK Serverless 集群

返回主入口：[容器服务 Kubernetes 版（CS / ACK）](knowledge://clouds/aliyun/products/cs/cs.md)。

## 何时采用

- 业务以容器运行、不希望自行管理节点计算时，声明 `ALIYUN::CS::ASKCluster` 创建 ACK Serverless（ASK）集群：无需购买和管理 ECS 节点，官方属性中也没有节点规格、磁盘或扩缩配置字段。
- 需要节点级规格、磁盘、登录方式与扩缩控制时，改用托管集群加节点池：见[托管集群与节点池配置](knowledge://clouds/aliyun/products/cs/managed-cluster-nodepool.md)。
- 只需获取既有集群的节点池信息时用只读数据源，不要为查询而新建集群：见[查询既有集群的节点池](knowledge://clouds/aliyun/products/cs/nodepool-query.md)。

以下约束依据 [ASKCluster 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-askcluster)；属性路径相对资源 `Properties`。

## 网络：复用已有 VPC 还是由系统创建

- 复用已有网络：`VpcId` 与 `VSwitchIds` 引用既有 VPC 与交换机参数，一并显式提供；官方描述含成对指定的 Note（摘录不完整），完整条件以官方资源定义为准。
- `VSwitchIds` 为交换机 ID 列表，schema 约束长度 1–3；单个交换机也写成列表，由参数承载列表时可用 Json 类型参数整体 `Ref`。
- 由系统创建网络：未指定 `VpcId` 和 `VSwitchIds` 时，必须指定 `ZoneId`，系统在该可用区自动创建 VPC 网络资源；`VSwitchIds` 留空时系统自动创建交换机。
- `ServiceCidr` 为 Service 网段，可选范围 10.0.0.0/16–24、172.16–31.0.0/16–24、192.168.0.0/16–24；不能与 VPC 网段、容器网段及 VPC 内已有 Kubernetes 集群使用的网段冲突，创建成功后不能修改，部署前必须排除网段冲突。
- `IpStack`：`ipv4`（单栈，默认）或 `ipv6`（双栈），按业务地址族需求选择。

## 公网访问与出站能力

- `EndpointPublicAccess` 控制 API Server 公网端点，默认 `true`：决定能否从公网访问控制面。
- `SnatEntry` 控制是否为网络配置 SNAT。集群需要公网出口且没有现成出口时，设为 `true`，由服务创建 NAT 网关并配置 SNAT 规则。复用已有公网出口或无需公网出站时，设为 `false`，避免创建新的 NAT 网关和 SNAT 规则。公开资源文档标注默认值为 `true`，ROS `GetResourceType` 返回的结构化 `Default` 为 `false`。创建时显式设置，并在目标地域验证所选出站路径。
- 两者分别判断：开放 API Server 公网端点不等于解决集群出公网；不启用自动 SNAT 时，确认既有网络已提供所需出站能力。此判断同样适用于托管集群（见[托管集群与节点池配置](knowledge://clouds/aliyun/products/cs/managed-cluster-nodepool.md)）。

## 名称、服务发现与按需能力

- `Name`（String，必填）：长度 1–63 个字符，由数字、汉字、英文字符或短划线（-）组成，不能以短划线开头。
- 创建前按要求显式选择 `ClusterSpec`。公开资源文档将 `ack.standard` 标为默认值，ROS `GetResourceType` 将 `ack.pro.small` 标为默认值，省略时的实际开通规格须在目标地域确认。取值含义见产品入口「核心选型」。
- `ServiceDiscoveryTypes`（List，schema 约束长度 1–2）：`CoreDNS` 使用 Kubernetes 原生服务发现组件，需在集群部署一组容器做 DNS 解析（官方默认两个 0.25 Core、512 MiB 规格的 ECI 实例）；`PrivateZone` 使用阿里云 PrivateZone 提供服务发现，需开启 PrivateZone 服务（默认不开启）。
- `PrivateZone`（Boolean）：是否开启 PrivateZone 服务，按需启用。
- `DeletionProtection`（Boolean，默认 `false`）：开启后集群无法通过控制台或 API 删除，生产集群按防误删需求启用。
- `EncryptionProviderKey`：KMS 托管密钥 ID，用于数据盘加密；适用集群版本的说明在官方摘录中不完整，使用前按官方定义确认适用条件。
- 其余可选能力（`KubernetesVersion`、`Addons`、`SecurityGroupId`、`ResourceGroupId`、`Tags`、`TimeZone`、`MaintenanceWindow`、`DeleteOptions` 等）仅在需求明确时设置，不主动补齐默认值。

## OSS 静态卷的角色授权与排查

- ACK Serverless（ASK）的 ECI Pod 可通过 RAM 角色挂载 OSS。静态 PV 用 `spec.csi.driver: ossplugin.csi.alibabacloud.com`，在 `spec.csi.volumeAttributes.ramRole` 填角色名，无需提供长期 AccessKey。按 [ASK 挂载文档](https://help.aliyun.com/zh/ack/serverless-kubernetes/user-guide/mount-oss-buckets-as-volumes)核对角色信任的云服务为 ECS，并检查目标 Bucket 和对象路径所需的权限。
- 先区分集群形态与访问方式。ASK 静态卷的 `ramRole`、[托管 ACK 的 ossfs 1.0 RRSA 挂载身份](knowledge://clouds/aliyun/products/cs/oss-csi-rrsa.md)和应用直接调用 SDK 的身份分别核对，不能互相替代。
- 仅凭 `FailedMount` 不能判定只支持密钥或认定是权限问题。按当前 Pod 的 UID 和时间查事件，沿 PVC 找到实际 PV，核对驱动、角色名、信任与权限、Bucket 和 `path`。检查 `url` 对应地域及网络可达性，同地域用内网 Endpoint，跨地域需外网 Endpoint 和公网出口。
- PVC 显示 Bound 仅说明绑定完成，应用直传成功也不能证明卷可用。在相同运行环境用同一 PVC 只读挂载，核对容器挂载点并读取目标前缀下的已知文件。需要写入时另行验证写权限。

## 输出与凭据边界

- `ClusterId`：集群标识，供节点池挂接或[节点池数据源](knowledge://clouds/aliyun/products/cs/nodepool-query.md)引用。
- `TaskId`：集群创建任务 ID，可作为输出用于跟踪创建任务。
- `DefaultUserKubeConfig`、`PrivateUserKubConfig`（官方属性名拼写如此，不要自行“纠正”）为集群访问配置输出，含访问凭据：按敏感数据处理，不要在交付物、日志或公开输出中明文展示。完整输出清单见官方定义。

最短局部片段（占位符，非完整模板）：

```json
{"Fn::GetAtt": ["<ASK集群逻辑ID>", "ClusterId"]}
```

## 易错边界

- 不要把托管集群或节点池的字段（节点规格、`ScalingGroup` 等）写到 `ASKCluster` 上，该资源没有这些属性；不要求节点池时不声明节点池资源。
- `EndpointPublicAccess` 设为 `false` 只是不开放 API Server 公网端点，不代表集群没有公网出站；出站由 `SnatEntry` 与既有网络方案决定。
- `ServiceCidr` 创建后不可修改，网段冲突必须在部署前排除。
