# 容器镜像服务 ACR 企业版（CR）

容器镜像服务 ACR（Alibaba Cloud Container Registry）用于安全托管容器镜像、Helm Chart 等 OCI 标准云原生制品，并提供构建、授权、分发与安全扫描能力；企业版通过独立企业实例、命名空间与仓库组织制品，并支持 VPC 内网访问（[产品概述](https://help.aliyun.com/zh/acr/product-overview/what-is-container-registry)）。本页面向 `ROSTemplateFormatVersion: 2015-09-01` 的 ROS 模板，聚焦 CR 企业版资源选型、依赖与条件判断；地域与规格库存、付费额度、账号权限、网络连通和运行时健康需由部署方另行核验。

## 专题

- [规划企业实例与存储](knowledge://clouds/aliyun/products/cr/instance-provisioning-and-storage.md)：`ALIYUN::CR::Instance`、`ALIYUN::CR::InstanceV2` 与 `DATASOURCE::CR::Instance` 的采用时机、实例规格、存储与续费选择。
- [管理命名空间与镜像仓库](knowledge://clouds/aliyun/products/cr/namespace-and-repository-management.md)：自动建仓与显式建仓、默认可见性与仓库可见性、名称与身份值的引用边界。
- [开通 VPC 内网访问](knowledge://clouds/aliyun/products/cr/vpc-access.md)：企业实例 `Registry` / `Chart` 模块绑定已有同地域 VPC 与交换机、PrivateZone 解析开关。

通用页面：[产品知识导航](knowledge://clouds/aliyun/products/index.md)、[ROS 模板实践](knowledge://clouds/aliyun/products/ros/ros-template.md)、[模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。

## 核心选型

- 企业实例：需要把独立企业实例纳入栈生命周期时，按目标 schema 与存储、计费要求选择 `ALIYUN::CR::Instance` 或 `ALIYUN::CR::InstanceV2`；两者是不同资源类型，不能互相替换。复用已有实例时不创建实例资源，实例 ID 声明为输入参数；仅需要读取已有实例属性时使用 `DATASOURCE::CR::Instance`。两类实例资源的字段集合不同（自定义 OSS 存储分别用 `InstanceStorageName` 与 `CustomOssBucket`），选择依据见[规划企业实例与存储](knowledge://clouds/aliyun/products/cr/instance-provisioning-and-storage.md)。
- 实例存储：`ALIYUN::CR::InstanceV2` 的 `Properties.DefaultOssBucket` 是可选布尔属性。显式选择默认 OSS Bucket 时设为 `true`；选择自定义 OSS Bucket 时设为 `false`，并通过 `Properties.CustomOssBucket` 指定存储空间名称。两种配置的适用范围见[规划企业实例与存储](knowledge://clouds/aliyun/products/cr/instance-provisioning-and-storage.md)。
- 建仓方式：允许按命名空间自动建仓时，在 `ALIYUN::CR::Namespace` 配置 `AutoCreate` 与 `DefaultVisibility`（`PUBLIC` / `PRIVATE`）；需要确定单个仓库的名称、摘要、可见性或其他属性时显式声明 `ALIYUN::CR::Repository` 并设置 `RepoType`。取舍见[管理命名空间与镜像仓库](knowledge://clouds/aliyun/products/cr/namespace-and-repository-management.md)。
- 内网访问：需要通过已有同地域 VPC 访问实例的 `Registry` 或 `Chart` 模块时，声明 `ALIYUN::CR::InstanceVpcEndpointLinkedVpc`；该资源只做实例模块与已有网络的绑定，不创建 VPC、交换机等网络资源。见[开通 VPC 内网访问](knowledge://clouds/aliyun/products/cr/vpc-access.md)。

## 资源关系与引用标识

层级：企业实例（`InstanceId`）→ 命名空间（名称）→ 镜像仓库（`RepoNamespace` + `RepoName`）。同一实例下的命名空间、仓库与 VPC 绑定必须使用同一个实例 ID：复用已有实例时引用输入参数，随栈创建实例时引用 `InstanceId` 返回值。

| 对象 | 引用标识 | 判断 |
| --- | --- | --- |
| 企业实例 | `InstanceId` | 复用时作为输入参数；随栈创建时用 `Fn::GetAtt` 读取，供同栈下游资源使用 |
| 命名空间 | 名称（`Namespace`） | 仓库的 `RepoNamespace` 使用名称；`NamespaceId` 是身份值，不能当作名称使用 |
| 镜像仓库 | 命名空间名称 + `RepoName` | 需要身份值输出时用 `RepoId` |
| VPC 绑定 | 实例 ID + `VpcId` + `VswitchId` | 网络资源必须已存在：VPC 与实例同地域，交换机属于该 VPC |

仓库读写权限（RAM 授权）、镜像可见性（`RepoType`）与网络可达性（VPC 绑定与解析）是相互独立的条件：创建私有仓库不会自动绑定 VPC；绑定 VPC 不会发布镜像，也不会授予拉取权限。

## 易错边界速览

- `RepoNamespace` 填命名空间名称；误填 `NamespaceId` 会导致引用语义错误。
- 命名空间 `DefaultVisibility` 只作用于自动创建的仓库；显式创建的仓库可见性由 `Repository` 的 `RepoType` 决定。
- `Repository.Summary` 为必填属性，遗漏会导致配置不完整。
- ROS 属性名与 OpenAPI 参数名不同：`CreateNamespace` OpenAPI 使用 `AutoCreateRepo` 与已弃用的 `DefaultRepoType`；ROS 模板使用对应的 `AutoCreate` 与 `DefaultVisibility`，不要把 API/SDK 参数名照搬进 ROS `Properties`。
- VPC 绑定的属性键是 `VswitchId`（小写 s）；DNS 开关是 `EnableCreateDNSRecordInPvzt`；其他拼写变体不是官方 schema 属性。
- 引用已有企业实例的参数选择器（`AssociationProperty`）用 `ALIYUN::CR::Instance::InstanceId`，不是 `InstanceV2` 前缀。
- 未在本页列出的字段以目标官方 ROS schema 为准；不要凭 OpenAPI/SDK 参数名推断 ROS 属性键与层级。

## 官方来源

- 产品与能力：https://help.aliyun.com/zh/acr/product-overview/what-is-container-registry
- `ALIYUN::CR::Instance`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cr-instance
- `DATASOURCE::CR::Instance`：https://help.aliyun.com/zh/ros/developer-reference/datasource-cr-instance
- `ALIYUN::CR::InstanceV2`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cr-instancev2
- `ALIYUN::CR::Namespace`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cr-namespace
- `ALIYUN::CR::Repository`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cr-repository
- `ALIYUN::CR::InstanceVpcEndpointLinkedVpc`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cr-instancevpcendpointlinkedvpc
- `CreateNamespace` OpenAPI：https://help.aliyun.com/zh/acr/developer-reference/api-cr-2018-12-01-createnamespace
