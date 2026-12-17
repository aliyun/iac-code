# 创建与配置 PAI-DSW 实例

[返回人工智能平台 PAI 主入口](knowledge://clouds/aliyun/products/pai/pai.md)

`ALIYUN::PaiDswApi::Instance` 用于创建 DSW 交互式建模实例。采用它的前提是业务确实需要新的交互式环境，且资源栈应拥有该实例的创建生命周期。若调用方已经提供实例 ID，只希望读取信息，改用[查询已有 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/query-existing-dsw-instance.md)；若需要 Designer、DLC 或 EAS，先按[选择 PAI 建模与部署能力](knowledge://clouds/aliyun/products/pai/pai-capabilities.md)核对业务入口。

## 必填输入与取值来源

以下输入均位于 `Properties` 下。必填集合已对照[ROS 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paidswapi-instance)核实：官方属性表中只有 `EcsSpec`、`ImageUrl`、`InstanceName` 标注必填，其余属性均为可选，判断“是否还有别的必填属性”无需再在线抓取该页或全库检索；其他部署模式若出现条件必选项，仍按官方资源定义核对：

- `EcsSpec`：必填字符串，表示 DSW 实例使用的 ECS 规格。可用规格受账号、地域和工作空间等运行时条件影响；取值由调用方提供，或在[PAI 官方文档](https://help.aliyun.com/zh/pai/)与官方资源页中确认，不要凭常见规格推断白名单。
- `ImageUrl`：必填字符串，表示镜像地址。取值由调用方提供，或按官方镜像说明确认；不要把任意镜像 URL 当作可用镜像。
- `InstanceName`：必填字符串，仅允许字母、数字和下划线，长度 1–27，官方 `AllowedPattern` 为 `^[_a-zA-Z0-9]{1,27}$`。经参数传入时，调用方取值仍须满足该约束。

## 复用已有资源还是同栈创建

- **复用已有工作空间、VPC、安全组或数据集**：适合资源已由其他流程管理，本栈不应接管其生命周期。通过参数或已核实字面量传入对应 ID，不要重复创建同名资源。
- **同栈创建配套资源**：适合生命周期应随本栈统一管理。将 `WorkspaceId`、`Properties.UserVpc.VpcId` 或 `Properties.UserVpc.SecurityGroupId` 指向同栈资源或其输出；ROS 引用关系会建立创建顺序，不要再用 `DependsOn` 重复表达同一依赖。数据集配套资源是否可同栈创建，需按对应官方资源定义核对。
- 选择依据是资源所有权与生命周期，不是“必须创建所有依赖”。未启用某项能力时，不要为了配置完整而保留半段嵌套配置或主动补默认值；默认行为以官方 schema 为准。

## 工作空间、网络与数据

- `WorkspaceId`：实例需要归属指定 PAI 工作空间时提供，关联 `ALIYUN::PAI::Workspace`。工作空间是 PAI 的协作单元，也是 `Accessibility` 可见范围的边界；官方资源页标注其不允许更新，归属须在创建前确定。复用已有工作空间时传入已核实 ID；需要随栈新建时使用 `ALIYUN::PAI::Workspace` 并引用其 `WorkspaceId` 输出（[工作空间资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pai-workspace)）。该资源的 `WorkspaceName` 与 `EnvTypes` 必填且不允许更新，命名与环境划分须在创建前定稿；`Description` 必填、不超过 80 字符但允许更新，`DisplayName` 可选且允许更新，官方说明其未配置时默认取工作空间名称。未指定时的归属行为以官方资源定义与服务行为为准，不要虚构默认工作空间。
- `UserVpc`：实例需要访问用户 VPC 内资源时提供。已核实子字段为 `Properties.UserVpc.VpcId` 与 `Properties.UserVpc.SecurityGroupId`，分别关联 `ALIYUN::ECS::VPC` 与 `ALIYUN::ECS::SecurityGroup`；其他子字段以官方 schema 为准。复用时确认 VPC 与安全组匹配。
- `Datasets`：需要挂载数据集时提供。列表项已核实字段为 `Properties.Datasets[*].DatasetId` 与 `Properties.Datasets[*].MountPath`；写入前确认数据集与挂载路径指向预期对象，本页不推断数据集资源结构。

## 运行环境、协作与保存行为

- `EnvironmentVariables`：环境变量键值对。只放非敏感配置；密钥、令牌等凭据应由应用的密钥管理方案提供，不在模板正文或栈输出中暴露。
- `Labels`：用户自定义标签，列表项字段为 `Properties.Labels[*].Key` 与 `Properties.Labels[*].Value`。已核实键值约束：`Key` 长度 1–128 个字符，`Value` 长度 0–128 个字符；两者均不能以 `aliyun` 或 `acs:` 开头，不能包含 `http://` 或 `https://`。用标签做归属或成本分摊标记时先按该约束校验取值，不要沿用其他产品宽松的标签习惯写入 `acs:` 前缀或 URL 形式的键值。
- `Accessibility`：工作空间内可见性，可选且允许更新，已核实取值为 `PUBLIC` 与 `PRIVATE`。两值协作范围、误选后果与默认值边界见[选择 PAI-DSW 工作空间内可见性](knowledge://clouds/aliyun/products/pai/choose-dsw-visibility.md)；业务未明确要求共享或私有可见性时不主动添加。
- `SaveImage`：布尔值，`true` 表示保存环境后关闭实例，`false` 表示保存环境后不关闭实例。希望保存环境后继续用同一台开发机时选 `false`，希望保存即停机时选 `true`；仅在业务明确要求该运维语义时配置。官方摘录未给出默认值，保持未知。

## 创建前定稿与后续可改

官方属性表逐项标注是否允许更新，这决定哪些配置必须在创建前定稿（[ROS 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paidswapi-instance)）：

- 允许更新：`InstanceName`、`EcsSpec`、`ImageUrl`、`Accessibility`，以及 `Datasets` 及其 `DatasetId`、`MountPath` 子字段。换规格、换镜像、调整挂载数据集或调整工作空间内可见性，可经栈更新安排；可见性的协作范围影响见[选择 PAI-DSW 工作空间内可见性](knowledge://clouds/aliyun/products/pai/choose-dsw-visibility.md)。
- 不允许更新：`WorkspaceId`、`UserVpc`、`EnvironmentVariables`、`Labels`、`SaveImage`。工作空间归属、用户 VPC 接入、环境变量、标签与保存行为须在创建前定稿，不要按“先建后改”设计；环境变量承载的配置也不能指望后续原地轮换。
- `UserVpc` 的子字段表把 `VpcId`、`SecurityGroupId` 标为允许更新，父属性 `UserVpc` 却标为不允许更新。两处口径不一致时按更严格的父属性做设计假设，不要据此承诺可原地切换 VPC 或安全组。嵌套子字段有各自的更新标注，以官方资源页为准，不要用父属性的标注推断子字段。
- “不允许更新”只说明该属性不支持更新；具体表现为报错还是替换资源、是否中断实例，官方摘录未给出，需要变更时先核对官方资源定义与服务行为，不要推断实例一定被保留或一定被重建。更新标注也不代表规格库存或账号权限已满足。

## 输出

创建资源可通过 `Fn::GetAtt` 输出（集合已对照官方资源页核实，无需在线复核）：`Accessibility`、`Datasets`、`EcsSpec`、`EnvironmentVariables`、`ImageUrl`、`InstanceId`、`InstanceName`、`InstanceUrl`、`JupyterlabUrl`、`Labels`、`PaymentType`、`TerminalUrl`、`UserVpc`、`WebIDEUrl`、`WorkspaceId`。

`Ref` 该资源返回实例 `InstanceId`，可作为同模板数据源的查询输入或栈输出来源；需要显式读取“实例 ID”这一返回属性时，`Fn::GetAtt` 的属性名就是 `InstanceId`，可直接引用，不必为确认该属性名再抓取官方页。`InstanceUrl`、`JupyterlabUrl`、`TerminalUrl`、`WebIDEUrl` 是访问入口类输出；`PaymentType` 只能读取，不能写入 `Properties` 配置支付方式。

## 容易踩的坑

- 缺少 `EcsSpec`、`ImageUrl` 或 `InstanceName` 会不满足资源定义；中文、短横线等常见资源命名习惯不能迁移到 `InstanceName`。
- 不要把 API 或 SDK 参数名直接推断为 ROS 层级；嵌套路径应按官方 schema 写全。
- 官方摘要未列出的 `UserVpc` 子字段、规格或镜像取值，先查[核对 PAI-DSW 资源定义与取值](knowledge://clouds/aliyun/products/pai/verify-dsw-resource-schema.md)，无法确认时保持未知。
- 数据源的输出集合与创建资源不同；访问地址等不能从数据源获取，详见[查询已有 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/query-existing-dsw-instance.md)。
