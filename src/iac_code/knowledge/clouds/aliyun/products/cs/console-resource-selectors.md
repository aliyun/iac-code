# 在控制台选择集群与配套资源

返回[容器服务 Kubernetes 版（ACK / CS）主参考](knowledge://clouds/aliyun/products/cs/cs.md)。本页说明 ROS 控制台表单用 `AssociationProperty` 与 `AssociationPropertyMetadata` 选择 ACK 及配套资源的适用场景；完整取值以官方取值表为准。

## 何时采用

模板需要在阿里云 ROS 控制台以表单方式选择既有集群、节点池、Kubernetes 版本、实例规格、镜像、密钥对、VPC 或交换机时，在对应 `Parameters` 参数定义内使用选择器元数据。元数据与 `Type` 同级；只在需求明确要求时填写，不主动为参数追加默认值或选择器。联动筛选通过 `AssociationPropertyMetadata` 中的固定值或 `${参数名}` 变量引用其他参数实现。

## 集群相关选择器

- `ALIYUN::CS::Cluster::ClusterId` 用于选择既有 ACK 集群 ID，常用联动条件包括 `RegionId` 与 `ClusterState`；`ClusterState` 常见示例有 `running`、`initial`、`unavailable`、`all`。
- `ALIYUN::CS::Cluster::ClusterNodePool` 用于选择集群节点池，`AssociationPropertyMetadata` 中的 `ClusterId` 可用 `${参数名}` 关联已选择的集群参数。
- `ALIYUN::CS::Cluster::KubernetesVersion` 用于选择 Kubernetes 版本；`AutoSelectLastest` 是官方拼写，不要改为其他大小写。
- `ALIYUN::CS::ManagedKubernetesCluster::ServiceCidr` 用于查询托管集群 Service 网段建议，常用联动条件包括 `RegionId` 与 `VpcId`。

## 配套资源选择器

节点池常需配套 ECS 与 VPC 选择器：`ALIYUN::ECS::Instance::InstanceType` 可按地域、可用区、付费类型、抢占策略与 ACK 支持规格过滤实例；`ALIYUN::ECS::Image::ImageId` 可按地域、实例规格、操作系统与架构过滤镜像；`ALIYUN::ECS::KeyPair::KeyPairName` 选择密钥对；`ALIYUN::ECS::VPC::VPCId` 与 `ALIYUN::VPC::VSwitch::VSwitchId` 选择 VPC 和交换机。具体 metadata 键和取值按官方 ECS、VPC 取值表核对，不在本页展开为完整白名单。

## 易错边界

选择器只改善控制台录入，不改变资源 schema，也不替代账号权限、库存或网段冲突检查。`AssociationPropertyMetadata` 的变量引用使用 `${参数名}` 形式；未列出的取值先查官方表，无法确认时保留查询入口，不凭相近字段推断。

## 官方来源

- https://help.aliyun.com/zh/ros/user-guide/associationproperty-and-associationpropertymetadata
- https://help.aliyun.com/zh/ros/cs-resources
- https://help.aliyun.com/zh/ros/ecs-resources
- https://help.aliyun.com/zh/ros/vpc-resources
