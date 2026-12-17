# EDAS 产品能力与选型

## 何时选择 EDAS

EDAS 适合需要平台托管应用生命周期，并统一使用应用开发、部署、监控和运维能力的场景；其定位是应用托管与微服务管理平台，支持 Spring Cloud、Dubbo 等微服务运行环境（[官方产品概述](https://help.aliyun.com/zh/edas/product-overview/what-is-edas)）。

如果主要诉求只是创建云服务器、容器节点、网络或其他基础资源，而不是把应用运行与治理交给 EDAS，应先比较对应基础设施产品；EDAS 的价值在应用托管和微服务管理层，不是替代所有基础资源的通用编排器。

## 托管形态与资源边界

- `ALIYUN::EDAS::Cluster` 的 `ClusterType` 当前官方摘录列出 `1`（Swarm 集群）、`2`（ECS 集群）、`3`（Kubernetes 集群）。形态选择应从应用运行形态、团队运维边界和已有基础设施出发；具体接入条件与运维能力以[产品文档](https://help.aliyun.com/zh/edas/)为准。
- 该 ROS 资源的官方摘录只覆盖集群属性与 `ClusterId`、`ClusterName`、`ClusterType`、`IaasProvider` 输出。创建该资源不等于完成应用包部署、实例接入、微服务治理规则或监控告警配置；这些内容需使用对应 EDAS 功能或资源类型，并核对官方 schema。
- 集群网络与 VPC 前提仍需逐项判断；`NetworkMode=2` 时必须提供 `VpcId`。具体见[创建 EDAS 集群](knowledge://clouds/aliyun/products/edas/cluster-creation.md)。

## 常见误判

- 把“选择 EDAS”理解为“只创建一个集群”：集群是应用托管边界，应用部署与治理还需要后续操作。
- 把创建集群资源的结果等同于应用已经上线：本参考不记录库存、权限、部署或运行时健康状态。
- 用应用托管需求反推集群参数：集群形态、网络和命名空间仍需按业务与官方约束确认，不能凭产品定位推断。
- 把 EDAS 当作通用基础资源编排器：基础计算、网络与容器资源应按各自产品能力选择和建模。
