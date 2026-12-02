# 容器服务 Kubernetes 版（CS / ACK）

本页地址：`knowledge://clouds/aliyun/products/cs/cs.md`。适用于以 ROS 模板（`ROSTemplateFormatVersion: 2015-09-01`）生成或修改 ACK 托管集群、节点池及既有 VPC/VSwitch 等外部资源的引用。内容依据离线提供的官方 ROS 资源文档与示例模板整理（见文末「官方来源」）；字段类型、枚举、范围与嵌套层级以目标地域、账号及集群版本对应的官方 ROS Schema 为最终依据，不得凭字段名或 API/SDK 参数推断 ROS 层级。本页仅覆盖模板生成与离线校验，不验证资源库存、账号权限、部署结果或运行时健康；仅有模板时不可声称资源已创建。

## 导航

- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)：资源引用、条件部署、常用函数。
- [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：`AssociationProperty`、`Label`、参数分组。
- [产品知识导航](knowledge://clouds/aliyun/products/index.md)：其他产品页与专题。

导航链接的其他 Wiki 页在当前版本可能缺失；缺页或读取失败时不反复重试，改用本页已有内容与文末官方来源继续生成，并在交付说明中注明缺页及由此未确认的项。

## 查阅顺序与离线要求

1. 生成或修改 CS 模板前，先读取本页。
2. 本页未覆盖、或任务必需但无法确认的字段，查询文末官方 ROS schema 与官方模板示例；仍无法确认时，在交付说明中写明未确认项，不得臆造。
3. 模板生成任务通常要求离线：不预览、不部署、不访问网络、不查询云账号；来源 URL 仅记录出处。
4. 校验失败时，先对照本页的属性路径、类型与条件规则修正，再复查官方 schema；不得为绕过校验而删改用户要求的资源、命名或属性。

## 资源关系与既有/新建界限

- 托管控制面与节点池的计算、扩缩和磁盘配置是不同对象：集群用 `ALIYUN::CS::ManagedKubernetesCluster`，节点池用 `ALIYUN::CS::ClusterNodePool`，字段不可混用；磁盘、规格、扩缩字段属于节点池，不要写到集群上。
- 新建资源仅在用户要求时声明：托管集群用 `ALIYUN::CS::ManagedKubernetesCluster`，节点池用 `ALIYUN::CS::ClusterNodePool`。
- 既有资源（VPC、交换机、安全组、SSH 密钥对、镜像、SLS Project 等）通过参数输入并以 `Ref` 按 ID/名称引用，不在模板中重新创建，也不硬编码其 ID。
- 为已有集群挂接节点池：只声明 `ALIYUN::CS::ClusterNodePool`；`Properties.ClusterId` 用 `Ref` 引用已有集群参数，或引用本模板已声明集群的 `Fn::GetAtt ClusterId`；不得新建集群、VPC、VSwitch 等网络资源。
- 新建托管集群时：`VpcId` 引用已有 VPC，`VSwitchIds` 为节点交换机列表，通常使用该 VPC 中不同可用区的交换机，并保持用户指定的顺序；节点池 `ClusterId` 引用该集群资源或其输出。
- 任务不要求节点池时，不声明节点池资源，也不在集群资源中补写节点规格、数量等节点属性。
- 网络、服务网段、实例规格、镜像和运行时兼容性均需结合地域、账号及集群版本确认。
- 产品资源类型约束只适用于本次涉及的资源，不据此删除或改写模板中既有的非目标资源；用户指定的命名及未授权改动部分必须原样保留。是否创建节点池、是否开放公网等是场景选择，不是产品全局限制。

## 通用生成约束

- 用户明确指定的资源逻辑 ID 必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。用户指定的参数名与输出名同样逐字保留。
- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；常用可选能力可以介绍并说明启用条件，但不默认写入模板。
- 任务必需但类型或取值未确认的字段，应查询目标官方 ROS Schema；无法确认时在交付中说明。
- 不将场景特定 ID、业务名或示例固定值硬编码进模板；结构说明使用占位符。

## 托管集群 ALIYUN::CS::ManagedKubernetesCluster

以下属性路径均相对该资源的 `Properties`：

| 属性路径 | 类型 | 说明与约束 |
| --- | --- | --- |
| `Name` | String | 集群名称，通常 `Ref` 引用名称参数。 |
| `VpcId` | String | 集群所在既有 VPC 的 ID，引用已有 VPC 参数。 |
| `VSwitchIds` | List | 节点交换机 ID 列表；通常选用既有 VPC 中不同可用区的交换机，保持用户指定的顺序。 |
| `ClusterSpec` | String | 集群规格；显式选择 ACK Pro 托管版用 `ack.pro.small`。 |
| `ContainerCidr` | String | Pod 网段，选用 Flannel 网络插件时使用。 |
| `ServiceCidr` | String | Service 虚拟网段。 |
| `KeyPair` | String | 既有 SSH 密钥对名称，按名称引用；与 `LoginPassword` 二选一，使用密钥对时不再设置密码。 |
| `LoginPassword` | String | 节点登录密码；与 `KeyPair` 二选一，避免硬编码凭据。 |
| `EndpointPublicAccess` | Boolean | API Server 公网端点开关。 |
| `SnatEntry` | Boolean | 自动 SNAT 开关；与控制面公网端点分别判断，公网出站能力应由网络方案提供；不启用自动 SNAT 时，确认既有网络已提供所需出站能力。 |
| `Addons` | List | 组件对象列表，见下节。 |
| `PodVswitchIds` | List | Terway 网络插件下供 Pod 使用的交换机列表，约束见下节。 |
| `SecurityGroupId` | String | 绑定既有安全组。 |
| `DeletionProtection` | Boolean | 集群删除保护。 |
| `RrsaConfig.Enabled` | Boolean | 嵌套配置对象 `RrsaConfig` 中的开关，开启服务账号 RAM 角色（RRSA）。 |
| `ControlPlaneLogProject` | String | 控制面日志投递的既有 SLS Project。 |
| `ControlPlaneLogComponents` | List | 采集日志的控制面组件列表。 |
| `ControlPlaneLogTtl` | 以官方 schema 为准 | 日志保留时长，单位为天。 |

集群标识输出：用 `Fn::GetAtt` 获取已声明集群资源的 `ClusterId` 属性。

### 组件 Addons 与网络插件

- `Properties.Addons` 是组件对象列表，列表项含 `Name`（组件名，String）与 `Config`（组件配置，String）。
- 网络插件在 `flannel` 与 `terway-eniip` 中按需求选择一种。
- `Config` 为字符串；要求显式空配置时写空字符串 `""`，不要写空对象 `{}`，也不得省略。最短局部示例（`Addons` 列表项）：

```json
{"Name": "flannel", "Config": ""}
```

- 选用 Flannel：用 `ContainerCidr` 指定 Pod 网段、`ServiceCidr` 指定 Service 网段；部署前核实两者与既有网络无冲突。
- 选用 Terway：`PodVswitchIds` 须为每个节点交换机所在可用区至少提供一个独立 Pod 交换机；Pod 交换机与节点交换机不能相同；部署前检查官方规定的 Pod 交换机 CIDR 前缀长度。
- 控制面日志的启用与保留受实际服务支持及授权约束。

### 可选能力（按需启用）

`DeletionProtection`、`RrsaConfig.Enabled`、`SecurityGroupId` 与控制面日志字段仅在用户要求或条件满足时写入，不主动补默认值。

## 节点池 ALIYUN::CS::ClusterNodePool

以下属性路径均相对该资源的 `Properties`：

| 属性路径 | 类型 | 说明与约束 |
| --- | --- | --- |
| `ClusterId` | String | 引用已有集群输入（`Ref` 参数）或本模板集群资源输出（`Fn::GetAtt` 取 `ClusterId`）。 |
| `NodePoolInfo.Name` | String | 配置对象 `NodePoolInfo` 下的节点池名称。 |
| `Count` | Integer | 整型节点数。 |
| `ScalingGroup` | Object | 配置对象，承载节点计算与磁盘配置；`SystemDiskSize` 与 `VSwitchIds` 为必需配置。 |
| `ScalingGroup.InstanceTypes` | List | 实例规格；单规格也写成单元素列表。 |
| `ScalingGroup.VSwitchIds` | List | 节点交换机；单交换机也写成单元素列表。 |
| `ScalingGroup.SystemDiskSize` | Integer | 必需；系统盘大小，单位 GiB，本版本范围 40–500；范围随版本变化，以目标版本官方 Schema 为准。 |
| `ScalingGroup.SystemDiskCategory` | String | 系统盘类别（如 `cloud_essd`），按版本与地域选取。 |
| `ScalingGroup.InstanceChargeType` | String | 实例计费方式，按量付费为 `PostPaid`。 |
| `ScalingGroup.KeyPair` | String | 已有密钥对名称。 |
| `ScalingGroup.ImageId` | String | 镜像 ID，需与集群版本、地域兼容。 |
| `ScalingGroup.InternetMaxBandwidthOut` | Integer | 公网出带宽；设为 `0` 表示不分配公网出带宽。 |
| `ScalingGroup.InternetChargeType` | 以官方 schema 为准 | 公网计费方式（如 `PayByTraffic`）；离线官方资料未覆盖此字段，枚举与适用条件使用前须查询官方 ROS schema 确认；可选属性，不主动补齐。 |
| `KubernetesConfig` | Object | 配置对象；如指定，必须同时提供 `KubernetesConfig.Runtime` 与 `KubernetesConfig.RuntimeVersion`。 |

节点池标识输出：用 `Fn::GetAtt` 获取已声明节点池资源的 `NodePoolId` 属性。

挂接已有集群的节点池最短局部结构示例（占位符，非固定值）：

```json
{
  "Type": "ALIYUN::CS::ClusterNodePool",
  "Properties": {
    "ClusterId": { "Ref": "<已有集群参数名>" },
    "NodePoolInfo": { "Name": { "Ref": "<节点池名称参数名>" } },
    "Count": "<整型节点数>",
    "ScalingGroup": {
      "InstanceTypes": [ { "Ref": "<实例规格参数名>" } ],
      "VSwitchIds": [ { "Ref": "<交换机参数名>" } ],
      "SystemDiskCategory": "<系统盘类别>",
      "SystemDiskSize": "<整型 GiB>",
      "KeyPair": { "Ref": "<密钥对参数名>" },
      "ImageId": { "Ref": "<镜像参数名>" }
    }
  }
}
```

## 参数与控制台选择器

- 外部既有资源 ID/名称通常声明为 `Type: String` 参数；任务无默认值要求时不设置 `Default`。参数通用规范（`Label`、分组等）见 [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
- `AssociationProperty` 是参数级元数据（不是资源 `Properties`），用于控制台资源选择器，必须与参数用途一致，不得用相近名称替代。CS 场景引用既有资源的常用映射：

| 参数用途 | AssociationProperty | 常用联动 Metadata |
| --- | --- | --- |
| 已有 VPC | `ALIYUN::ECS::VPC::VPCId` | `RegionId` |
| 已有交换机 | `ALIYUN::VPC::VSwitch::VSwitchId` | `RegionId`、`ZoneId`、`VpcId` |
| 已有 SSH 密钥对 | `ALIYUN::ECS::KeyPair::KeyPairName` | `RegionId` |
| ECS 实例规格 | `ALIYUN::ECS::Instance::InstanceType` | `RegionId`、`ZoneId`、`InstanceChargeType` |
| ECS 镜像 | `ALIYUN::ECS::Image::ImageId` | `RegionId`、`InstanceType` |
| 已有 ACK 集群 ID | `ALIYUN::CS::Cluster::ClusterId` | 见下方说明 |

- 联动在 `AssociationPropertyMetadata` 中用 `${参数名}` 引用其他参数（如交换机参数的 `VpcId` 联动 `${<VPC参数名>}`），`${ALIYUN::Region}` 引用栈所在地域。
- 上表为 CS 场景常用映射，并非穷尽清单；未列出或无法确认的 `AssociationProperty` 取值，应查询官方 ROS 文档确认后再使用，不得臆造，也不得把某一场景的取值推广为产品全局默认。
- 用户明确指定 `AssociationProperty` 取值时逐字照设（包括 `String` 这类文本输入取值）。`String` 表示文本输入，不是资源选择器，不据此推广为官方选择器。
- 引用既有资源的参数由用户输入或控制台选择器提供，不在模板中硬编码 ID。

## 引用规则：Ref 与 Fn::GetAtt

两者合法目标不同，必须分别判断，不得合并为同一组合法目标：

- `Ref`：可以引用本模板已声明的资源、已声明的参数或支持的 ROS 伪参数（如 `ALIYUN::Region`；伪参数清单以 ROS 官方文档为准）。引用参数取参数值；引用资源取其 ID 或指定返回值。
- `Fn::GetAtt`：只能获取本模板**已声明资源**的合法属性，写法为 `["资源逻辑 ID", "属性名"]`；参数与伪参数不能作为被取属性的资源。
- 最短局部示例（占位符，属性名以官方 schema 为准）：

```json
{"Ref": "<资源逻辑ID或参数名>"}
{"Fn::GetAtt": ["<节点池资源逻辑ID>", "NodePoolId"]}
{"Fn::GetAtt": ["<集群资源逻辑ID>", "ClusterId"]}
```

## 易错差异速查

- 控制面（集群）与节点池是不同资源对象；磁盘、规格、扩缩字段属于节点池 `ScalingGroup`，不要写到集群上。
- `EndpointPublicAccess`（API Server 公网端点）不等于节点公网出站（`SnatEntry` / 网络方案），分别判断。
- `Addons` 列表项 `Config` 为字符串，显式空配置写 `""`，不是 `{}`。
- `InstanceTypes`、`VSwitchIds`、`PodVswitchIds`、`Addons`、`ControlPlaneLogComponents` 均为列表，单值也要保持列表结构。
- `Count` 为整型；`SystemDiskSize` 单位 GiB（本版本 40–500），不要与 MB 混淆。
- `KubernetesConfig` 一旦指定，`Runtime` 与 `RuntimeVersion` 条件必填。
- `Ref` 与 `Fn::GetAtt` 合法目标不同（见「引用规则」节）。
- 已有集群 / 网络只引用不新建；可选默认值不主动补齐。

## 部署前离线核对

1. 模板为合法 JSON，`ROSTemplateFormatVersion` 为 `2015-09-01`。
2. 资源类型、属性路径、类型 / 枚举 / 范围与官方 schema 一致；未确认字段已查询或已说明。
3. 资源逻辑 ID、参数名与输出名和用户指定逐字一致；所有 `Ref` 目标均为已声明资源、已声明参数或支持的伪参数；`Fn::GetAtt` 目标均为已声明资源且属性名合法。
4. 列表字段保持列表结构；整型字段不带引号；`SystemDiskSize` 在本版本 40–500 GiB 范围内。
5. 网络插件唯一，`Addons` 列表项 `Config` 为字符串；节点认证 `KeyPair` 与 `LoginPassword` 二选一，无硬编码凭据。
6. 挂接已有集群时：模板不包含新建集群或网络资源；`ClusterId`、交换机、密钥对、镜像均来自既有输入。
7. 新建集群时（如适用）：Flannel 的 `ContainerCidr`、`ServiceCidr` 与既有 VPC 及规划网段无冲突；Terway 的 Pod 交换机独立于节点交换机、覆盖每个节点交换机所在可用区，CIDR 前缀长度符合官方规定。
8. `EndpointPublicAccess` 与 `SnatEntry` 按要求分别设置；不启用自动 SNAT 时，确认既有网络已提供所需出站能力。
9. 实例规格、镜像、运行时、磁盘类型等兼容性结合地域、账号与集群版本确认；无法离线确认时说明需查询官方 Schema。
10. 以上仅为模板级与离线核对：不预览、不部署、不访问网络或云账号；不宣称库存、权限、部署或运行时健康已验证，离线校验通过不等同于部署验证。

## 官方来源

- `ALIYUN::CS::ManagedKubernetesCluster` ROS 文档：https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-cs-managedkubernetescluster
- `ALIYUN::CS::ClusterNodePool` ROS 文档：https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-cs-clusternodepool
- 官方托管集群模板示例：https://github.com/aliyun/ros-templates/blob/master/resources/cs/managed-kubernetes-cluster-case2.yml
- 官方节点池模板示例：https://github.com/aliyun/ros-templates/blob/master/resources/cs/cluster-node-pool-case1.yml