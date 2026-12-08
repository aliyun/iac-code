# 容器服务 Kubernetes 版（ACK / CS）

阿里云容器服务 Kubernetes 版（ACK）提供托管 Kubernetes 集群：控制面（API Server 等）由阿里云托管运维，工作节点的计算、扩缩与磁盘配置由节点池承担。在 ROS 模板（`ROSTemplateFormatVersion: '2015-09-01'`）中，`ALIYUN::CS::ManagedKubernetesCluster` 声明托管版集群（控制面、集群级网络与组件），`ALIYUN::CS::ClusterNodePool` 声明集群内的节点池（实例规格、磁盘、节点数量与伸缩），二者是不同资源对象，节点级配置不要写回集群资源。`DATASOURCE::CS::*` 数据源只读取信息，不创建或修改云资源。VPC、交换机等网络资源既可以是既有资源（ID 通过参数传入），也可以在模板中新建后引用。典型场景是同一模板新建托管集群并添加节点池，或为既有集群仅添加独立节点池。模板只是资源声明，不代表云端已创建资源、已获取凭证，也不代表库存、权限、部署结果或运行时健康已验证；实例规格、镜像、运行时与网络能力的实际可用性需结合地域、账号和集群版本在部署前确认。

## 资源选型与依赖关系

| 需求 | 资源类型 | 关键输出（Fn::GetAtt） |
| --- | --- | --- |
| 新建托管版集群 | `ALIYUN::CS::ManagedKubernetesCluster` | `ClusterId` |
| 新建 ASK（Serverless）集群 | `ALIYUN::CS::ASKCluster` | `ClusterId`、`TaskId` |
| 用户明确要求使用通用类型创建集群 | `ALIYUN::CS::AnyCluster` | `ClusterId`、`TaskId` |
| 为新建或既有集群添加节点池 | `ALIYUN::CS::ClusterNodePool` | `NodePoolId` |
| 为 RAM 子账号授予集群访问权限 | `ALIYUN::CS::GrantPermissions` | 无（官方返回值 `Fn::GetAtt` 为「无」，输出用 `Ref` 引用资源本身） |
| 获取集群访问凭证（kubeconfig） | `DATASOURCE::CS::ClusterUserKubeconfig` | `ClusterId`、`Config`、`Expiration` |
| 按条件查询既有集群 | `DATASOURCE::CS::KubernetesClusters` | `ClusterIds`、`Clusters` |
| 查询既有集群的节点池列表 | `DATASOURCE::CS::ClusterNodePools` | `NodePoolIds`、`NodePools` |

托管集群优先使用专用类型 `ALIYUN::CS::ManagedKubernetesCluster`。另有通用类型 `ALIYUN::CS::Cluster`，通过 `ClusterType` 选择集群形态（如 `ManagedKubernetes` 表示托管形态）；用户明确指定该类型时按用户指定生成，并查询该类型自身的官方属性表。不同资源类型的属性集与返回值不同，不要把本页约束跨类型套用。

既有资源与新建资源的界限：

- 用户要求复用既有集群、VPC、交换机、安全组、密钥对、镜像、SLS Project 等时，把这些输入声明为 `Parameters` 并用 `Ref` 引用（或经数据源查询取得），不得为它们声明创建资源；只声明用户要求新建的资源。产品资源类型约束仅适用于本次涉及的资源，不据此删除模板中既有的其他非目标资源。
- 既有资源输入的取得方式按已知信息选择：用户已给出资源 ID 或要求以参数传入时，直接声明参数并 `Ref`，不额外声明数据源查询；只给出名称、类型等筛选条件、需要先定位既有集群时，才声明 `DATASOURCE::CS::KubernetesClusters` 查询并从 `ClusterIds`/`Clusters` 取得集群 ID；集群访问凭证经 `DATASOURCE::CS::ClusterUserKubeconfig` 或集群自身返回属性取得，来源按用户指定选择。数据源本身也是资源声明，仅在需要时添加，不为已知 ID 追加多余查询。
- VPC 与交换机属于 VPC 产品资源；同模板新建时按 VPC 产品资源类型声明并引用其输出，具体类型与字段以 VPC 产品官方 schema 为准，本页只约定引用关系。集群的 `VpcId`/`VSwitchIds` 与节点池 `ScalingGroup.VSwitchIds` 引用的交换机必须属于所引用的同一 VPC；通常选用不同可用区的交换机以提高可用性，列表排列顺序按用户要求保留。

依赖规则（新建集群 + 节点池同模板时逐一核对）：

- 节点池的 `Properties.ClusterId` 通过 `Ref` 引用集群资源逻辑 ID，或 `Fn::GetAtt` 取集群资源的 `ClusterId`，引用即形成隐式依赖（官方示例 managed-kubernetes-cluster-case2.yml 即通过 `Ref` 引用集群资源获得集群 ID）；若 `ClusterId` 未直接引用集群资源，必须为节点池显式添加 `DependsOn` 指向集群资源。两种方式至少具备其一，节点池不能脱离集群创建。
- 集群 ID 来自参数（既有集群）时，集群不在本模板内，节点池不需要也不能对其写 `DependsOn`——`DependsOn` 只能指向本模板已声明的资源。
- kubeconfig 数据源的 `ClusterId` 引用新建集群资源时同样形成隐式依赖，无引用时须显式 `DependsOn`。经该数据源输出凭证时，`Outputs` 用 `Fn::GetAtt` 取数据源资源的 `Config`/`Expiration`。
- 节点池也可以用集群属性 `NodePools`（List）内联定义，随集群一次性创建且不允许更新；需要独立生命周期与更新能力（如调整 `Count`、`ScalingGroup`），或用户要求独立节点池资源时，使用独立的 `ALIYUN::CS::ClusterNodePool`，不要用内联 `NodePools` 替代。

节点池引用集群的最短局部结构（占位符）：

```yaml
Properties:
  ClusterId:
    Ref: <集群资源逻辑ID>
```

## 通用生成约束

以下规则适用于生成或修改任何 ROS 业务模板：

- 逻辑 ID 逐字保留：用户明确指定的资源逻辑 ID、参数名、输出名必须逐字保留；`Ref` / `Fn::GetAtt` / `DependsOn` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。用户指定的命名及未授权改动的部分一律保留。
- `Ref` 的合法目标：本模板 `Resources` 中已声明的资源逻辑 ID、`Parameters` 中已声明的参数名、ROS 支持的伪参数（如 `ALIYUN::Region`、`ALIYUN::StackId`、`ALIYUN::NoValue`，完整清单见官方伪参数文档）。
- `Fn::GetAtt` 的合法目标：仅限本模板 `Resources` 中已声明资源（含数据源资源）的合法返回属性，形式为 `[资源逻辑ID, 属性名]`；属性名必须来自官方文档该资源的返回属性列表，且大小写敏感。参数和伪参数不能作为 `Fn::GetAtt` 的被取属性对象。两条规则的目标集合不同，分别核对，不得合并为同一组合法目标。
- 属性补齐边界：仅补充用户明确要求、官方必填或条件必填的属性，不主动补齐可选默认值；用户明确指定的取值、模式或规格（即使等于服务默认值）必须显式写入对应 ROS 属性。本页介绍的可选能力只在用户要求或满足启用条件时写入。该边界同样适用于 `Parameters` 定义：不主动为参数补写 `Default`、取值约束或元数据；用户要求无默认值的参数保持无默认值，用户逐项指定的参数元数据按指定字段和值写入。
- 嵌套层级：属性名、类型、枚举与嵌套路径以目标官方 ROS schema 为准；区分资源 `Properties`、配置对象（如 `ScalingGroup`）与列表项（如 `Addons`、`DataDisks` 的元素），不得凭字段名或 API/SDK 参数推断 ROS 层级。
- 字段查询顺序：任务必需的属性名、类型、枚举、范围与返回属性名按序核对——① 本页与对应细节页（用文件读取工具打开 `knowledge://` 页面即可）及任务随附的离线官方资料已覆盖且未标注版本差异的，直接采用，不必联网复核，来源 URL 仅记录出处；② 未覆盖、标注随版本/地域变化或取值存疑的，查目标资源的官方 ROS 文档（链接见文末官方来源及细节页）；③ 文档仍不明确的，查询 `ROS/GetResourceType` 元数据核实字段名、类型与嵌套层级后再写入；④ 仍无法确认的，在交付说明中说明缺口，不得猜测，不预设未核实的参数值、部署能力或云端执行结果。
- 元数据与文档查询可能出现瞬时故障（服务暂不可用、DNS 解析失败、超时）：短暂等待后重试同一查询一次；仍失败则报告临时故障并改用官方文档页或随附离线资料核对，不要据此判定 API 不受支持，更不要臆造字段值。确定性错误（资源类型名或字段名不存在、请求参数不合法）不是瞬时故障，应先对照官方 schema 修正查询本身，不做无意义重试。
- 凭据安全：`KeyPair` 与 `LoginPassword` 二选一；凭据类输入通过参数引用传入，不硬编码明文密码或 kubeconfig。
- 用户逐项指定的引用表达式、`Conditions`、参数元数据等须逐项核对落实（含指定的函数与操作数顺序）；即使本页示例使用另一种有效写法，也按用户约束输出。
- 最小变更与引用目标替换：用户只要求改某个属性的引用目标或取值时（例如把 `ALIYUN::CS::GrantPermissions` 的 `Permissions` 改为引用另一个已声明的 `Json` 参数），只改这一处表达式，新目标仍须符合上文 `Ref` / `Fn::GetAtt` 各自的合法目标规则；其余参数、资源、输出、条件及其取值与 `NoEcho` 等元数据逐字保留，其他资源对各自参数的引用不动。因替换而不再被引用的参数或条件仍保留声明（与未被引用的 `Conditions` 保留规则一致），除非用户明确要求删除；也不新增用户未要求的参数、资源、条件或输出。替换后按「交付前离线核对清单」重新核对引用可解析与必填属性齐全。
- `Conditions` 与条件化部署（仅在用户要求按条件创建资源或输出时使用）：条件在模板顶层 `Conditions` 段声明（与 `Parameters`、`Resources`、`Outputs` 同级），每项由条件名与条件定义组成，条件名不得重复；条件用 `Fn::Equals`、`Fn::And`、`Fn::Or`、`Fn::Not` 定义。`Fn::Equals` 比较两个任意类型的值并返回 `true`/`false`，用于在 `Conditions` 中定义条件；两个操作数的内容与先后顺序按用户指定逐字写入（例如用户要求第一操作数为 `{"Ref": "<参数名>"}`、第二操作数为指定取值时，不得颠倒、省略或改写）。
- 条件的引用与边界：资源与输出经其定义内的 `Condition` 字段关联条件，属性值中也可用 `Fn::If` 按条件取值；`Condition` 只能引用本模板 `Conditions` 中已声明的条件名。用户要求声明的条件即使暂未被任何资源或输出引用，也须逐项声明并核对，不得省略。条件只决定资源栈执行时是否创建该资源、是否输出该值，不豁免属性约束：条件成立而创建资源时，该资源的必填与条件必填属性仍须齐全。条件判定与资源创建发生在栈执行时，仅生成模板与离线校验不代表已按条件创建任何云端资源（官方来源见文末 Conditions 与 Fn::Equals 条目）。
- 校验边界：模板生成与离线校验（JSON/YAML 可解析、引用可解析、属性符合官方 schema）只证明模板本身正确，不证明云端库存、权限、部署结果或运行时健康。

## ALIYUN::CS::ManagedKubernetesCluster（托管集群）

用途：创建 ACK 托管版集群（控制面由 ACK 托管）。字段明细、Addons 结构与完整返回属性见 [ManagedKubernetesCluster 字段明细](knowledge://clouds/aliyun/products/cs/managed-kubernetes-cluster.md)。

- 必填：`Name`（String，1~63 字符，可含汉字）、`VpcId`（String）、`VSwitchIds`（List）。官方约束允许 `VpcId` 与 `VSwitchIds` 同时留空以自动创建 VPC；复用既有网络时两者必须同时指定，不得只设置其中一个。生成模板时优先显式引用既有或新建 VPC/交换机，只有需求明确允许自动新建网络时才同时留空，自动创建的默认网段以官方文档为准。`VSwitchIds` 通常选用同一 VPC 内不同可用区的交换机。
- `ClusterSpec`：`ack.pro.small`（ACK Pro）/ `ack.standard`（默认，标准版）；不可更新。用户指定 Pro 时显式写入。
- 网络插件二选一，经 `Addons` 列表配置（`Config` 为 String，空配置写 `""`）：Flannel 写 `[{"Name":"flannel","Config":""}]`，需配 `ContainerCidr`（Pod 网段，不得与 VPC 网段及 VPC 内既有集群网段冲突，创建后不可修改）；Terway 写 `[{"Name":"terway-eniip","Config":""}]`，必须配 `PodVswitchIds`——每个节点交换机所在可用区至少提供一个独立 Pod 交换机，Pod 交换机不能与节点交换机相同，官方建议选择网段掩码不大于 19 的交换机。`ServiceCidr` 为 Service 虚拟网段，不得与 VPC 网段及 Pod 网段冲突。
- 节点认证：`KeyPair` 与 `LoginPassword` 二选一；`LoginPassword` 长 8~30 位且须同时包含字母、数字和特殊字符，优先引用密钥对参数。
- `SecurityGroupId` 可绑定既有安全组；留空时由 `IsEnterpriseSecurityGroup` 决定是否新建高级安全组（该开关仅在 `SecurityGroupId` 为空时生效）；安装 Terway 的集群必须使用高级安全组。
- `SnatEntry`（为 VPC 配置出公网 SNAT）与 `EndpointPublicAccess`（API Server 公网端点）是两个独立开关，分别按网络方案判断，互不替代；用户要求开启/关闭时显式写入，默认行为以目标官方 schema 为准。
- 集群标识输出用 `Fn::GetAtt` 的 `ClusterId`；输出集群访问凭证建议使用 `DATASOURCE::CS::ClusterUserKubeconfig` 数据源，以便控制内网/公网凭据与有效期。

## ALIYUN::CS::ClusterNodePool（节点池）

用途：为指定集群创建一个节点池，管理节点的计算、磁盘与数量。字段明细、计费条件字段与完整约束见 [ClusterNodePool 字段明细](knowledge://clouds/aliyun/products/cs/cluster-node-pool.md)。

- 必填：`ClusterId`（String，不可更新；引用既有集群参数或本模板集群资源）、`ScalingGroup`（Map）。`ScalingGroup` 内必填 `SystemDiskSize`（Integer，40~500，单位 GiB，范围随版本可能变化，超出时查目标 schema）与 `VSwitchIds`（List）。
- 节点池交换机属性官方拼写为 `VSwitchIds`（大写 S），不要写成 `VswitchIds` 等变体，也不能按 API/SDK 参数（如 `vswitch_ids`）推断 ROS 属性名；集群侧的 Pod 交换机属性则拼作 `PodVswitchIds`，各以自身官方 schema 为准。
- 节点数量用顶层 `Count`（Integer，可更新）；本资源属性表无 `DesiredSize`（集群内联 `NodePools` 的 `ScalingGroup` 才使用 `DesiredSize`，属不同 schema，不得混用）。节点池名称用 `NodePoolInfo.Name`（提供 `NodePoolInfo` 时 `Name` 必填）。
- `ScalingGroup.InstanceTypes` 是 List，唯一规格即单元素列表；`ScalingGroup.InstanceChargeType` 取 `PostPaid`（按量付费，默认）或 `PrePaid`（包年包月）。`PrePaid` 时需指定 `PeriodUnit`；`AutoRenew` 仅 `PrePaid` 生效，`AutoRenew=true` 时 `AutoRenewPeriod` 条件必填；`Period` 的官方中文措辞描述为自动续费周期，与 `AutoRenewPeriod` 存在重叠，使用前按目标官方 schema 核实（见细节页）。
- `ScalingGroup.SystemDiskCategory`：`cloud_efficiency`（默认）/ `cloud_ssd` / `cloud_essd` / `cloud` / `ephemeral_ssd`，可用性随地域与实例规格变化；`ScalingGroup.ImageId` 指定自定义镜像，默认使用系统镜像；`ScalingGroup.KeyPair` 与 `ScalingGroup.LoginPassword` 二选一（托管节点池仅支持 `KeyPair`）。
- `ScalingGroup.InternetMaxBandwidthOut`：官方 ROS 文档标注取值范围 1~100 Mbit/s；用户明确指定超出该范围的值时逐字写入并在交付说明注明与文档的差异，不擅自改写，处理规则见细节页。
- 指定 `KubernetesConfig` 时需提供 `Runtime` 与 `RuntimeVersion`，取值须与集群版本兼容。
- 节点池标识输出用 `Fn::GetAtt` 的 `NodePoolId`。

## ALIYUN::CS::ASKCluster（ASK / Serverless 集群）

用途：创建 ASK（ACK Serverless）集群。ASK 为 Serverless 形态，不管理 ECS 工作节点，也不需要节点池，与「`ALIYUN::CS::ManagedKubernetesCluster` + `ALIYUN::CS::ClusterNodePool`」的托管集群组合是不同的资源选型。本资源的属性集、条件约束与返回属性和 `ManagedKubernetesCluster` 不同，属不同 schema，不得跨类型套用：本资源官方属性表未列出 `ContainerCidr`、`PodVswitchIds`、`KeyPair`、`LoginPassword` 及内联 `NodePools` 等托管集群字段，网络插件、节点认证与内联节点池等约束不得搬用；任务需要未覆盖字段时先查本类型官方 schema（链接见文末官方来源）。查询既有 ASK 集群时，`DATASOURCE::CS::KubernetesClusters` 的 `ClusterType`/`Profile` 取值取决于创建时指定的类型（见下文数据源一节）。字段明细、全部可选属性与返回属性说明见 [ASKCluster 字段明细](knowledge://clouds/aliyun/products/cs/ask-cluster.md)。以下约束依据官方 ROS 资源文档核对。

必填与网络条件：

- `Name`（String，必填）：集群名称，可含大小写英文字母、汉字、数字和短划线（-）；完整长度约束以官方文档为准。官方属性表中 `ClusterSpec`、`VpcId`、`VSwitchIds` 均为可选。
- `VpcId`（String，可选）与 `VSwitchIds`（List，可选）：复用既有网络时两者必须同时指定，不得只设置其中一个；`VSwitchIds` 列表长度 1~3（官方约束 Min 1 / Max 3），引用的交换机必须属于 `VpcId` 所指的同一 VPC，通常选用不同可用区的交换机。`VSwitchIds` 留空时系统自动创建交换机；生成模板时优先显式引用既有或新建网络资源，只有需求明确允许自动新建网络时才同时留空，完整配对与自动创建约束以目标官方 schema 为准。

规格与环境条件（仅在用户要求或满足启用条件时写入，不主动补齐可选默认值）：

- `ClusterSpec`（String，可选）：`ack.pro.small`（专业版，ACK Pro）/ `ack.standard`（标准版）。用户指定规格时即使等于服务默认值也显式写入，默认取值以目标官方 schema 为准。
- `ServiceCidr`（String，可选）：Service 网段，不得与 VPC 网段及容器网段冲突；未指定时的默认行为以官方 schema 为准。
- `SnatEntry`（Boolean，可选）：是否为网络配置出公网 SNAT。VPC 已具备公网访问能力时设 `false`；既有 VPC 无法访问公网、需要公网出站时设 `true`。`EndpointPublicAccess`（Boolean，可选）控制 API Server 公网端点（`true` 开放，`false` 不开放）；两者是独立开关，分别按网络方案判断，互不替代。
- `EncryptionProviderKey`（String，可选）：KMS 托管密钥 ID，用于加密数据盘；仅专业版集群（`ClusterSpec` 为 `ack.pro.small`）可用。
- `IpStack`（String，可选）：`ipv4`（单栈，默认）/ `ipv6`（双栈）。
- `ServiceDiscoveryTypes`（List，可选）：集群内服务发现方式，列表长度 1~2（官方约束 Min 1 / Max 2），取值含 `CoreDNS`（Kubernetes 原生标准服务发现），完整枚举以官方文档为准。`PrivateZone`（Boolean，可选）是另一个独立开关，控制是否启用 PrivateZone 服务发现。
- 其他可选属性（`Addons`、`KubernetesVersion`、`SecurityGroupId`、`ResourceGroupId`、`ZoneId`、`TimeZone`、`Tags`、`MaintenanceWindow`、`DeletionProtection`、`DeleteOptions`（仅删除资源时生效）等）的类型与启用条件见细节页；嵌套结构不得凭字段名或 API/SDK 参数推断，使用前查官方 schema。

返回属性（`Fn::GetAtt`，大小写与拼写敏感，官方列表共 11 项）：`APIServerSLBId`、`ClusterId`、`DefaultUserKubeConfig`、`IngressSLBId`、`Nodes`、`PrivateUserKubConfig`、`ScalingConfigurationId`、`ScalingGroupId`、`ScalingRuleId`、`TaskId`、`WorkerRamRoleName`。集群标识用 `ClusterId`；`TaskId` 为集群创建任务 ID，可用于输出创建任务标识。注意内网凭证属性的官方拼写为 `PrivateUserKubConfig`（无 e），与 `DefaultUserKubeConfig` 不同，不要自行“更正”为 `PrivateUserKubeConfig`。kubeconfig 类返回值（`DefaultUserKubeConfig`、`PrivateUserKubConfig`）属敏感凭证，仅在用户明确要求时写入 `Outputs` 并控制共享范围。

### 用 ROS 模板创建 ASK 集群（完整 JSON 示例）

适用场景：复用既有 VPC 与交换机创建一个 ASK 集群，集群名称、规格与网络信息全部由调用方通过参数提供（不设 `Default`）。模板仅声明一个 `ALIYUN::CS::ASKCluster` 资源（逻辑 ID `Primary`），明示其 `Properties`，仅使用下列参数、属性与输出。输入说明：

- `PrimaryName`（String）：集群名称，经 `Ref` 写入 `Name`。
- `PrimaryClusterSpec`（String）：集群规格，经 `Ref` 写入 `ClusterSpec`，取值 `ack.pro.small` / `ack.standard`，由调用方提供。
- `PrimaryVSwitchIds`（Json，`NoEcho: true`）：交换机 ID 的 JSON 数组，经 `Ref` 写入 `VSwitchIds`（1~3 个，须与 `PrimaryVpcId` 所指 VPC 相同）；按要求为该参数设置 `NoEcho: true`，查询资源栈参数时不回显其取值。
- `PrimaryVpcId`（String）：既有 VPC ID，经 `Ref` 写入 `VpcId`。

输出 `PrimaryResult` 通过 `{"Fn::GetAtt": ["Primary", "TaskId"]}` 取资源返回属性 `TaskId`；`Fn::GetAtt` 的被取属性对象是已声明资源 `Primary`，参数与伪参数不能充当该对象。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "PrimaryClusterSpec": {"Type": "String"},
    "PrimaryName": {"Type": "String"},
    "PrimaryVSwitchIds": {"Type": "Json", "NoEcho": true},
    "PrimaryVpcId": {"Type": "String"}
  },
  "Resources": {
    "Primary": {
      "Type": "ALIYUN::CS::ASKCluster",
      "Properties": {
        "ClusterSpec": {"Ref": "PrimaryClusterSpec"},
        "Name": {"Ref": "PrimaryName"},
        "VSwitchIds": {"Ref": "PrimaryVSwitchIds"},
        "VpcId": {"Ref": "PrimaryVpcId"}
      }
    }
  },
  "Outputs": {
    "PrimaryResult": {
      "Value": {"Fn::GetAtt": ["Primary", "TaskId"]}
    }
  }
}
```

资源逻辑 ID `Primary`、各参数名与输出名 `PrimaryResult` 按任务要求逐字使用；复用到其他任务时，逻辑 ID、参数名与输出名以用户指定为准逐字保留，不得改名、添加后缀或沿用示例名称替代。本示例只证明模板结构与引用关系正确（JSON 可解析、引用可解析）；交换机与 VPC 的归属、网段冲突、账号权限、库存与部署结果需在部署前结合真实环境确认，不在模板生成与离线校验的验证范围内，也不代表云端已创建集群。

## ALIYUN::CS::AnyCluster（通用集群，用户明确指定时使用）

用途与适用条件：ACK 的通用集群资源类型。仅在用户明确要求使用 `ALIYUN::CS::AnyCluster` 创建集群时选用该类型，并按用户指定生成；托管版、ASK 等形态在未指定通用类型时仍按上文选型优先使用专用类型。集群形态与部署模式由 `ClusterConfig` 的内容决定，支持的部署模式与适用环境条件以该类型官方 schema 为准，不预设未核实的部署能力或云端执行结果。本资源不在 `Properties` 顶层铺开集群字段，而是以 `ClusterConfig` 承载完整集群配置；与 `ALIYUN::CS::ManagedKubernetesCluster`、`ALIYUN::CS::ASKCluster`、`ALIYUN::CS::ClusterNodePool` 属不同 schema，专用类型的顶层属性写法与条件约束不得直接套用到本资源。以下约束依据官方 ROS 资源文档与随附离线属性摘要核对（链接见文末官方来源）。

必填属性与网络配置：

- `ClusterConfig`（Map，必填）：集群配置对象，是随附离线官方资料核实到的本类型必填属性。网络属性（VPC、交换机、容器网段等）与其他部署模式字段位于 `ClusterConfig` 内部，而不是资源 `Properties` 的顶层同级属性；其内部键名、类型、枚举、嵌套层级与各集群形态的条件必填项未在随附资料中逐项列出，使用前按「字段查询顺序」查本类型官方文档或 `ROS/GetResourceType` 元数据核实。不得凭其他 CS 资源类型的顶层属性（如 `VpcId`、`VSwitchIds`、`Addons`、`ContainerCidr`）或 CreateCluster 等 API/SDK 参数推断 `ClusterConfig` 的内部结构，也不得把托管/ASK 集群的顶层网络属性直接写成本类型的顶层属性。离线资料未覆盖的内部字段在任务需要时先查官方 schema，无法确认时在交付说明中说明缺口，不预设未核实的参数值或部署结论。
- 其他部署模式的条件必选项依据对应资源定义核对；属性补齐边界与「通用生成约束」一致：仅补充用户明确要求、官方必填或条件必填的属性，可选属性仅在用户要求或条件满足时写入，不主动补齐可选默认值。用户要求整体以参数引用 `ClusterConfig` 时，`Properties` 只写 `ClusterConfig` 一个属性，不主动展开其内部字段或替调用方补值。
- 凭据安全：集群配置中如含密码、kubeconfig 等敏感内容，经参数引用传入，不硬编码明文；参数的 `NoEcho` 等元数据按用户明确要求写入，不主动追加。

返回属性（`Fn::GetAtt`，大小写与拼写敏感，官方列表共 11 项）：`APIServerSLBId`、`ClusterId`、`DefaultUserKubeConfig`、`IngressSLBId`、`Nodes`、`PrivateUserKubConfig`、`ScalingConfigurationId`、`ScalingGroupId`、`ScalingRuleId`、`TaskId`、`WorkerRamRoleName`。集群标识用 `ClusterId`；`TaskId` 为集群创建任务 ID，可用于输出创建任务标识。注意内网凭证属性的官方拼写为 `PrivateUserKubConfig`（无 e），与 `DefaultUserKubeConfig` 不同，不要自行“更正”为 `PrivateUserKubeConfig`。kubeconfig 类返回值（`DefaultUserKubeConfig`、`PrivateUserKubConfig`）属敏感凭证，仅在用户明确要求时写入 `Outputs` 并控制共享范围。

输出属性的引用检查方式（逐项核对）：① `Fn::GetAtt` 的第一个元素是本模板 `Resources` 中已声明的资源逻辑 ID，且该资源类型为 `ALIYUN::CS::AnyCluster`；② 第二个元素在上述官方返回列表内且大小写一致（如 `TaskId`）；③ 参数与伪参数不能作为被取属性的对象——`Ref` 的合法目标（已声明资源、已声明参数或支持的伪参数）与 `Fn::GetAtt` 的合法目标集合不同，按「通用生成约束」分别核对，不得合并为同一组合法目标。实际属性值在资源栈执行时才产生，模板生成与离线校验不代表已创建集群或已取得任何返回值。

条件化创建（仅在用户要求时）：用户要求按环境或其他条件决定是否创建本集群、是否输出结果时，按「通用生成约束」在顶层 `Conditions` 声明条件，并在资源与输出定义内写 `Condition` 指向已声明的条件名；条件名、判定函数、操作数顺序与判定取值均以用户指定为准，本页不预设环境取值、部署模式或条件命名。条件成立而创建集群时，`ClusterConfig` 仍为必填，其内部字段仍按目标集群形态的官方 schema 核对；条件不成立时该资源不创建，`Fn::GetAtt` 的静态引用核对仍按上述方式逐项进行，实际返回值在资源栈执行时才产生。

### 用 ROS 模板创建 AnyCluster 集群（完整 JSON 示例）

适用场景：用户明确要求使用 `ALIYUN::CS::AnyCluster`（逻辑 ID `Primary`），完整集群配置由调用方通过一个 `Json` 参数提供（不设 `Default`），模板不预设配置内容。模板仅声明该资源，明示其 `Properties`，仅使用下列参数、属性与输出。输入说明：

- `PrimaryClusterConfig`（`Json`，`NoEcho: true`，无 `Default`）：完整集群配置 JSON 对象，经 `{"Ref": "PrimaryClusterConfig"}` 写入必填属性 `ClusterConfig`；按要求为该参数设置 `NoEcho: true`，查询资源栈参数时不回显其取值。配置对象的内部字段由调用方按目标集群形态的官方 schema 提供并核对，所有参数由调用方提供，本示例不预设任何未核实的内部键名或取值。

输出 `PrimaryResult` 通过 `{"Fn::GetAtt": ["Primary", "TaskId"]}` 取资源返回属性 `TaskId`；被取属性对象是已声明资源 `Primary`，`TaskId` 在上述官方返回列表内，参数与伪参数不能充当该对象。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "PrimaryClusterConfig": {"Type": "Json", "NoEcho": true}
  },
  "Resources": {
    "Primary": {
      "Type": "ALIYUN::CS::AnyCluster",
      "Properties": {
        "ClusterConfig": {"Ref": "PrimaryClusterConfig"}
      }
    }
  },
  "Outputs": {
    "PrimaryResult": {
      "Value": {"Fn::GetAtt": ["Primary", "TaskId"]}
    }
  }
}
```

资源逻辑 ID `Primary`、参数名 `PrimaryClusterConfig` 与输出名 `PrimaryResult` 按任务要求逐字使用；复用到其他任务时，逻辑 ID、参数名与输出名以用户指定为准逐字保留（见「通用生成约束」），不得改名、添加后缀或用示例名称替代。本示例只证明模板结构与引用关系正确（JSON 可解析、引用可解析）；`ClusterConfig` 内部字段的有效性、网络归属与网段冲突、账号权限、库存与部署结果需在部署前结合真实环境确认，不在模板生成与离线校验的验证范围内，也不代表云端已创建集群。

## ALIYUN::CS::GrantPermissions（为 RAM 用户授予集群访问权限）

用途与适用条件：为指定 RAM 用户（子账号）授予 ACK 集群的访问权限，按预置角色或自定义 ClusterRole 授权。典型场景：模板中已有 `ALIYUN::CS::ASKCluster` 或 `ALIYUN::CS::ManagedKubernetesCluster` 新建的集群（或既有集群 ID 经参数传入），需要为 RAM 子账号追加集群访问权限——此时以最小变更仅在 `Resources` 中新增本资源（及用户明确要求的参数与输出），引用既有集群；既有集群等资源的字段、取值、逻辑 ID 与引用关系一律保持不变，也不得因本资源的约束删改模板中既有的其他非目标资源。本资源只做授权声明，不创建、修改或删除集群，与集群资源属不同资源类型、不同 schema，属性集与返回列表不得跨类型套用。以下约束依据官方 ROS 资源文档与随附离线属性摘要核对（链接见文末官方来源）。

属性（相对本资源 `Properties`，本类型仅以下两个属性，均必填、允许更新）：

- `Permissions`（List，必填）：授予 RAM 用户的权限列表；随附离线属性摘要（`ROS/GetResourceType`）标注列表长度 0~20（Min 0 / Max 20）。每个列表项描述一条授权，内部字段见下表。用户要求整体经 `Json` 参数 `Ref` 传入时，`Permissions` 直接写 `{"Ref": "<参数名>"}`，列表内容由调用方提供并核对，模板不替调用方展开或补值，也不预设授权内容。
- `UserId`（String，必填）：被授权 RAM 用户（子账号）的 ID，可 `Ref` 引用已声明参数或按用户给定值写入，不得猜测或虚构账号 ID。文档措辞差异：官方中文页描述为「RAM角色的 ID」，随附离线摘要描述为 The ID of the RAM user，两者不一致；是否按 RAM 角色授权由列表项 `IsRamRole` 控制，涉及 RAM 角色授权时按目标官方 schema 核实后再写入，不臆测取值。

`Permissions` 列表项字段（属列表元素内部，不是资源 `Properties` 顶层属性，不得上提或凭字段名、API/SDK 参数推断层级）：

| 字段 | 类型 | 必填 | 说明与约束 |
| --- | --- | --- | --- |
| `ClusterId` | String | 是 | 授权目标集群 ID；`RoleType` 为 `all-clusters` 时传空字符串。目标集群在本模板新建时，可 `Ref` 集群资源逻辑 ID 或 `Fn::GetAtt` 取其 `ClusterId`（属性名须在对应集群类型的官方返回列表内，见上文各集群一节；引用即形成隐式依赖，无需再写 `DependsOn`）；集群已存在且 ID 经参数传入时，`Ref` 已声明参数，不为既有集群声明创建资源，也不对模板外资源写 `DependsOn` |
| `RoleName` | String | 是 | 预置角色名：`admin`（管理员）/ `ops`（运维人员）/ `dev`（开发人员）/ `restricted`（受限用户），或自定义的 ClusterRole 名称 |
| `RoleType` | String | 是 | 授权类型：`cluster`（集群维度）/ `namespace`（命名空间维度）/ `all-clusters`（所有集群维度） |
| `IsCustom` | Boolean | 否 | 该授权是否为自定义授权：`true` 自定义授权 / `false` 非自定义授权 |
| `IsRamRole` | Boolean | 否 | 是否是 RAM 角色授权：`true` 是 / `false` 否 |
| `Namespace` | String | 否 | 命名空间名称；集群维度授权时默认为空 |

可选字段仅在用户要求或条件满足时写入，不主动补齐默认值；`RoleType` 为 `namespace` 时的命名空间取值等条件约束以目标官方 schema 为准。

写法选用（按列表项 `ClusterId` 的来源决定；`Permissions` 整体二选一：要么整体 `Ref` 参数，要么在模板内写内联列表）：

- 集群 ID 由调用方在参数取值中直接给出（既有集群 ID，或调用方已知的集群 ID）时，`Permissions` 整体经 `Json` 参数 `Ref` 传入，模板只写 `{"Ref": "<参数名>"}`，列表内容由调用方按上表提供并核对；下文完整示例即这种写法。
- 需要让列表项的 `ClusterId` 引用同模板已声明的集群资源（如 `ALIYUN::CS::ASKCluster`、`ALIYUN::CS::ManagedKubernetesCluster`）时，把该列表项写在资源 `Properties.Permissions` 的内联列表中，使 `Ref` / `Fn::GetAtt` 出现在模板正文里，形如 `{"ClusterId": {"Ref": "<集群资源逻辑ID>"}, "RoleName": "<预置角色名或自定义 ClusterRole 名>", "RoleType": "<授权类型>"}`（占位符按用户指定与上表取值填写）。模板函数写在模板正文的资源属性中；参数取值由调用方提供，不作为书写模板函数的位置。其余列表项字段仍按上表核对，用户未要求的可选字段不补。

输出：官方文档本类型的返回值 `Fn::GetAtt` 为「无」，即没有可用的 `Fn::GetAtt` 返回属性；不得按其他 CS 资源的惯例臆造 `ClusterId`、`PermissionId` 之类返回属性名，也不得把 `ASKCluster`、`ManagedKubernetesCluster` 等类型的返回列表套用到本资源。需要输出时按任务要求用 `{"Ref": "<本资源逻辑ID>"}` 引用资源本身；`Ref` 的目标是已声明资源，符合「通用生成约束」中 `Ref` 的合法目标规则。任务确需其他返回属性时，先按「字段查询顺序」查本类型官方 schema 或 `ROS/GetResourceType` 核实。

校验边界：模板生成与离线校验只证明模板结构与引用关系正确，不代表云端授权已生效；RAM 用户是否存在、授权内容是否合法以及操作账号是否具备授权权限，需在部署前结合真实环境确认。

### 用 ROS 模板为 RAM 子账号授予集群访问权限（完整 JSON 示例）

适用场景：为 RAM 子账号授予集群访问权限，权限列表与被授权用户 ID 全部由调用方通过参数提供（均不设 `Default`）。模板仅声明一个 `ALIYUN::CS::GrantPermissions` 资源（逻辑 ID `Primary`），明示其 `Properties`，仅使用下列参数、属性与输出。输入说明：

- `PrimaryPermissions`（Json，`NoEcho: true`）：权限列表的 JSON 数组，经 `{"Ref": "PrimaryPermissions"}` 写入必填属性 `Permissions`；列表项字段（`ClusterId`、`RoleName`、`RoleType` 等）由调用方按上表提供，其中 `ClusterId` 指向要授权的集群。按要求为该参数设置 `NoEcho: true`，查询资源栈参数时不回显其取值。
- `PrimaryUserId`（String）：被授权 RAM 子账号的 ID，经 `{"Ref": "PrimaryUserId"}` 写入必填属性 `UserId`。

输出 `PrimaryResult` 按任务要求使用 `{"Ref": "Primary"}` 引用已声明资源 `Primary`；本类型官方返回值 `Fn::GetAtt` 为「无」，不得改用臆造的返回属性名。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "PrimaryPermissions": {"Type": "Json", "NoEcho": true},
    "PrimaryUserId": {"Type": "String"}
  },
  "Resources": {
    "Primary": {
      "Type": "ALIYUN::CS::GrantPermissions",
      "Properties": {
        "Permissions": {"Ref": "PrimaryPermissions"},
        "UserId": {"Ref": "PrimaryUserId"}
      }
    }
  },
  "Outputs": {
    "PrimaryResult": {
      "Value": {"Ref": "Primary"}
    }
  }
}
```

资源逻辑 ID `Primary`、参数名 `PrimaryPermissions`/`PrimaryUserId` 与输出名 `PrimaryResult` 按本示例要求逐字使用；复用到其他任务时，逻辑 ID、参数名与输出名以用户指定为准逐字保留（见「通用生成约束」），不得改名、添加后缀或用示例名称替代。在既有集群模板上应用本写法时，仅新增授权资源及其参数、输出，并把权限列表中的集群 ID 指向既有集群（参数 `Ref` 或同模板集群资源引用），既有 `ASKCluster`、`ManagedKubernetesCluster` 等资源的字段与取值保持不变。本示例只证明模板结构与引用关系正确（JSON 可解析、引用可解析）；RAM 用户是否存在、授权能否生效与账号权限需在资源栈执行时结合真实环境确认，不在模板生成与离线校验的验证范围内，也不代表云端已授予任何权限。

## 数据源

### DATASOURCE::CS::ClusterUserKubeconfig（集群访问凭证）

用途：按集群 ID 查询该集群的 kubeconfig，常用于在 `Outputs` 中输出集群访问凭证的引用。只读，不创建资源。

| 属性 | 类型 | 必填 | 说明与约束 |
| --- | --- | --- | --- |
| `ClusterId` | String | 是 | 集群 ID；`Ref` 既有集群参数或本模板集群资源，也可 `Fn::GetAtt` 取集群资源的 `ClusterId` |
| `PrivateIpAddress` | Boolean | 否 | `true` 仅取内网连接 kubeconfig；`false`（默认）仅取公网连接 kubeconfig |
| `TemporaryDurationMinutes` | Integer | 否 | 临时 kubeconfig 有效期，单位分钟，取值 15~4320；不指定时由系统确定有效期，实际过期时间经 `Expiration` 返回 |
| `RefreshOptions` | String | 否 | 栈更新时刷新策略：`Never`（默认，不刷新）/ `Always`（刷新） |

返回属性（`Fn::GetAtt`）：`ClusterId`（集群 ID）、`Config`（kubeconfig 内容）、`Expiration`（过期时间，RFC 3339 格式 UTC）。输出凭证的最短局部结构（占位符）：

```json
"Outputs": {
  "<输出名>": {
    "Value": {"Fn::GetAtt": ["<kubeconfig数据源逻辑ID>", "Config"]}
  }
}
```

注意：kubeconfig 属于敏感凭证，写入 `Outputs` 会随资源栈输出暴露，仅在用户明确要求时输出，并控制共享范围，避免写入日志或公开渠道。选择公网凭据（`PrivateIpAddress=false`，默认）时应确认集群已开启 API Server 公网端点（`EndpointPublicAccess`）；集群未开启公网端点或内网访问场景应设 `PrivateIpAddress=true` 取内网凭据。数据源查询发生在栈执行时，仅生成模板不得声称已获取凭证。

### DATASOURCE::CS::KubernetesClusters（集群列表查询）

用途：按过滤条件查询既有 ACK 集群列表，用于引用既有集群而不新建。只读，全部属性均为可选过滤项（String，可更新），且仅有以下五个过滤属性；没有 `Ids` / `NameRegex` 之类属性，不要按其他数据源的惯例臆造过滤字段。

| 属性 | 类型 | 说明与约束 |
| --- | --- | --- |
| `ClusterType` | String | `Kubernetes`（专有版）/ `ManagedKubernetes`（托管版，含 Serverless、边缘）/ `Ask`（Serverless）/ `ExternalKubernetes`（注册集群）；查询 Serverless 集群时取值取决于创建时指定的类型 |
| `ClusterSpec` | String | 仅 `ClusterType` 为 `ManagedKubernetes` 时区分规格：`ack.pro.small` / `ack.standard`；留空（默认）不按规格过滤 |
| `Profile` | String | 仅 `ClusterType` 为 `ManagedKubernetes` 时区分形态：`Default` / `Serverless` / `Edge`；留空（默认）不按形态过滤 |
| `Name` | String | 集群名过滤：1~63 字符，可含数字、汉字、英文字母、短划线（-），不能以短划线开头 |
| `RefreshOptions` | String | `Never`（默认）/ `Always`，同上 |

返回属性（`Fn::GetAtt`）：

- `ClusterIds`（List）：集群 ID 列表；可配合 `Fn::Select` 取出单个集群 ID 供后续引用。
- `Clusters`（List）：集群详情列表，元素含 `ClusterId`、`Name`、`RegionId`、`State`、`ClusterType`、`ClusterSpec`、`Profile`、`VpcId`、`VSwitchId`、`SecurityGroupId`、`CurrentVersion`、`DeletionProtection` 等字段，完整字段以官方文档为准。
- 该数据源没有 `Names` 返回值；不得对未在官方文档列出的属性使用 `Fn::GetAtt`。如需按 ID 查询单个集群详情，先查官方数据源列表确认对应类型与字段，不要凭惯例臆造类型名。

### DATASOURCE::CS::ClusterNodePools（集群节点池列表查询）

用途：按集群 ID 查询该集群下已有节点池的列表，用于核对或输出既有 ACK 集群当前的节点池 ID 与详情。典型场景：目标 ACK 集群已存在（不在本模板新建），在为其新增节点池、引用既有节点池或输出节点池清单前，先取得其节点池 ID 与详情。只读，不创建、修改或删除节点池；创建与管理节点池仍用 `ALIYUN::CS::ClusterNodePool`（见上文，字段明细见 [ClusterNodePool 字段明细](knowledge://clouds/aliyun/products/cs/cluster-node-pool.md)），二者是不同资源类型，属性集与返回结构不得混用。与 `DATASOURCE::CS::KubernetesClusters`（查集群列表）也不同：本数据源必须提供 `ClusterId`，查询范围限定在单个集群内。本数据源适用于以节点池管理工作节点的 ACK 集群；ASK（Serverless）形态不管理 ECS 工作节点、不需要节点池（见上文 ASKCluster 一节），不要把该查询当作 ASK 的节点信息来源。

查询前提与取值顺序：

- 目标集群必须已存在且其 ID 可取得：用户已给出集群 ID 或要求以参数传入时，直接声明 String 参数并 `Ref`，不追加多余的集群查询；只给出名称等筛选条件、需要先定位集群时，先经 `DATASOURCE::CS::KubernetesClusters` 查得集群 ID 再引用其结果，不臆造集群 ID；同模板新建集群时，`Ref` 集群资源逻辑 ID 或 `Fn::GetAtt` 取其 `ClusterId`，引用即形成隐式依赖，未直接引用时须显式 `DependsOn` 指向集群资源（`DependsOn` 只能指向本模板已声明资源）。集群 ID 来自参数（既有集群）时，集群不在本模板内，不需要也不能对其写 `DependsOn`。
- 查询需覆盖同模板新建的节点池时，查询必须发生在节点池创建之后：未直接引用节点池资源时，须显式 `DependsOn` 指向相应节点池资源。
- 查询发生在资源栈执行时：仅生成模板与离线校验不代表已取得节点池列表，不得预设节点池数量、状态或具体 ID 等云端结果。

属性（相对 `Properties`，官方属性表仅以下两项，不要按其他数据源惯例臆造 `Ids` / `NameRegex` 之类过滤字段）：

| 属性 | 类型 | 必填 | 说明与约束 |
| --- | --- | --- | --- |
| `ClusterId` | String | 是 | 待查询集群的 ID；`Ref` 既有集群参数或本模板集群资源，也可 `Fn::GetAtt` 取集群资源的 `ClusterId` |
| `RefreshOptions` | String | 否 | 栈更新时数据源刷新策略：`Never`（不刷新）/ `Always`（刷新）；仅在用户明确要求时写入，不主动补齐默认值，默认行为以目标官方 schema 为准 |

返回属性（`Fn::GetAtt`，大小写敏感，官方返回列表共两项）：

- `NodePoolIds`（List）：该集群下节点池 ID 列表；可配合 `Fn::Select` 取出单个节点池 ID 供后续引用。
- `NodePools`（List）：节点池详情列表。元素的嵌套字段本页未逐项列出；需要具体详情字段时，按「字段查询顺序」查官方数据源文档或 `ROS/GetResourceType` 核实字段名与层级后再引用，不得凭 `ALIYUN::CS::ClusterNodePool` 的 `Properties` 或 API/SDK 参数推断数据源返回结构。
- 不得对官方文档未列出的返回属性（如单数形式 `NodePoolId` 或 `Names`）使用 `Fn::GetAtt`；单数 `NodePoolId` 是 `ALIYUN::CS::ClusterNodePool` 资源的返回属性，属不同 schema。

输出核对方式：先静态核对 `ClusterId` 的引用可解析（目标为已声明参数或资源）、`Fn::GetAtt` 的被取资源已在本模板声明且属性名在 `NodePoolIds`/`NodePools` 之内；实际取值在栈执行时才产生。部署后如需核对查询内容，将栈输出与集群详情页或节点池列表 API 的实际返回对照确认；该步属真实环境确认，不在模板生成与离线校验的验证范围内。

#### 查询既有集群的节点池列表（完整 JSON 示例）

适用场景：集群已存在，集群 ID 由调用方通过参数提供（不设 `Default`），查询该集群的节点池 ID 列表并输出。模板仅声明一个 `DATASOURCE::CS::ClusterNodePools` 数据源资源（逻辑 ID `Primary`），明示其 `Properties`，仅使用下列参数、属性与输出。输入说明：

- `PrimaryClusterId`（String）：既有 ACK 集群的 ID，经 `Ref` 写入 `ClusterId`，由调用方提供。

输出 `PrimaryResult` 通过 `{"Fn::GetAtt": ["Primary", "NodePoolIds"]}` 取数据源返回属性 `NodePoolIds`；`Fn::GetAtt` 的被取属性对象是已声明的数据源资源 `Primary`，参数与伪参数不能充当该对象。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "PrimaryClusterId": {"Type": "String"}
  },
  "Resources": {
    "Primary": {
      "Type": "DATASOURCE::CS::ClusterNodePools",
      "Properties": {
        "ClusterId": {"Ref": "PrimaryClusterId"}
      }
    }
  },
  "Outputs": {
    "PrimaryResult": {
      "Value": {"Fn::GetAtt": ["Primary", "NodePoolIds"]}
    }
  }
}
```

资源逻辑 ID `Primary`、参数名 `PrimaryClusterId` 与输出名 `PrimaryResult` 按本示例要求逐字使用；复用到其他任务时，逻辑 ID、参数名与输出名以用户指定为准逐字保留（见「通用生成约束」），不得改名、添加后缀或沿用示例名称替代。本示例只证明模板结构与引用关系正确（JSON 可解析、引用可解析）；集群是否存在、账号权限与节点池列表的实际内容需在资源栈执行时结合真实环境确认，不代表已取得任何云端查询结果。

## 控制台选择器元数据（AssociationProperty）

`AssociationProperty` 与 `AssociationPropertyMetadata` 写在 `Parameters` 下对应参数定义内（与 `Type` 同级），用于控制台关联选择既有资源；只按用户明确指定的字段和值填写，不主动追加未要求的元数据，用户明确指定的选择器取值逐字写入。联动筛选（如按 VPC、可用区过滤交换机）通过 `AssociationPropertyMetadata` 中的固定值或 `${参数名}` 变量引用其他参数实现。已对照官方取值表核实的常用值：

| AssociationProperty 取值 | 用途 | 常用 AssociationPropertyMetadata |
| --- | --- | --- |
| `ALIYUN::CS::Cluster::ClusterId` | 选择既有 ACK 集群 ID | `RegionId`、`ClusterState`（running/initial/unavailable/all） |
| `ALIYUN::CS::Cluster::ClusterNodePool` | 选择集群节点池 | `ClusterId`（可用 `${参数名}` 关联集群参数） |
| `ALIYUN::CS::Cluster::KubernetesVersion` | 选择 Kubernetes 版本 | `AutoSelectLastest`（官方拼写） |
| `ALIYUN::CS::ManagedKubernetesCluster::ServiceCidr` | 查询托管集群 Service 网段建议 | `RegionId`、`VpcId` |
| `ALIYUN::ECS::Instance::InstanceType` | 选择 ECS 实例规格 | `RegionId`、`ZoneId`、`InstanceChargeType`、`SpotStrategy`、`CreateACKClusterParams`（过滤容器服务支持的规格）、`Constraints` |
| `ALIYUN::ECS::Image::ImageId` | 选择 ECS 镜像 | `RegionId`、`InstanceType`、`OSType`、`Architecture` 等 |
| `ALIYUN::ECS::KeyPair::KeyPairName` | 选择 ECS 密钥对 | `RegionId` |
| `ALIYUN::ECS::VPC::VPCId` | 选择既有 VPC | 以官方取值表为准 |
| `ALIYUN::VPC::VSwitch::VSwitchId` | 选择交换机 | `RegionId`、`ZoneId` |
| `ALIYUN::ECS::RegionId` | 选择地域 | 按需查询官方取值表 |

表中未列出的取值以官方 AssociationProperty 取值表（CS/ECS/VPC resources 页）为准，无法确认时说明。

## 交付前离线核对清单

1. `ROSTemplateFormatVersion` 为 `'2015-09-01'`，模板可被 JSON/YAML 解析。
2. 资源逻辑 ID、参数名、输出名与用户要求逐字一致；用户指定的命名及未授权改动部分未被改动。
3. 每个 `Ref` 目标是已声明资源、已声明参数或支持的伪参数；每个 `Fn::GetAtt` 的资源已声明且属性名在其官方返回列表内；两条规则分别核对。
4. 同模板新建集群时，节点池（及依赖集群的数据源）具备引用依赖或 `DependsOn`；既有集群/网络未被重复声明为新建资源；`DependsOn` 仅指向本模板已声明资源。
5. 必填与条件必填属性齐全：Terway → `PodVswitchIds`；`RrsaConfig` → `Enabled`；节点池 `ScalingGroup` → `SystemDiskSize`、`VSwitchIds`；`NodePoolInfo` → `Name`；`KubernetesConfig` → `Runtime`、`RuntimeVersion`；`PrePaid` → `PeriodUnit`；`AutoRenew=true` → `AutoRenewPeriod`。枚举与范围符合官方文档；未主动添加可选默认值；用户显式要求的值、引用表达式与参数元数据逐项写入。
6. 网络核对：`ContainerCidr`、`ServiceCidr`、VPC 网段与既有集群网段互不冲突；Terway 的 Pod 交换机覆盖每个节点交换机可用区、独立且不与节点交换机重复。
7. 认证核对：`KeyPair` 与 `LoginPassword` 未同时指定；无硬编码凭据。
8. 与官方文档标注不一致的用户指定取值在交付说明中注明差异，不擅自改写用户指定值。
9. 条件核对（用户要求条件化部署时）：用户指定的条件在顶层 `Conditions` 中逐项声明，条件名不重复，判定函数与操作数顺序逐字一致；资源/输出的 `Condition` 指向已声明条件名；用户要求但未被引用的条件同样保留；条件成立而创建的资源其必填与条件必填属性齐全。
10. 通用类型 `ALIYUN::CS::AnyCluster`（仅在用户明确指定该类型时）：`Properties` 含必填 `ClusterConfig`（Map）；用户要求整体以参数引用时只写该属性，不展开内部字段、不替调用方补值，内部键名与各集群形态的条件必填项按本类型官方 schema 核对，未覆盖字段在交付说明中说明缺口；`Fn::GetAtt` 的属性名须在该类型官方返回列表（11 项，如 `ClusterId`、`TaskId`）内，不与 `ASKCluster`、`ManagedKubernetesCluster`、`ClusterNodePool` 的属性集或返回列表混用。
11. `ALIYUN::CS::GrantPermissions`（仅在任务要求授权时）：必填 `Permissions`（List，长度 0~20）与 `UserId`（String）齐全；`Permissions` 列表项字段位于列表元素内部（`ClusterId`/`RoleName`/`RoleType` 必填），不上提到 `Properties` 顶层；本类型无 `Fn::GetAtt` 返回属性，输出按任务要求用 `Ref` 引用资源本身；在既有集群模板上仅新增授权资源，既有集群资源的字段与取值未被改动。

## 部署前需结合真实环境确认的事项

模板生成与离线校验只能完成静态检查，以下事项需在实际部署前结合真实环境确认：

- 网段规划：VPC 网段、`ContainerCidr`、`ServiceCidr` 互不冲突，且不与既有在用网段冲突。
- Terway：Pod 交换机的可用区覆盖、与节点交换机的独立性、网段掩码（官方建议不大于 19）、高级安全组。
- 节点池交换机与集群同 VPC；实例规格、镜像、运行时与地域、可用区及集群版本的兼容性。
- 认证方式（密钥对/密码）与凭证输出范围（内网/公网、有效期）。
- 资源库存、账号权限、部署结果与运行时健康不在模板生成与离线校验的验证范围内，不得据此宣称已验证。

## 官方来源

- ManagedKubernetesCluster：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-managedkubernetescluster （英文：https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-cs-managedkubernetescluster ）
- ClusterNodePool：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-clusternodepool （英文：https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-cs-clusternodepool ）
- ASKCluster：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-askcluster
- AnyCluster：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-anycluster#concept-2493842
- GrantPermissions：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-grantpermissions
- DATASOURCE::CS::ClusterUserKubeconfig：https://help.aliyun.com/zh/ros/developer-reference/datasource-cs-clusteruserkubeconfig （英文：https://www.alibabacloud.com/help/en/ros/developer-reference/datasource-cs-clusteruserkubeconfig ）
- DATASOURCE::CS::KubernetesClusters：https://help.aliyun.com/zh/ros/developer-reference/datasource-cs-kubernetesclusters （英文：https://www.alibabacloud.com/help/en/ros/developer-reference/datasource-cs-kubernetesclusters ）
- DATASOURCE::CS::ClusterNodePools：https://help.aliyun.com/zh/ros/developer-reference/datasource-cs-clusternodepools#concept-c5298c7
- AssociationProperty 取值表：https://help.aliyun.com/zh/ros/cs-resources 、https://help.aliyun.com/zh/ros/ecs-resources 、https://help.aliyun.com/zh/ros/vpc-resources
- AssociationProperty 与 AssociationPropertyMetadata：https://help.aliyun.com/zh/ros/user-guide/associationproperty-and-associationpropertymetadata
- 伪参数：https://help.aliyun.com/zh/ros/user-guide/pseudo-parameters
- Conditions（条件）：https://help.aliyun.com/zh/ros/user-guide/conditions
- Fn::Equals：https://help.aliyun.com/zh/ros/user-guide/function-equals
- 官方模板示例：https://github.com/aliyun/ros-templates/blob/master/resources/cs/managed-kubernetes-cluster-case2.yml 、https://github.com/aliyun/ros-templates/blob/master/resources/cs/cluster-node-pool-case1.yml
