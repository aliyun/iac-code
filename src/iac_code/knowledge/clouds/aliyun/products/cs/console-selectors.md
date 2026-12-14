# 控制台参数选择器（AssociationProperty）

返回主参考：[容器服务 Kubernetes 版（ACK / CS）](knowledge://clouds/aliyun/products/cs/cs.md)。

`AssociationProperty` 与 `AssociationPropertyMetadata` 写在 `Parameters` 下对应参数定义内（与 `Type` 同级），用于在控制台关联选择既有资源。只按用户明确指定的字段和值填写，不主动追加未要求的元数据，用户指定的选择器取值逐字写入。联动筛选（如按 VPC、可用区过滤交换机）通过 `AssociationPropertyMetadata` 中的固定值或 `${参数名}` 变量引用其他参数实现。

## 已对照官方取值表核实的常见示例

以下是常用取值示例，不是完整枚举或校验白名单；未列出的取值以官方 AssociationProperty 取值表（CS/ECS/VPC resources 页）为准，无法确认时说明缺口。

- 选择既有 ACK 集群 ID：`ALIYUN::CS::Cluster::ClusterId`，常用元数据 `RegionId`、`ClusterState`（running/initial/unavailable/all）。
- 选择集群节点池：`ALIYUN::CS::Cluster::ClusterNodePool`，元数据 `ClusterId` 可用 `${参数名}` 关联集群参数。
- 选择 Kubernetes 版本：`ALIYUN::CS::Cluster::KubernetesVersion`，元数据 `AutoSelectLastest`（官方拼写如此）。
- 查询托管集群 Service 网段建议：`ALIYUN::CS::ManagedKubernetesCluster::ServiceCidr`，常用元数据 `RegionId`、`VpcId`。
- 选择 ECS 实例规格：`ALIYUN::ECS::Instance::InstanceType`，常用元数据 `RegionId`、`ZoneId`、`InstanceChargeType`、`SpotStrategy`、`CreateACKClusterParams`（过滤容器服务支持的规格）、`Constraints`。
- 选择 ECS 镜像：`ALIYUN::ECS::Image::ImageId`，常用元数据 `RegionId`、`InstanceType`、`OSType`、`Architecture` 等。
- 选择 ECS 密钥对：`ALIYUN::ECS::KeyPair::KeyPairName`，常用元数据 `RegionId`。
- 选择既有 VPC：`ALIYUN::ECS::VPC::VPCId`，元数据以官方取值表为准。
- 选择交换机：`ALIYUN::VPC::VSwitch::VSwitchId`，常用元数据 `RegionId`、`ZoneId`。
- 选择地域：`ALIYUN::ECS::RegionId`，按需查询官方取值表。

## 官方资料

- 取值表：https://help.aliyun.com/zh/ros/cs-resources 、https://help.aliyun.com/zh/ros/ecs-resources 、https://help.aliyun.com/zh/ros/vpc-resources
- 用法：https://help.aliyun.com/zh/ros/user-guide/associationproperty-and-associationpropertymetadata
