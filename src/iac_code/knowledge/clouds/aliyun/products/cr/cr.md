# 容器镜像服务 ACR（CR）

阿里云容器镜像服务 ACR（Alibaba Cloud Container Registry）用于安全托管和分发容器镜像、Helm Chart 等 OCI 标准制品，并提供镜像安全扫描、构建、授权与多地域分发能力；企业版适合全球同步加速、大规模和大镜像分发、多代码源构建加速，并可与容器服务 ACK 集成。适用于以 ROS 编排 ACR 企业实例、命名空间、镜像仓库与 VPC 内网访问；地域售卖、库存、配额、权限与运行时可达性由部署方核验。见 [ACR 产品概述](https://help.aliyun.com/zh/acr/product-overview/what-is-container-registry)。

## 核心选型
- 查询已有企业实例：使用 `DATASOURCE::CR::Instance`，以 `Properties.InstanceId` 定位实例；数据源只读取实例信息，不创建或修改实例。见 [ACR 企业实例创建与查询](knowledge://clouds/aliyun/products/cr/enterprise-instance.md)。
- 随栈新建企业实例：按既定架构与费用要求选择 `ALIYUN::CR::Instance` 或 `ALIYUN::CR::InstanceV2`，不要因为另一类资源存在而自动替换用户已选定的资源类型。创建、查询、续费与 OSS 存储判断见 [ACR 企业实例创建与查询](knowledge://clouds/aliyun/products/cr/enterprise-instance.md)。
- 规划制品组织：企业实例下先创建命名空间，再创建镜像仓库；命名空间可选择自动建仓与默认可见性，显式创建的单个仓库用自己的 `RepoType` 控制可见性。见 [ACR 命名空间与镜像仓库规划](knowledge://clouds/aliyun/products/cr/namespace-repository.md)。
- 打通 VPC 内网访问：需要从指定 VPC 内访问企业实例的镜像或 Chart 模块时，使用 `ALIYUN::CR::InstanceVpcEndpointLinkedVpc` 绑定已有同地域 VPC 与交换机；该资源不创建网络资源。见 [ACR 企业版 VPC 内网访问与解析](knowledge://clouds/aliyun/products/cr/vpc-access.md)。
- 复用已有资源或同栈创建：已有实例、VPC、交换机通常作为输入；同栈新建实例、命名空间的下游引用使用资源返回值。名称、身份值与输出选择见 [ACR 资源引用与输出选择](knowledge://clouds/aliyun/products/cr/references.md)。

## 关键约束
- 资源层级为企业实例 → 命名空间 → 镜像仓库；VPC 绑定直接作用于企业实例。同一实例下的命名空间、仓库和 VPC 绑定应使用同一个 `InstanceId`。
- 命名空间与仓库要区分名称与身份值：仓库 `RepoNamespace` 使用命名空间名称，`NamespaceId` 是另一身份值，不能当作名称使用。
- 仓库可见性、RAM 读写授权与 VPC 网络可达性是三个独立条件，不能互相推断：私有仓库不会自动绑定 VPC，VPC 绑定不会发布镜像，也不会授予拉取或推送权限。
- `ALIYUN::CR::Instance` 与 `ALIYUN::CR::InstanceV2` 的 OSS 存储字段不同，不能跨资源照搬；具体选择与字段映射见企业实例专题。
- 属性拼写、必填性、枚举与地域售卖以官方资源 schema 为准；摘录或示例只给出部分取值时，不能把它当作完整校验白名单。

## 导航
- [产品知识导航](knowledge://clouds/aliyun/products/index.md)
- [ROS 模板实践](knowledge://clouds/aliyun/products/ros/ros-template.md)
- [模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)
