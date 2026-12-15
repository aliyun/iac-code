# 容器服务 Kubernetes 版（ACK / CS）

容器服务 Kubernetes 版（ACK）用于创建和运维 Kubernetes 集群，覆盖托管控制面、工作节点、集群网络、访问授权、集群查询与应用编排模板。ROS 中集群、节点池、授权与查询是不同资源对象：`ALIYUN::CS::*` 声明集群及配套对象，`DATASOURCE::CS::*` 只读取信息，不创建或修改云资源。模板是资源声明，不等于云端库存、权限、部署结果、凭证获取或运行时健康已经验证；相关事项在部署前后结合真实环境确认。

## 核心选型与导航

| 操作 | ROS 类型 | 关键判断 |
| --- | --- | --- |
| 新建托管版集群 | `ALIYUN::CS::ManagedKubernetesCluster` | 需要 ACK 托管控制面并以 ECS 节点运行工作负载时优先使用专用类型；节点级配置交给节点池，不要写回集群资源。详见[创建托管版 ACK 集群](knowledge://clouds/aliyun/products/cs/managed-kubernetes-cluster.md)。 |
| 新建 Serverless 集群 | `ALIYUN::CS::ASKCluster` | Serverless 形态不管理 ECS 工作节点，不搭配节点池，也不能套用托管集群字段。详见[创建 ACK Serverless 集群](knowledge://clouds/aliyun/products/cs/ask-cluster.md)。 |
| 用户明确要求通用集群类型 | `ALIYUN::CS::AnyCluster` | 仅在用户指定该类型时使用；完整配置集中在必填 `ClusterConfig`，不要把专用类型的顶层属性上提。详见[创建用户指定的通用 ACK 集群](knowledge://clouds/aliyun/products/cs/any-cluster.md)。 |
| 新建或管理节点池 | `ALIYUN::CS::ClusterNodePool` | 为同栈新建或既有托管集群添加节点池，并支持独立管理节点数量、规格、磁盘、运行时、付费与伸缩配置，字段可更新性以专题页和官方 schema 为准；ASK 不适用。详见[为 ACK 集群创建节点池](knowledge://clouds/aliyun/products/cs/cluster-node-pool.md)。 |
| 为 RAM 用户授予集群访问权限 | `ALIYUN::CS::GrantPermissions` | 只做授权，不创建或修改集群；本类型没有 `Fn::GetAtt` 返回属性，输出用 `Ref` 引用资源本身。详见[授权与获取集群访问凭证](knowledge://clouds/aliyun/products/cs/cluster-access-and-authorization.md)。 |
| 按已知集群 ID 读取单集群详情 | `DATASOURCE::CS::KubernetesCluster` | 已知 ID 但模板还需该集群自身的 VPC、交换机、安全组、当前版本、Pod 网段或形态规格等属性时使用；只读，不创建或修改集群，不要改用列表查询或让调用方重复补填属性。`RefreshOptions` 默认 `Never`，需随栈更新取最新数据时显式设 `Always`。详见[按已知集群 ID 读取单集群详情](knowledge://clouds/aliyun/products/cs/single-cluster-details.md)。 |
| 查询既有集群列表 | `DATASOURCE::CS::KubernetesClusters` | 只有不知道集群 ID 而需按名称、类型、形态或规格定位既有集群时使用；已知 ID 时直接传入。详见[查询既有集群与节点池](knowledge://clouds/aliyun/products/cs/existing-cluster-queries.md)。 |
| 查询单个集群的节点池列表 | `DATASOURCE::CS::ClusterNodePools` | 必须先取得 `ClusterId`；只读查询，不创建或修改节点池，也不是 ASK 的节点信息来源。详见[查询既有集群与节点池](knowledge://clouds/aliyun/products/cs/existing-cluster-queries.md)。 |
| 获取集群 kubeconfig | `DATASOURCE::CS::ClusterUserKubeconfig` | 按集群 ID 查询访问凭证；先确认公网/内网访问路径，凭证敏感，仅在用户明确要求时输出。详见[授权与获取集群访问凭证](knowledge://clouds/aliyun/products/cs/cluster-access-and-authorization.md)。 |
| 保存 Kubernetes 应用编排模板 | `ALIYUN::ACK::Template` | 管理 Kubernetes YAML 编排模板对象，不是创建集群或节点池。详见[管理 ACK 应用编排模板](knowledge://clouds/aliyun/products/cs/ack-orchestration-template.md)。 |
| 向集群部署 Helm 应用 | `ALIYUN::CS::ApplicationDeployment` | 按 Chart 地址向目标集群部署应用；`Type` 仅支持 `helm`，不是 YAML 部署入口；六个属性官方均标注不允许更新，改 Chart 或自定义值不能按原地更新设计；仅经 `Fn::GetAtt` 返回 `TaskId`（部署任务标识，不代表部署成功，不能用 `Ref` 资源自身替代）。详见[部署 Helm 应用与排查配置变更](knowledge://clouds/aliyun/products/cs/application-deployment.md)。 |
| 在 ROS 控制台表单选择既有资源 | 参数级 `AssociationProperty` / `AssociationPropertyMetadata` | 用于选择既有集群、节点池、Kubernetes 版本、实例规格、镜像、密钥对、VPC 与交换机，并支持按参数联动过滤。详见[在控制台选择集群与配套资源](knowledge://clouds/aliyun/products/cs/console-resource-selectors.md)。 |

## 复用、新建与依赖

- 已知集群 ID、VPC ID、交换机 ID、安全组 ID 等时，用参数或既有引用传入，不要为“再确认一次”添加数据源；只有需要按名称、类型、形态或规格定位既有集群时，才使用 `DATASOURCE::CS::KubernetesClusters`。数据源本身也是资源声明，仅在需要时添加。
- 同栈新建集群和节点池时，节点池 `ClusterId` 直接引用集群资源或其 `ClusterId` 返回值即形成隐式依赖；未直接引用时才显式 `DependsOn`。集群 ID 来自模板外参数（既有集群）时，不对模板外资源写 `DependsOn`。
- 需要独立管理节点池数量、规格、磁盘或伸缩配置时，使用独立 `ALIYUN::CS::ClusterNodePool`；节点池随集群一次性创建且不需要独立更新时，才考虑集群内联 `NodePools`。独立资源的节点数是顶层 `Count`，内联定义的期望节点数是 `ScalingGroup.DesiredSize`，两者 schema 不同，不能混用。
- 查询同栈新建的节点池时，查询必须发生在节点池创建之后；未直接引用节点池资源时显式 `DependsOn`。
- 输出 kubeconfig 前确认 API Server 访问路径：公网凭据要求集群已开启公网端点，内网场景取内网凭据；生成模板不表示凭证已取得。

## 影响选择的公共判断

- 各资源类型与数据源的 schema 独立，属性集与返回属性不能跨类型套用；`Fn::GetAtt` 的属性名大小写敏感，资源返回的单数属性（如 `NodePoolId`）与数据源返回的复数属性（如 `NodePoolIds`）不要混用。
- kubeconfig 等凭证类返回值会暴露集群访问能力，只在明确需要时写入输出并控制共享范围。
- 调用方明确给出的资源逻辑 ID、参数名与引用表达式是明确绑定，优先于本库示例写法；不要按资源类型名擅自改名，确需改名时逐项同步核对参数绑定与全部下游 `Ref`/`Fn::GetAtt` 目标，避免输出仍指向旧声明。
- 字段名、嵌套层级、枚举与范围以目标官方 schema 为准；产品文档摘录只给出部分取值时按“常见示例”理解并回查官方完整定义，不得推断为完整枚举或校验白名单。用户指定的取值与官方标注冲突时保留原值并说明差异，是否被云端接受需部署时验证。

## 官方来源

- ACK 产品入口：https://help.aliyun.com/zh/ack/
- `ROS/GetResourceType` 资源元数据：https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype
- 各资源与数据源 schema 链接见对应专题页。
