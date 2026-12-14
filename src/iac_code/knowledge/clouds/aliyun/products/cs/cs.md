# 容器服务 Kubernetes 版（ACK / CS）

ACK 提供托管 Kubernetes 集群与容器应用的生命周期管理：控制面由阿里云运维，工作节点的计算、扩缩与磁盘由节点池承担，应用以 Kubernetes 清单发布进集群。在 ROS 中这几件事分属不同资源，选错类型会把节点级配置写回集群、或把只读查询当成部署。`DATASOURCE::CS::*` 只读取信息，不创建或修改云资源。模板只是声明，不代表集群已创建、凭证已取得或应用已部署；规格库存、镜像、权限与运行时健康需结合地域、账号和集群版本在部署前确认。

## 按业务动作选资源

| 要做的事 | 资源类型 | 选型条件与可用返回 |
| --- | --- | --- |
| 新建托管版集群，自己管理工作节点 | `ALIYUN::CS::ManagedKubernetesCluster` | 未指定通用类型时的优先选择；返回 `ClusterId`、`TaskId` 等 |
| 新建 Serverless 集群，不管理 ECS 节点 | `ALIYUN::CS::ASKCluster` | 不需要节点池；返回 `ClusterId`、`TaskId` 等 |
| 用户明确要求用通用类型建集群 | `ALIYUN::CS::AnyCluster` | 仅按用户指定使用，配置集中在 `ClusterConfig` |
| 为新建或既有集群增删改工作节点 | `ALIYUN::CS::ClusterNodePool` | 需要独立生命周期与更新能力时用独立资源；返回 `NodePoolId` |
| 把应用 YAML 发布到新建或既有集群 | `ALIYUN::CS::ClusterApplication` | 必填 `ClusterId`、`YamlContent`；返回 `ClusterId`、`WaitUntilData` |
| 为 RAM 用户授予集群访问权限 | `ALIYUN::CS::GrantPermissions` | 只声明授权，不动集群；官方无 `Fn::GetAtt` 返回，输出用 `Ref` 引用资源本身 |
| 取集群 kubeconfig | `DATASOURCE::CS::ClusterUserKubeconfig` | 返回 `Config`、`Expiration`、`ClusterId` |
| 按名称、形态等条件定位既有集群 | `DATASOURCE::CS::KubernetesClusters` | 返回 `ClusterIds`、`Clusters` |
| 列出某个集群下的节点池 | `DATASOURCE::CS::ClusterNodePools` | 必须先取得 `ClusterId`；返回 `NodePoolIds`、`NodePools` |

另有通用类型 `ALIYUN::CS::Cluster`，以 `ClusterType` 选择形态（如 `ManagedKubernetes`），仅在用户明确指定时使用并查该类型自身官方属性表。各类型的属性集、条件必填项与返回列表互不通用，不要跨类型套用。

## 复用既有资源还是同栈新建

- 复用既有集群、VPC、交换机、安全组、密钥对、镜像、SLS Project 时，把这些输入声明为参数并 `Ref` 引用，不为它们声明创建资源；只新建用户要求新建的资源，也不因目标资源的约束删改模板中其他既有资源。
- 已知 ID 或要求以参数传入时直接 `Ref` 参数，不追加多余查询；只给出名称、形态等筛选条件时才用 `DATASOURCE::CS::KubernetesClusters` 定位集群。凭证经数据源或集群自身返回属性取得，来源按用户指定选择。
- VPC 与交换机属 VPC 产品资源，同栈新建时按 VPC 类型声明并引用其输出。集群 `VpcId`/`VSwitchIds` 与节点池 `ScalingGroup.VSwitchIds` 引用的交换机必须属于同一 VPC，通常覆盖不同可用区，列表顺序按用户要求保留。

## 集群与节点池的依赖关系

- 节点池 `ClusterId` 用 `Ref` 引用集群资源逻辑 ID，或 `Fn::GetAtt` 取集群的 `ClusterId`，引用即形成隐式依赖；未直接引用时必须显式 `DependsOn` 指向集群资源，节点池不能脱离集群创建。kubeconfig 数据源同理。
- 集群 ID 来自参数（既有集群）时，集群不在本模板内，不需要也不能对它写 `DependsOn`——`DependsOn` 只能指向本模板已声明的资源。
- 节点池也可用集群属性 `NodePools` 内联定义，随集群一次性创建且不可更新；需要独立调整节点数量或伸缩组时用独立 `ALIYUN::CS::ClusterNodePool`。

## 建集群前先定的几件事

- 托管集群先选网络插件：Flannel 需要 `ContainerCidr`，Terway 需要 `PodVswitchIds` 与高级安全组；网段互不冲突，Pod 交换机独立于节点交换机。规格 `ClusterSpec`、网络与集群名不可更新，认证方式二选一。详见 [新建 ACK 托管集群](knowledge://clouds/aliyun/products/cs/managed-kubernetes-cluster.md)。
- 不需要管理节点时选 ASK，它没有节点池，也不适用托管集群的网络插件与节点认证字段。详见 [新建 ASK / Serverless 集群](knowledge://clouds/aliyun/products/cs/ask-cluster.md)。
- 节点池的必填项、计费条件字段与文档差异处理见 [为集群管理工作节点](knowledge://clouds/aliyun/products/cs/cluster-node-pool.md)；用户指定通用类型时的配置承载方式见 [通用集群类型](knowledge://clouds/aliyun/products/cs/any-cluster.md)。

## 把应用发布到集群

集群里可能已存在同名对象时，`ALIYUN::CS::ClusterApplication` 的创建模式要选 `Apply` 而不是默认的 `Normal`（`Normal` 遇已存在对象报错）；`Apply` 下删除资源栈只回收本次新建的应用，不删除被更新的既有应用。执行阶段、命名空间删除边界、角色策略与就绪等待的取值判断见 [把应用 YAML 发布到集群](knowledge://clouds/aliyun/products/cs/cluster-application.md)。

## 授权、凭证与查询

- 给 RAM 子账号追加集群权限时只新增授权资源，既有集群配置保持不变；授权范围与列表项写法见 [为 RAM 用户授予集群访问权限](knowledge://clouds/aliyun/products/cs/grant-permissions.md)。
- kubeconfig 属敏感凭证，内网/公网与有效期要按访问路径选择，见 [取得集群访问凭证](knowledge://clouds/aliyun/products/cs/cluster-access.md)。
- 只读查询的过滤字段与返回结构有严格边界，不能按其他数据源惯例臆造，见 [查询既有集群与节点池](knowledge://clouds/aliyun/products/cs/cluster-queries.md)。
- 需要在控制台关联选择既有集群、节点池、规格或交换机时，见 [控制台参数选择器](knowledge://clouds/aliyun/products/cs/console-selectors.md)。

## 部署前仍需在真实环境确认

网段规划（VPC、Pod、Service 互不冲突且不与既有在用网段冲突）、Terway 的 Pod 交换机可用区覆盖与掩码、节点池交换机与集群同 VPC、实例规格与镜像及运行时的兼容性、认证方式与凭证共享范围、资源库存与账号权限，都不在模板生成与离线校验的范围内。凭据类输入一律经参数引用传入，不硬编码明文密码或 kubeconfig。

## 官方资料入口

- ACK 产品文档：https://help.aliyun.com/zh/ack/
- ROS CS 资源与数据源列表：https://help.aliyun.com/zh/ros/cs-resources
- 字段、枚举与返回属性存疑时查对应资源的官方 ROS 文档（各专题文末给出链接），仍不明确再查 `ROS/GetResourceType` 元数据；无法确认时说明缺口，不猜测取值。
