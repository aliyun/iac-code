# 创建与配置 PAI-DSW 实例

[返回人工智能平台 PAI 主入口](knowledge://clouds/aliyun/products/pai/pai.md)

`ALIYUN::PaiDswApi::Instance` 用于创建 DSW 交互式建模实例，适合需要新环境且由本栈拥有其创建生命周期的场景。已有实例 ID、只需读取信息时改用[查询已有 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/query-existing-dsw-instance.md)；需要 Designer、DLC 或 EAS 先按[选择 PAI 建模与部署能力](knowledge://clouds/aliyun/products/pai/pai-capabilities.md)核对业务入口。

## 必填输入与取值来源

必填属性只有 `EcsSpec`、`ImageUrl`、`InstanceName` 三项，均为 `String`，位于 `Properties` 下；其余输入均可选（[ROS 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paidswapi-instance)）。补齐参数类型时直接采用 `String`；可用规格/镜像取值属运行时问题，才另行查询：

- `EcsSpec`：实例使用的 ECS 规格，可用规格受账号、地域和工作空间等运行时条件影响。
- `ImageUrl`：镜像地址，不要把任意镜像 URL 当作可用镜像。
- `InstanceName`：仅允许字母、数字和下划线，长度 1–27，官方 `AllowedPattern` 为 `^[_a-zA-Z0-9]{1,27}$`；不要套用中文、短横线等常见资源命名习惯。经参数传入时，调用方取值仍须满足该约束。

三项取值由调用方提供时直接采用；未提供时才按官方资源页给出的查询入口（`ListEcsSpecs`、`ListImages`）与[PAI 官方文档](https://help.aliyun.com/zh/pai/)确认，不要凭常见规格推断白名单。资源约束是资源取值条件，不等同于参数级校验或说明：`Description`、`AllowedPattern`、`AllowedValues`、`AssociationProperty` 等是否声明由调用方明确要求决定，不由资源约束默认复制。PAI-DSW 规格/镜像参数的 `AssociationProperty` 取值未核实时不添加，也不为此全库检索。

## 复用已有资源还是同栈创建

- **复用已有工作空间、VPC、安全组或数据集**：资源由其他流程管理、本栈不接管其生命周期时，经参数或已核实字面量传入 ID，不重复创建同名资源。
- **同栈创建配套资源**：生命周期随本栈统一管理时，把 `WorkspaceId`、`Properties.UserVpc.VpcId` 或 `Properties.UserVpc.SecurityGroupId` 指向同栈资源或其输出；引用关系已建立创建顺序，不再用 `DependsOn` 重复表达。数据集配套资源能否同栈创建按对应官方资源定义核对。
- 依据是所有权与生命周期，不是“必须创建所有依赖”。未启用的能力不要保留半段嵌套配置或主动补默认值，默认行为以官方 schema 为准。

## 工作空间、网络与数据

- `WorkspaceId`（`String`，可选）：实例需要归属指定 PAI 工作空间时提供，关联 `ALIYUN::PAI::Workspace`；工作空间 ID 可按官方资源页给出的 `ListWorkspaces` 查询入口确认。未指定时的归属行为以官方资源定义与服务行为为准，不要虚构默认工作空间。
- `UserVpc`（`Map`，可选）：实例需要访问用户 VPC 内资源时提供。已核实子字段 `Properties.UserVpc.VpcId`、`Properties.UserVpc.SecurityGroupId` 分别关联 `ALIYUN::ECS::VPC`、`ALIYUN::ECS::SecurityGroup`；官方页还列出 `Properties.UserVpc.VSwitchId`（交换机）、`Properties.UserVpc.DefaultRoute`（私网流量去向，官方页注明在公共资源组创建实例时必填）与 `Properties.UserVpc.ExtendedCidrs`（扩展网段）。版本差异以官方 schema 为准；复用时确认 VPC、交换机与安全组匹配。
- `Datasets`（`List`，可选）：挂载数据集时提供，已核实列表项字段 `Properties.Datasets[*].DatasetId`、`Properties.Datasets[*].MountPath`；写入前确认数据集与挂载路径指向预期对象，本页不推断数据集资源结构。

### 同栈创建工作空间：ALIYUN::PAI::Workspace

`ALIYUN::PAI::Workspace` 创建 PAI 工作空间，是实例归属与可见性（`Accessibility`）的作用范围。由本栈统一管理工作空间生命周期时声明该资源，再把实例 `WorkspaceId` 指向其 `WorkspaceId` 输出（`Fn::GetAtt`）；复用已有工作空间时经参数传入 ID。必填属性为 `WorkspaceName`、`Description`（不超过 80 字符）、`EnvTypes`（[官方资源页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pai-workspace)）：

- `WorkspaceName` 长度 3–23，仅字母、数字和下划线，必须以字母开头，当前地域内唯一；与 DSW `InstanceName`（1–27，可以数字或下划线开头）不同，不能互相套用。
- `EnvTypes`（列表）声明包含的环境，已核实取值 `prod`（生产）、`dev`（开发）：简单模式只有生产环境，标准模式含开发与生产；按是否需要开发/生产隔离选择。
- `DisplayName` 可选，缺省为工作空间名称。其余属性与输出以官方资源页为准，不从 DSW 字段推断工作空间结构。

## 运行环境、协作与保存行为

- `EnvironmentVariables`（`Map`，可选）：只放非敏感配置；密钥、令牌等凭据由应用的密钥管理方案提供，不在模板正文或栈输出暴露。
- `Labels`（`List`，可选）：用户自定义标签。键值结构、长度、受限前缀与 URL 内容条件、创建前逐项核对与失败定位见[配置与排查 PAI-DSW 实例标签](knowledge://clouds/aliyun/products/pai/troubleshoot-dsw-instance-labels.md)。
- `Accessibility`（`String`，可选）：工作空间内可见性，已核实取值 `PUBLIC`（工作空间内所有用户可见）、`PRIVATE`（仅本人及工作空间管理员可见）；完整语义与版本差异以官方资源页为准，业务未要求时不主动添加。

### 保存环境后是否关闭实例：SaveImage

`SaveImage` 是可选 `Boolean` 输入，官方定义为“保存环境后是否关闭实例”，属性表标记不允许更新（[ROS 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paidswapi-instance)）。两种取值对保存后实例状态的影响与选择条件见[产品入口](knowledge://clouds/aliyun/products/pai/pai.md)的关键约束。取值应在创建前确定，不要假定改模板即改变已有实例的保存行为；已创建实例如何调整查官方资源定义与 PAI 操作文档。

排查“保存后实例意外关闭”：先还原 `Properties.SaveImage` 经参数/变量传入后的最终取值。为 `true`（保存环境后关闭实例）且业务保存后仍需继续使用实例时，与该现象一致；为 `false`（保存后不关闭）时不要归因于该字段；未设置时省略默认未知（官方摘录未给出），先查官方资源定义确认默认再判断归因，不要直接排除。其他原因另行核实，本页不推断。取值只决定保存后是否关闭，不据此推断计费、数据/镜像保留或停机时长（查[PAI 官方文档](https://help.aliyun.com/zh/pai/)）。业务未明确该运维语义时不主动添加。

## 输出

创建资源可通过 `Fn::GetAtt` 输出：`Accessibility`、`Datasets`、`EcsSpec`、`EnvironmentVariables`、`ImageUrl`、`InstanceId`、`InstanceName`、`InstanceUrl`、`JupyterlabUrl`、`Labels`、`PaymentType`、`TerminalUrl`、`UserVpc`、`WebIDEUrl`、`WorkspaceId`。`Ref` 该资源返回 `InstanceId`，可作为同模板数据源的查询输入或栈输出来源。

`InstanceUrl`、`JupyterlabUrl`、`TerminalUrl`、`WebIDEUrl` 是访问入口类输出；`PaymentType` 的输入输出边界见[查询已有 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/query-existing-dsw-instance.md)。

## 容易踩的坑

- 不要把 API/SDK 参数名推断为 ROS 层级，嵌套路径按官方 schema 写全。
- 参数绑定逐项对应：`EcsSpec`、`ImageUrl`、`InstanceName` 各读承载规格、镜像、名称的来源，不要把业务开关、实例名或其他字段误绑到 `EcsSpec`。
- 本专题未覆盖的字段、规格或镜像取值再查[核对 PAI-DSW 资源定义与取值](knowledge://clouds/aliyun/products/pai/verify-dsw-resource-schema.md)，无法确认时保持未知。
