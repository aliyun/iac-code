# 集群规格与运维选项

本页覆盖 `ALIYUN::ACS::Cluster` 的规格选择、删除行为、日志与服务发现，以及可引用的输出。依据 [ALIYUN::ACS::Cluster 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-acs-cluster)。

## 规格、版本与组件

- `ClusterSpec`：`ack.pro.small` 为专业托管（默认），`ack.standard` 为标准托管，按托管等级与 SLA 需求选择。
- `KubernetesVersion` 指定集群版本，`TimeZone` 指定时区，`IpStack` 指定 IP 栈，`MaintenanceWindow`（对象）约定维护窗口，`ResourceGroupId` 归入资源组；均按需填写，不主动补默认值，取值见官方文档。
- `Addons` 是对象列表：`Properties.Addons[i].Name` 必填，`Config`、`Version`（字符串）、`Disabled`（布尔）按需填写，只安装业务需要的组件；未列出的嵌套字段先查 schema 再写。
- `Tags` 是对象列表，`Properties.Tags[i].Key` 必填、`Value` 可选。
- `PodPostpaidSpec`（对象）仅用于按量付费 Pod 询价，不影响实际创建。

## 删除行为

- `DeletionProtection` 开启后无法通过控制台或 API 删除集群；生产集群建议开启，但删栈前要先关闭，否则删除会失败。
- `DeleteOptions`（对象列表）仅在删除资源时生效，用于约定删除时保留或释放哪些关联资源；创建阶段不起作用，删除前按业务确认。

## 日志：LoggingType 与 SlsProjectName 联动

- `LoggingType` 默认不使用日志服务。
- 设为 `SLS` 时联动 `SlsProjectName`：留空则自动新建 Project；要复用既有 Project 就显式填名。只填 `SlsProjectName` 不开 `SLS` 不会启用日志。

## 服务发现

- `ServiceDiscoveryTypes` 长度 1–2，默认关闭。可取 `CoreDNS`（Kubernetes 原生服务发现）或 `PrivateZone`；选 `PrivateZone` 前必须先开通 PrivateZone 服务，否则创建受阻。

## 可引用的输出

`Fn::GetAtt` 只能取下列已文档化属性，逐字使用：`APIServerSLBId`、`ClusterId`、`DefaultUserKubeConfig`、`IngressSLBId`、`Nodes`、`PrivateUserKubConfig`、`ScalingConfigurationId`、`ScalingGroupId`、`ScalingRuleId`、`TaskId`、`WorkerRamRoleName`。

- `ClusterId` 是集群标识，`TaskId` 是创建任务标识，常用于模板 `Outputs`；其余属性含义以官方文档为准。
- 集群接入凭据经 `DefaultUserKubeConfig` / `PrivateUserKubConfig` 输出。`PrivateUserKubConfig` 是官方拼写（Kub 后无 e），与 `DefaultUserKubeConfig` 不同，引用时不得自行“纠正”为 KubeConfig。
- 清单之外的输出属性名一律不可用；引用机制见[ACS 资源的 ROS 引用与字段核实](knowledge://clouds/aliyun/products/acs/ros-verification.md)。
