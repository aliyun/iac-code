# 集群网络与公网出口

本页回答 `ALIYUN::ACS::Cluster` 建网时的三个决策：复用已有 VPC 还是自动创建、集群要不要公网出口、API Server 要不要公网访问。依据 [ALIYUN::ACS::Cluster 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-acs-cluster)。

## 复用已有 VPC 还是自动创建

- 省略 `VpcId` 与 `VSwitchIds`：系统自动创建 VPC 和交换机，适合快速新建隔离环境；此时 `ServiceCidr` 缺省为 `172.19.0.0/20`。
- 复用已有网络：`VpcId` 与 `VSwitchIds` 必须同时提供、同时省略，不能只填一个；`VSwitchIds` 长度 1–3，`ZoneIds` 长度 1–5。
- `ServiceCidr` 不得与 VPC 网段、容器网段冲突。复用网络时先核对既有网段再定服务网段，这是建簇前最容易踩的规划错误。
- Cluster 上的 `ComputeClass` 仅用作 `ZoneIds` 的参数查询条件，不参与实际创建；不要把它当成算力规格（算力规格在 ApplicationPod 上，语义不同）。

## 公网出口：SnatEntry 怎么定

- `SnatEntry` 默认 `true`，为网络配置 SNAT。
- 已有 VPC 本身能访问公网（例如已挂 NAT 网关）：设 `false`，避免重复配置出口。
- 已有 VPC 没有公网出口：保持 `true`，让集群经 SNAT 获得公网访问（如拉取公网镜像）。
- 自动创建网络时按业务是否需要公网访问决定，不理解需求就保留默认并说明。

## API Server 公网访问：EndpointPublicAccess

- 默认 `false`，只创建私网 API Server，运维入口在 VPC 内；这是更安全的默认。
- 设 `true` 才开放公网 API Server。它管的是入方向运维访问，与 `SnatEntry`（出方向公网出口）互不替代，两者按需求分别决定；确需公网运维时同步评估访问控制。
- `LoadBalancerSpec` 指定配套 SLB 规格，可取 `slb.s1.small`、`slb.s2.small`、`slb.s2.medium`、`slb.s3.small`、`slb.s3.medium`、`slb.s3.large`，按访问规模选择。

## Terway 网络与安全组

- 使用 Terway 时 `PodVSwitchIds` 必填：每个节点交换机所在可用区至少要有一个独立的 Pod 交换机，Pod 交换机与节点交换机同区但不混用。
- Terway 集群需要企业级安全组：`IsEnterpriseSecurityGroup` 仅在未指定既有安全组时生效；当前 ROS 属性列表没有既有安全组 ID 入参，无法在模板里直接复用既有安全组，复用时需另行确认交付方式。

## 网络类创建失败的排查顺序

优先核对：VPC/交换机是否成对提供、交换机与可用区是否匹配、`ServiceCidr` 是否与既有网段冲突、Terway 场景 Pod 交换机是否同区且独立、公网需求与 `SnatEntry`/`EndpointPublicAccess` 配置是否一致。
