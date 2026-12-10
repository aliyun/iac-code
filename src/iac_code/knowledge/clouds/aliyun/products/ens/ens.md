# 边缘节点服务 ENS 产品参考

阿里云 ENS（Edge Node Service）基于运营商边缘节点和网络构建，一站式提供靠近终端用户的分布式计算、网络与存储资源，适合把终端数据的计算和处理下沉到边缘，以优化响应时延、中心负荷和整体成本；产品定位见[什么是边缘节点服务 ENS](https://help.aliyun.com/zh/ens/product-overview/what-is-ens)。选型时先确认目标 ENS 节点、可用规格、镜像、网络接入和计费方式；ENS 面向边缘下沉场景，不是把所有中心云工作负载整体搬迁的通用替代方案。

本入口只保留资源选择、跨资源依赖和需要先判断的边界。实例字段、复用方式和输出差异见[ENS 实例创建与查询](knowledge://clouds/aliyun/products/ens/instance.md)；网络、ACL 与绑定操作见[ENS 网络与 ACL 绑定](knowledge://clouds/aliyun/products/ens/network-acl.md)；文档与 schema 查询取舍见[ENS ROS Schema 查询与冲突处理](knowledge://clouds/aliyun/products/ens/schema-lookup.md)。

## 资源选型与导航

| 业务目标 | ROS 类型 | 选择与依赖 |
| --- | --- | --- |
| 当前栈新建并管理 ENS 实例 | `ALIYUN::ENS::Instance` | 适合栈需要拥有实例生命周期并交付实例 ID 或其他输出。创建前确定 ENS 节点、镜像、规格、磁盘、数量和预付费时长；详细约束见[实例专题](knowledge://clouds/aliyun/products/ens/instance.md)。 |
| 只读取已有实例 | `DATASOURCE::ENS::Instance` | 已有实例 ID 且需要把镜像、网络、磁盘等属性暴露给其他资源或栈输出时采用；只读，不创建实例，也不要为了查询而重建。 |
| 当前栈新建 ENS 网络 | `ALIYUN::ENS::Network` | 适合栈需要管理网络生命周期，后续供 ACL 绑定或其他需要网络 ID 的资源使用；复用已有网络时传 ID，不重复创建。 |
| 当前栈新建 ENS 网络 ACL | `ALIYUN::ENS::NetworkAcl` | 适合栈需要管理 ACL 及其规则生命周期；仅做绑定时不要为了取得 ACL ID 而新建。 |
| 绑定已有 ACL 与网络 | `ALIYUN::ENS::NetworkAclAssociation` | 只建立 ACL 与网络的关联，不创建实例、网络或 ACL；前置 ID 可来自参数、字面量或同栈资源输出。 |

## 跨资源判断

- 生命周期归属是首要分界：由当前栈创建并管理，才声明 `ALIYUN::ENS::Instance`、`ALIYUN::ENS::Network` 或 `ALIYUN::ENS::NetworkAcl`；资源已由其他流程管理时，传入 ID 或用 `DATASOURCE::ENS::Instance` 查询，避免重复创建和误删既有资源。
- 组合网络与 ACL 时，先明确网络、ACL 与绑定关系是否都归当前栈管理。只补绑定时使用 `ALIYUN::ENS::NetworkAclAssociation`；需要栈管理规则本身时才创建 `ALIYUN::ENS::NetworkAcl`。
- 引用输出前先核对目标类型自身的输出清单。实例资源与实例数据源的输出集合不同；网络 ID、交换机 ID、实例 ID 和 ACL ID 也不能凭字段名互换。
- 官方资料只证明产品能力与字段约束，不表示库存、权限、部署或运行时状态已验证。遇到来源冲突、截断或版本差异时，按[Schema 查询与冲突处理](knowledge://clouds/aliyun/products/ens/schema-lookup.md)保留查询入口，不推断缺失细节。

## 官方资料

- [ENS 产品文档](https://help.aliyun.com/zh/ens/)
- [什么是边缘节点服务 ENS](https://help.aliyun.com/zh/ens/product-overview/what-is-ens)
- [ALIYUN::ENS::Instance](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ens-instance#concept-1917821)
- [DATASOURCE::ENS::Instance](https://help.aliyun.com/zh/ros/developer-reference/datasource-ens-instance)
- [ALIYUN::ENS::Network](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ens-network)
- [ALIYUN::ENS::NetworkAcl](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ens-networkacl)
- [ALIYUN::ENS::NetworkAclAssociation](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ens-networkaclassociation)
