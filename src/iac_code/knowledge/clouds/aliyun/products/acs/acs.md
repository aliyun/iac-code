# 容器计算服务 ACS（Container Compute Service）

容器计算服务 ACS 是阿里云的 Serverless 容器计算产品，以 Pod 为交付单元提供容器算力，无需自行运维节点。原生 ROS 模板（`ROSTemplateFormatVersion: "2015-09-01"`）中，`ALIYUN::ACS::Cluster` 创建 ACS 集群，`ALIYUN::ACS::ApplicationPod` 声明应用 Pod（指定镜像、CPU、内存），支持 Deployment、StatefulSet、Job、CronJob 工作负载。本页给出用途、核心选型与关键约束，相关事实已按所链接的官方资源文档核对；扩展配置决策见各专题，未列出的字段、嵌套结构与完整枚举以官方资源文档和 `GetResourceType` 为准。

## 资源关系与依赖

- 两类资源可在同一模板声明，也可复用已有集群、单独编排应用 Pod。当前 `ApplicationPod` schema 未提供集群绑定属性：资源级 `DependsOn`（与 `Type`、`Properties` 平级，值为资源逻辑 ID 或其列表）只能约束创建顺序，不能指定 Pod 部署到哪个集群；需要向指定集群部署工作负载时，先确认支持指定该集群的交付方式与资源。
- 集群标识经 `Fn::GetAtt` 取 `ClusterId`，创建任务标识取 `TaskId`，可用于模板 `Outputs`（完整输出清单见 Cluster 章节）。

## ALIYUN::ACS::Cluster：创建集群

用途：创建 ACS 托管集群（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-acs-cluster)）。唯一必填属性是 `Name`（可用大小写字母、中文、数字、短划线）；官方属性列表未列出 `ClusterName`、`ClusterType`，不得套用 CS/ACK 或 API/SDK 的参数名。核心选型与网络依赖：

- `ClusterSpec`：`ack.pro.small`（专业托管，默认）或 `ack.standard`（标准托管）。
- `EndpointPublicAccess`：默认 `false`，只创建私网 API Server；需要公网 API 入口时才设 `true`。
- 网络复用或自动创建：`VpcId` 与 `VSwitchIds` 必须同时提供或同时省略，省略时系统自动创建 VPC 与交换机；`VSwitchIds` 长度 1–3，`ZoneIds`（集群可用区）长度 1–5。
- `ServiceCidr`：服务网段，不得与 VPC 网段、容器网段冲突；系统自动创建 VPC 时默认 `172.19.0.0/20`，规划前先核对既有网段占用。
- `SnatEntry`：默认 `true`，为网络配置 SNAT；已有 VPC 自身可访问公网时设 `false`，无公网出口的已有 VPC 可开启 SNAT 获得公网访问。
- Terway 适用条件：选用 Terway 网络插件时必须单独规划并提供 Pod 交换机（`PodVSwitchIds`），交换机隔离、逐可用区对应与掩码建议见[为 Terway 集群规划 Pod 交换机](knowledge://clouds/aliyun/products/acs/terway-pod-vswitch.md)。
- 删除保护、日志、服务发现、负载均衡规格与嵌套结构等扩展配置见[集群扩展配置与治理开关](knowledge://clouds/aliyun/products/acs/cluster-options.md)；其余属性按需启用，取值与结构以官方资源文档为准。

输出引用：`Fn::GetAtt` 只能取下列已文档化输出，逐字使用：`APIServerSLBId`、`ClusterId`、`DefaultUserKubeConfig`、`IngressSLBId`、`Nodes`、`PrivateUserKubConfig`、`ScalingConfigurationId`、`ScalingGroupId`、`ScalingRuleId`、`TaskId`、`WorkerRamRoleName`。`ClusterId` 是集群标识、`TaskId` 是创建任务标识，均可用于 `Outputs`，如 `{"Fn::GetAtt": ["<集群逻辑ID>", "ClusterId"]}`。`PrivateUserKubConfig` 为官方拼写（Kub 后无 e），与 `DefaultUserKubeConfig` 不同，引用时不得自行“纠正”，也不得使用清单之外的输出名。

## ALIYUN::ACS::ApplicationPod：声明应用 Pod

用途：以 Pod 为单位声明容器工作负载（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-acs-applicationpod)）。必填六项，类型与枚举须逐字匹配：

- `ComputeClass`：`general-purpose` / `performance` / `gpu`。
- `ComputeQos`：`default` / `best-effort`。
- `CpuCoreNumber`：容器所需 CPU 核数，类型是 string 不是 number，`Ref` 对应 String 参数。
- `Image`：容器镜像。
- `Kind`：`Job` / `CronJob` 为任务型，`Deployment` / `StatefulSet` 为常驻型，枚举区分大小写。
- `Memory`：容器所需内存，类型是 number，单位 GB，`Ref` 对应 Number 参数。

`Replicas`（number）仅适用于 `Deployment`/`StatefulSet`；GPU、磁盘、可用区等条件与可选属性的启用条件、子字段与单位见[部署应用 Pod](knowledge://clouds/aliyun/products/acs/application-pod.md)。

输出边界：当前 `ApplicationPod` 的 `GetResourceType` 返回空 Attributes，不要对其使用 `Fn::GetAtt` 取输出；将 `Ref` 用作输出前先确认该资源主标识符的语义。需要集群标识时对 Cluster 取 `ClusterId`。

## 易错边界与查询入口

- `ComputeClass` 同名不同义：在 Cluster 上可选、仅用作 `ZoneIds` 的参数查询条件，不参与实际创建；在 ApplicationPod 上必填且受枚举约束，二者语义不同，不可混用。
- 本页与专题未确认的字段、版本差异或完整枚举，用 ROS `GetResourceType`（资源类型为全局资源，任意地域查询结果相同，无需遍历地域）或上述官方资源文档核对；资料摘录只给出部分取值时视为常见示例，不凭其他产品的 schema 记忆填补空缺。
