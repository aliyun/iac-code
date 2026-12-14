# 容器服务 Kubernetes 版（ACK / CS）

容器服务 Kubernetes 版（ACK）用于创建和运维 Kubernetes 集群、节点池、集群组件、访问授权、Helm 应用与编排模板。托管集群控制面由阿里云维护，ECS 工作节点由节点池管理。

## 资源选型

| 业务目标 | ROS 类型 | 用途、依赖或选择条件 |
| --- | --- | --- |
| 新建托管版集群 | `ALIYUN::CS::ManagedKubernetesCluster` | 未指定形态时优先使用；控制面托管，节点级配置交给节点池。见[创建集群](knowledge://clouds/aliyun/products/cs/cluster-creation.md)。 |
| 新建边缘托管版集群 | `ALIYUN::CS::ManagedEdgeKubernetesCluster` | 仅明确需要边缘托管形态时使用，否则优先标准托管版；名称与初始组件须建栈前定案。见[创建边缘托管版集群](knowledge://clouds/aliyun/products/cs/edge-cluster-creation.md)。 |
| 新建 Serverless 集群 | `ALIYUN::CS::ASKCluster` | 需要 ASK 形态且不管理 ECS 工作节点时使用，不搭配节点池资源或节点池数据源。新建时读[创建集群](knowledge://clouds/aliyun/products/cs/cluster-creation.md)（官方属性摘要中仅 `Name` 标注必填，网络成对约束在此）；纳管既有集群或经栈更新改配置时读[ASK 配置迁移与资源保护](knowledge://clouds/aliyun/products/cs/ask-migration-and-protection.md)（可原地更新项与重建风险、删除保护、关联资源去留）。 |
| 用户明确指定通用集群类型 | `ALIYUN::CS::AnyCluster` | 仅在显式要求时使用；形态与网络等配置集中在必填 `ClusterConfig`。见[创建集群](knowledge://clouds/aliyun/products/cs/cluster-creation.md)。 |
| 管理集群工作节点 | `ALIYUN::CS::ClusterNodePool` | 为新建或既有集群声明独立节点池，承载节点规格、磁盘、数量与伸缩；ASK 不适用。见[管理集群节点池](knowledge://clouds/aliyun/products/cs/node-pool-management.md)。 |
| 授予集群访问权限 | `ALIYUN::CS::GrantPermissions` | 为 RAM 用户或角色追加集群授权；只授权，不创建或修改集群。见[查询集群、获取凭证与授权](knowledge://clouds/aliyun/products/cs/cluster-access-and-query.md)。 |
| 按条件定位既有集群 | `DATASOURCE::CS::KubernetesClusters` | 只掌握名称、类型、形态等条件时列表定位既有集群；只读，不建群。见[查询集群、获取凭证与授权](knowledge://clouds/aliyun/products/cs/cluster-access-and-query.md)。 |
| 读取既有集群详情 | `DATASOURCE::CS::KubernetesCluster` | 已知集群 ID 且需要访问地址、状态、版本等运行详情时用；只读，刷新策略见[查询集群、获取凭证与授权](knowledge://clouds/aliyun/products/cs/cluster-access-and-query.md)。 |
| 查询单个集群的节点池 | `DATASOURCE::CS::ClusterNodePools` | 按已知集群 ID 只读列出其节点池，范围限单个集群；ASK 不适用。见[查询集群、获取凭证与授权](knowledge://clouds/aliyun/products/cs/cluster-access-and-query.md)。 |
| 获取集群访问凭证 | `DATASOURCE::CS::ClusterUserKubeconfig` | 按内网/公网与有效期取 kubeconfig；返回值是敏感凭证。见[查询集群、获取凭证与授权](knowledge://clouds/aliyun/products/cs/cluster-access-and-query.md)。 |
| 查询集群内 Kubernetes 资源 | `DATASOURCE::CS::ClusterApplicationResources` | 读集群内指定 `Kind` 的对象（如 Service、ConfigMap）供下游或输出引用；只读，不部署对象。见[查询集群内 Kubernetes 资源](knowledge://clouds/aliyun/products/cs/cluster-application-resources.md)。 |
| 部署容器应用到集群 | `ALIYUN::CS::ClusterApplication` | 把 Kubernetes YAML 清单部署到指定集群；接管集群中可能已存在的清单前，先确认创建模式与删除边界。见[部署容器应用](knowledge://clouds/aliyun/products/cs/cluster-application.md)。 |
| 按 Chart 地址部署 Helm 应用 | `ALIYUN::CS::ApplicationDeployment` | 按 `ChartUrl` 一次性定案部署，全部属性不可更新；需要栈内迭代 Chart 或自定义值时改用下一行的 `ALIYUN::CS::ClusterHelmApplication`。见[部署 Helm 应用](knowledge://clouds/aliyun/products/cs/helm-application-deployment.md)。 |
| 部署 Helm 应用（需冲突策略/就绪等待） | `ALIYUN::CS::ClusterHelmApplication` | 需要同名冲突策略、仓库凭证、就绪等待或栈内更新 Chart 时使用；注意默认授权副作用与删除边界。见[排查 Helm 应用部署故障](knowledge://clouds/aliyun/products/cs/helm-application-troubleshooting.md)。 |
| 为既有集群安装组件 | `ALIYUN::CS::ClusterAddons` | 建群后补装或调整组件用它，不回改集群资源触发重建；建群初始组件仍写在集群自身 `Addons`。保留/覆盖策略与删除边界见[安装集群组件](knowledge://clouds/aliyun/products/cs/cluster-addons.md)。 |
| 保存 Kubernetes 编排模板 | `ALIYUN::ACK::Template` | 把 Kubernetes YAML 保存为容器服务编排模板资产；不是集群创建或应用部署资源。见[管理 Kubernetes 编排模板](knowledge://clouds/aliyun/products/cs/kubernetes-template.md)。 |

## 核心操作判断

- 复用与新建分开判断：已知集群、网络、安全组或密钥对 ID 用参数引用，不重复创建；只引用集群 ID 不加数据源。纳管既有集群时随纳管模板一次性开启删除保护、并按 `DeleteOptions` 定案关联资源随删去留，变更边界按当前官方属性表的允许更新标记核对。同栈新建网络按 VPC 产品资源声明，交换机须属于集群所在 VPC。
- 同栈依赖要闭合：`ClusterId` 直接引用本模板集群资源或其返回值时形成隐式依赖；未直接引用时用 `DependsOn` 指向本模板资源，模板外集群不能作为 `DependsOn` 目标。
- 集群与节点池能力分开：集群声明控制面、集群级网络与组件；节点规格、磁盘、数量与伸缩写入节点池。各集群类型 schema 独立，不互相套用属性。
- 凭据最小暴露：密钥对、密码与 kubeconfig 经参数传入，不硬编码；敏感凭据仅在用户明确要求时写入输出。
- 按场景取页：新建、变更、查询、部署各读对应专题，字段缺口才读[字段核对与资料查询](knowledge://clouds/aliyun/products/cs/schema-lookup.md)；该页同时给出部分取值、冲突与联网失败后的查找路径——外网不可用时用已核对结论继续，不在运行环境里全盘搜索 schema 或内部数据。

## 官方入口

- [ACK 产品文档](https://help.aliyun.com/zh/ack/)
- [ROS CS 资源与 AssociationProperty 取值表](https://help.aliyun.com/zh/ros/cs-resources)
- 各集群、节点池、应用与数据源类型的官方资源定义链接，集中在[字段核对与资料查询](knowledge://clouds/aliyun/products/cs/schema-lookup.md)的资料入口与各专题文末来源；核对字段时按目标类型进入对应页面。
