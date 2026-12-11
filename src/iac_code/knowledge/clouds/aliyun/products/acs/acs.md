# 容器计算服务 ACS（Container Compute Service）

ACS 是阿里云的 Serverless 容器计算服务，按 Pod 粒度申请 CPU、内存与 GPU 算力，无需自购和运维节点。用 ROS 编排 ACS 时有两类资源：`ALIYUN::ACS::Cluster` 创建托管集群，`ALIYUN::ACS::ApplicationPod` 直接声明应用 Pod。两者可以独立声明，也可以放进同一模板；先想清楚要交付的是集群还是一组应用 Pod，再决定网络与访问方式。

## 要不要建集群

- 只交付一个应用工作负载（Job、CronJob、Deployment、StatefulSet）时，直接声明 `ALIYUN::ACS::ApplicationPod`，写明算力、QoS 与镜像即可，配置判断见[应用 Pod 的算力与工作负载声明](knowledge://clouds/aliyun/products/acs/application-pod.md)。
- 需要集群形态（Kubernetes 版本、组件、服务发现、日志、删除保护等）时声明 `ALIYUN::ACS::Cluster`，规格与运维取舍见[集群规格与运维选项](knowledge://clouds/aliyun/products/acs/cluster-operations.md)。
- 关键边界：`ApplicationPod` 的 schema 没有集群绑定属性，`DependsOn` 只能控制创建顺序，不能把 Pod 指定到某个集群。引用与依赖的写法见[ACS 资源的 ROS 引用与字段核实](knowledge://clouds/aliyun/products/acs/ros-verification.md)。

## 集群的核心选型

- 网络复用还是自动创建：省略 `VpcId`/`VSwitchIds` 时系统自动建网；复用已有 VPC 时两者必须成对提供，且 `ServiceCidr` 不得与 VPC、容器网段冲突。SNAT 公网出口与 API Server 公网访问是两个独立开关，规划判断见[集群网络与公网出口](knowledge://clouds/aliyun/products/acs/cluster-network.md)。
- 托管规格：`ClusterSpec` 取 `ack.pro.small`（专业托管）或 `ack.standard`（标准托管）；`EndpointPublicAccess` 默认 `false`，只创建私网 API Server，需要公网运维入口才设 `true`。
- 必填面很小：Cluster 仅 `Name` 必填，可用大小写字母、中文、数字、短划线；其余属性按需启用，不主动补齐默认值。

以上集群结论依据 [ALIYUN::ACS::Cluster 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-acs-cluster)。

## 会改变结论的约束

- `ApplicationPod` 必填 `ComputeClass`、`ComputeQos`、`CpuCoreNumber`、`Image`、`Kind`、`Memory`；`CpuCoreNumber` 是 string，`Memory` 是 number（GB），引用参数的类型不得互换（[ALIYUN::ACS::ApplicationPod 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-acs-applicationpod)）。
- `Replicas` 仅对 `Deployment`/`StatefulSet` 生效；GPU 字段只在 GPU 场景填写。
- `ComputeClass` 在 Cluster 与 ApplicationPod 中同名不同义，写入或排查前先确认所属资源，语义差异见[应用 Pod 的算力与工作负载声明](knowledge://clouds/aliyun/products/acs/application-pod.md)。
- ACS 与 CS/ACK 属性不得混用：集群名称属性是 `Name`，官方 ACS::Cluster 属性摘要没有 `ClusterName`、`ClusterType`，凭其他产品记忆套用会产生非法属性。
- `Fn::GetAtt` 只能取资源官方输出清单内的属性；Cluster 的输出清单与 `PrivateUserKubConfig` 等特殊拼写见[集群规格与运维选项](knowledge://clouds/aliyun/products/acs/cluster-operations.md)。
