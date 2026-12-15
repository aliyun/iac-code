# 按已知集群 ID 读取单集群详情

返回[容器服务 Kubernetes 版（ACK / CS）主参考](knowledge://clouds/aliyun/products/cs/cs.md)。本页说明 `DATASOURCE::CS::KubernetesCluster` 的采用条件、刷新策略与返回属性边界。该数据源按集群 ID 只读查询一个既有 ACK 集群的信息，不创建或修改集群，也不接管其生命周期；完整属性与返回字段以[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-cs-kubernetescluster)为准。

## 何时采用

- 调用方仅以参数传入既有集群 ID，而模板还需要该集群自身的属性（如 `VpcId`、`VSwitchId`、`SecurityGroupId`、`CurrentVersion`、`SubnetCidr`、`State`）来配置下游资源时，声明本数据源读取这些属性。不要要求调用方重复补填这些值（手工补填易与集群实际配置不一致），也不要改用 `DATASOURCE::CS::KubernetesClusters` 列表查询再挑选元素。
- 仅按名称、类型、形态或规格定位集群、尚不知道集群 ID 时，仍用集群列表查询；两种查询的分工、过滤字段与列表返回结构见[查询既有集群与节点池](knowledge://clouds/aliyun/products/cs/existing-cluster-queries.md)。
- 所需属性已由调用方直接提供时，用参数或既有引用传入即可，不为“再确认一次”添加本数据源。
- 集群由本模板创建时，优先直接引用集群资源的返回属性（以该资源官方返回清单为准），避免多余查询；本数据源主要面向模板外的既有集群。
- 需要的是集群下节点池清单或访问凭证时，分别用 `DATASOURCE::CS::ClusterNodePools` 或 `DATASOURCE::CS::ClusterUserKubeconfig`，本查询不返回节点池列表或 kubeconfig。

## 输入属性与刷新策略

官方属性表只有 `ClusterId` 与 `RefreshOptions` 两项，均为可选、允许更新，没有其他过滤字段或必填输入。

- 本数据源没有必填输入。需求泛称“补齐全部必填属性”时，本类型没有需要补齐的必填项，不要借用集群创建类型的字段当作输入；`VpcId`、`VSwitchId`、`SecurityGroupId`、`CurrentVersion`、`SubnetCidr`、`State` 等只是返回属性，不能声明为本数据源的输入属性，也不要用输入参数透传替代这些返回值。
- `ClusterId`（String）：目标集群 ID。绑定调用方的输入参数：需求以“参数”形式明确点名参数时用该名称；需求只要求传入该属性时，参数按调用方命名规则命名（见下节“逻辑 ID 与参数命名”）。也可引用同栈集群资源及其 `ClusterId` 返回值；不要猜测集群 ID。查询模板外既有集群时不对模板外资源写 `DependsOn`；同栈依赖顺序与列表查询一致，见[查询既有集群与节点池](knowledge://clouds/aliyun/products/cs/existing-cluster-queries.md)的依赖边界。
- `RefreshOptions`（String）：资源栈更新时数据源的刷新策略，完整取值为 `Never`（默认值）与 `Always`。`Never` 表示栈更新时不刷新数据源，沿用已有查询结果；`Always` 表示栈更新时始终重新查询。下游配置需要随栈更新获取集群最新版本、网段或状态时，显式设 `Always`；否则默认 `Never` 会让陈旧版本或网段继续用于下游配置。调用方未提出刷新要求时可省略该属性，省略即按默认 `Never` 生效；调用方限定只使用其指定字段时，不要为未要求的可选属性另行声明输入参数。
- 经外部参数传入 `ClusterId` 时，参数类型按官方为 `String`；必填语义由“不提供 `Default`”表达：未定义默认值且创建栈时未传值即报错。`Required` 是合法参数属性，但仅影响控制台前端的必填展示、不参与参数验证，写 `Required: true` 不能使参数变为必填，也不能替代“无 `Default`”表达必填；调用方限定只使用其指定字段时，模板顶层与参数定义都保持最小字段集，不自行追加模板级或参数级的 `Description`、`Label`、`Required` 等展示类元数据。字段语义见[ROS Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)。

## 逻辑 ID 与参数命名

- 类型名末段 `KubernetesCluster` 是产品资源名，不是资源逻辑 ID。“CS 产品的 KubernetesCluster”用于确定 ROS 类型：只读查询对应 `DATASOURCE::CS::KubernetesCluster`；集群创建另有 `ALIYUN::CS::ManagedKubernetesCluster` 等专用类型，不要因名称相近改选创建类型或把创建字段带入本查询。
- 调用方以“某名称对应 CS 产品的 KubernetesCluster”形式给出明确绑定时，前面的名称就是调用方指定的资源逻辑 ID，后面的产品资源名只用于选型。输入参数的 `Ref` 绑定、输出的 `Fn::GetAtt` 目标以及条件挂载所在的资源声明都使用同一逻辑 ID，不要因为类型短名形似资源名就把它当作逻辑 ID 或参数前缀。
- 区分“明确指定的参数名”与“属性名”：只有需求以参数形式点名（如“参数 <名>”“必填字符串参数 <名>”）才算明确指定参数名；仅要求为资源传入或另传某属性的措辞（如“另传 ClusterId”）给出的是属性名，不构成对输入参数的单独命名。调用方约定“未单独指定的参数按逻辑 ID 拼接属性原名命名”时，`ClusterId` 属性对应的输入参数应命名为 `<逻辑ID>ClusterId`（前缀取资源逻辑 ID），属性绑定写作 `{"ClusterId": {"Ref": "<逻辑ID>ClusterId"}}`；把裸属性名 `ClusterId` 直接当作参数名是命名错误，会同时造成输入参数命名与资源属性绑定两处错位。
- 逻辑 ID 与类型名不同是常见情形，不是冲突。写入后逐项回读：输入参数名与每个外部输入属性的 `Ref` 目标是否存在于 `Parameters` 且符合调用方命名规则，输出 `Fn::GetAtt` 目标与条件挂载点是否指向调用方指定的逻辑 ID。参数名恰好等于裸属性名或类型短名而逻辑 ID 另有其名时，优先怀疑漏拼前缀，而不是把属性提及当作已指定的参数名；这类错位会使输入参数与属性绑定一并出错，输出与条件也可能整体指向错误声明。

## 返回属性与引用

- 返回属性经 `Fn::GetAtt` 读取，例如 `{"Fn::GetAtt": ["<数据源逻辑ID>", "VpcId"]}`。只能引用官方返回列表中的字段，属性名大小写敏感，不要臆造未列出的属性。
- 配置下游资源常用的字段：`VpcId`（专有网络 ID）、`VSwitchId`（交换机 ID）、`SecurityGroupId`（安全组 ID）、`CurrentVersion`（集群当前版本）、`SubnetCidr`（Pod 网络地址段）、`State`（集群运行状态）；官方返回列表另含 `ClusterId`、`Name`、`ClusterType`、`ClusterSpec`、`Profile`、`NetworkMode`、`Size`、`MasterUrl`、`InitVersion`、`NextVersion`、`ResourceGroupId`、`RegionId`、`ZoneId` 等，完整清单与含义见官方文档。
- 只知集群 ID、还需判断集群形态才能决定下游配置时，读 `ClusterType`（集群类型）、`Profile`（集群标识）、`ClusterSpec`（集群规格），不要凭集群名称或调用方描述猜测形态。取值常见示例与列表查询的同名过滤字段一致，见[查询既有集群与节点池](knowledge://clouds/aliyun/products/cs/existing-cluster-queries.md)；确认为 Serverless 形态后不要再为其添加 `ALIYUN::CS::ClusterNodePool`。
- 版本类返回字段语义不同：`CurrentVersion` 是集群当前版本，`InitVersion` 是初始集群版本，`NextVersion` 是集群可升级版本。下游按集群版本做兼容性配置（如节点池 `Runtime`/`RuntimeVersion` 需与集群版本兼容）时取 `CurrentVersion`，评估升级空间时取 `NextVersion`，不要互相替代；默认 `Never` 下这些值不随栈更新刷新。
- `ROS/GetResourceType` 摘要另列 `ServiceCidr`、`VSwitchIds`，未见于文档摘录正文，使用前回查官方 schema。`SubnetCidr` 官方描述为 Pod 网络地址段，与 `ServiceCidr` 是不同字段，配置 Pod 网段相关下游资源时不要混用两名。
- `ClusterId` 既是输入属性又是返回属性，同名但角色不同：输入绑定调用方为该资源指定的参数；输出需要“集群 ID”时经 `Fn::GetAtt` 读取返回属性，不要用 `Ref` 引用数据源资源自身代替，也不要把输入参数直接透传当作查询结果。逻辑 ID 的识别与命名核对见上节“逻辑 ID 与参数命名”。
- 本数据源返回单集群属性（如单数 `VSwitchId`），与列表数据源返回的 `ClusterIds`/`Clusters` 列表结构不同，字段不能跨类型套用。

## 依赖与易错边界

- 将本查询写成完整 ROS 模板时，顶层格式版本键是必选的 `ROSTemplateFormatVersion`（当前取值 `2015-09-01`），键名大小写敏感（`Template` 首字母大写），`ROStemplateFormatVersion` 等大小写变体不是合法键；文件能被解析为 JSON 只说明语法可读，仍会因 ROS 模板格式校验失败而整份被退回。键名与模板结构见[ROS 模板结构](https://help.aliyun.com/zh/ros/user-guide/template-syntax-1/)。
- 既有集群不在本模板内，不要为模板外资源写 `DependsOn`；数据源声明本身不改变集群。
- 数据源在资源栈执行时查询。生成模板不能预设集群的版本、网段或状态的具体值；需要确认时，将栈输出与集群详情页或集群 API 的真实返回对照，模板声明也不代表集群健康或权限已验证。
- 默认 `Never` 下沿用旧值是常见排查盲区：下游配置用了陈旧 `CurrentVersion` 或 `SubnetCidr` 时，先检查是否应在栈更新时刷新（显式 `Always`），而不是仅核对下游资源字段。
- 漏用本数据源的典型后果：要求调用方手工补填 VPC、交换机、安全组等值造成不一致，或误用列表查询引入不必要的过滤与挑选逻辑，容易取错集群或字段。

## 官方来源

- `DATASOURCE::CS::KubernetesCluster` 数据源文档：https://help.aliyun.com/zh/ros/developer-reference/datasource-cs-kubernetescluster
- `ROS/GetResourceType` 资源元数据：https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype
- ROS Parameters 参数语法（`Default` 必填语义、`Required` 仅前端展示）：https://help.aliyun.com/zh/ros/user-guide/overview-10
- ROS 模板结构（`ROSTemplateFormatVersion` 必选、取值 `2015-09-01`）：https://help.aliyun.com/zh/ros/user-guide/template-syntax-1/
