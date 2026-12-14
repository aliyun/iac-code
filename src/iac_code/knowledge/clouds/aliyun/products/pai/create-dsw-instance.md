# 创建与配置 PAI-DSW 实例

[返回人工智能平台 PAI 主入口](knowledge://clouds/aliyun/products/pai/pai.md)

`ALIYUN::PaiDswApi::Instance` 用于创建 DSW 交互式建模实例。采用它的前提是业务确实需要新的交互式环境，且资源栈应拥有该实例的创建生命周期。若调用方已经提供实例 ID，只希望读取信息，改用[查询已有 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/query-existing-dsw-instance.md)；若需要 Designer、DLC 或 EAS，先按[选择 PAI 建模与部署能力](knowledge://clouds/aliyun/products/pai/pai-capabilities.md)核对业务入口。

## 必填输入与取值来源

以下输入均位于 `Properties` 下（[ROS 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paidswapi-instance)）：

- `EcsSpec`：必填字符串，表示 DSW 实例使用的 ECS 规格。可用规格受账号、地域和工作空间等运行时条件影响；取值由调用方提供，或按官方资源页给出的 `ListEcsSpecs` 查询入口与[PAI 官方文档](https://help.aliyun.com/zh/pai/)确认，不要凭常见规格推断白名单。
- `ImageUrl`：必填字符串，表示镜像地址。取值由调用方提供，或按官方资源页给出的 `ListImages` 查询入口与官方镜像说明确认；不要把任意镜像 URL 当作可用镜像。
- `InstanceName`：必填字符串，仅允许字母、数字和下划线，长度 1–27，官方 `AllowedPattern` 为 `^[_a-zA-Z0-9]{1,27}$`。经参数传入时，调用方取值仍须满足该约束；这是资源取值核对条件，不要求默认复制成参数级 `AllowedPattern`，是否声明参数校验由模板调用方要求决定。

## 复用已有资源还是同栈创建

- **复用已有工作空间、VPC、安全组或数据集**：适合资源已由其他流程管理，本栈不应接管其生命周期。通过参数或已核实字面量传入对应 ID，不要重复创建同名资源。
- **同栈创建配套资源**：适合生命周期应随本栈统一管理。将 `WorkspaceId`、`Properties.UserVpc.VpcId` 或 `Properties.UserVpc.SecurityGroupId` 指向同栈资源或其输出；ROS 引用关系会建立创建顺序，不要再用 `DependsOn` 重复表达同一依赖。数据集配套资源是否可同栈创建，需按对应官方资源定义核对。
- 选择依据是资源所有权与生命周期，不是“必须创建所有依赖”。未启用某项能力时，不要为了配置完整而保留半段嵌套配置或主动补默认值；默认行为以官方 schema 为准。

## 工作空间、网络与数据

- `WorkspaceId`：实例需要归属指定 PAI 工作空间时提供，关联 `ALIYUN::PAI::Workspace`；工作空间 ID 可按官方资源页给出的 `ListWorkspaces` 查询入口确认。未指定时的归属行为以官方资源定义与服务行为为准，不要虚构默认工作空间。
- `UserVpc`：实例需要访问用户 VPC 内资源时提供。已核实子字段为 `Properties.UserVpc.VpcId` 与 `Properties.UserVpc.SecurityGroupId`，分别关联 `ALIYUN::ECS::VPC` 与 `ALIYUN::ECS::SecurityGroup`；官方资源页还列出 `Properties.UserVpc.VSwitchId`（交换机）、`Properties.UserVpc.DefaultRoute`（私网流量去向，官方页注明在公共资源组创建实例时必填）与 `Properties.UserVpc.ExtendedCidrs`（扩展网段）。版本差异以官方 schema 为准；复用时确认 VPC、交换机与安全组匹配。
- `Datasets`：需要挂载数据集时提供。列表项已核实字段为 `Properties.Datasets[*].DatasetId` 与 `Properties.Datasets[*].MountPath`；写入前确认数据集与挂载路径指向预期对象，本页不推断数据集资源结构。

### 同栈创建工作空间：ALIYUN::PAI::Workspace

`ALIYUN::PAI::Workspace` 用于创建 PAI 工作空间；工作空间是实例归属与可见性（`Accessibility`）的作用范围。需要由本栈统一管理工作空间生命周期时声明该资源，再把实例的 `WorkspaceId` 指向其 `WorkspaceId` 输出（`Fn::GetAtt`）；复用已有工作空间时改为经参数传入已有 ID。必填属性为 `WorkspaceName`、`Description`（不超过 80 字符）与 `EnvTypes`（[官方资源页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pai-workspace)）：

- `WorkspaceName` 长度 3–23，仅允许字母、数字和下划线，必须以字母开头，当前地域内唯一。与 DSW `InstanceName`（1–27，允许以数字或下划线开头）约束不同，不能互相套用。
- `EnvTypes`（列表）声明工作空间包含的环境，已核实取值为 `prod`（生产环境）与 `dev`（开发环境）：简单模式只有生产环境，标准模式包含开发与生产环境；按是否需要开发/生产隔离选择。
- `DisplayName` 可选，不配置时默认为工作空间名称。
- 其余属性与输出以官方资源页为准，不从 DSW 实例字段推断工作空间结构。

## 运行环境、协作与保存行为

- `EnvironmentVariables`：环境变量键值对。只放非敏感配置；密钥、令牌等凭据应由应用的密钥管理方案提供，不在模板正文或栈输出中暴露。
- `Labels`：用户自定义标签，列表项字段为 `Properties.Labels[*].Key` 与 `Properties.Labels[*].Value`；键值长度、受限前缀与 URL 内容条件的创建前核对、常见违规写法和失败定位见[配置与排查 PAI-DSW 实例标签](knowledge://clouds/aliyun/products/pai/troubleshoot-dsw-instance-labels.md)。
- `Accessibility`：工作空间内可见性，已核实取值为 `PUBLIC`（对工作空间内所有用户可见）与 `PRIVATE`（仅本人及工作空间管理员可见）。完整语义与版本差异以官方资源页为准；业务未明确要求共享或私有可见性时不主动添加。
- `SaveImage`：布尔值，表示保存环境后是否关闭实例。仅在明确要求该运维语义时配置。

## 输出

创建资源可通过 `Fn::GetAtt` 输出：`Accessibility`、`Datasets`、`EcsSpec`、`EnvironmentVariables`、`ImageUrl`、`InstanceId`、`InstanceName`、`InstanceUrl`、`JupyterlabUrl`、`Labels`、`PaymentType`、`TerminalUrl`、`UserVpc`、`WebIDEUrl`、`WorkspaceId`。

`Ref` 该资源返回实例 `InstanceId`，可作为同模板数据源的查询输入或栈输出来源。`InstanceUrl`、`JupyterlabUrl`、`TerminalUrl`、`WebIDEUrl` 是访问入口类输出；`PaymentType` 的输入输出边界见[查询已有 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/query-existing-dsw-instance.md)。

## 容易踩的坑

- 缺少 `EcsSpec`、`ImageUrl` 或 `InstanceName` 会不满足资源定义；中文、短横线等常见资源命名习惯不能迁移到 `InstanceName`。
- 不要把 API 或 SDK 参数名直接推断为 ROS 层级；嵌套路径应按官方 schema 写全。
- 参数绑定要逐项对应：`EcsSpec`、`ImageUrl`、`InstanceName` 分别读取承载规格、镜像和名称的来源；不要把业务开关、实例名或其他字段误绑到 `EcsSpec`。字段类型与含义以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paidswapi-instance)为准。
- 官方摘要未列出的 `UserVpc` 子字段、规格或镜像取值，先查[核对 PAI-DSW 资源定义与取值](knowledge://clouds/aliyun/products/pai/verify-dsw-resource-schema.md)，无法确认时保持未知。
- 数据源的输出集合与创建资源不同；访问地址等不能从数据源获取，详见[查询已有 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/query-existing-dsw-instance.md)。
