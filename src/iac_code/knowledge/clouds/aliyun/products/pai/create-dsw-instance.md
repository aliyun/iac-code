# 创建与配置 PAI-DSW 实例

[返回人工智能平台 PAI 主入口](knowledge://clouds/aliyun/products/pai/pai.md)

`ALIYUN::PaiDswApi::Instance` 创建 DSW 交互式建模实例（云端 IDE 开发机），适合需要 Notebook/VSCode 交互式开发调试、且由本栈拥有实例生命周期的场景。**排除条件先于前置条件与字段核对**：已有本地训练脚本、只提交单机或分布式训练且不需要交互式调试时走 DLC 训练作业，零代码训练并部署开源大模型由 Model Gallery 承接；这两类在模块选型阶段即结束，不进入下方字段或资源定义核对（判别细则见[选择 PAI 建模与部署能力](knowledge://clouds/aliyun/products/pai/pai-capabilities.md)）。已有实例 ID、只需读取信息时改用[查询已有 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/query-existing-dsw-instance.md)；修改本栈已有实例的镜像或规格先读[迁移在用 PAI-DSW 实例的镜像与规格](knowledge://clouds/aliyun/products/pai/migrate-dsw-instance-image-spec.md)。

## 必填输入与取值来源

官方属性表标注必填的只有 `EcsSpec`、`ImageUrl`、`InstanceName` 三项，均为 `String`，位于 `Properties` 下；其余属性标为可选（[ROS 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paidswapi-instance)）。这三项即当前官方属性表的完整必填集合，本页已按该定义核实类型串拼写、必填性、类型与可用输出，可直接作为模板依据；调用方要求「按资源定义补齐全部必填属性」时，字段核对到此停止（重复核对的边界见入口查阅路径）。文中官方链接记录出处，不是待读清单；已覆盖结论直接采用，不在写模板前为「保险」抓取该页复核。必填性对应当前官方 schema 版本，仅两类情况才向外核对：本页未覆盖的字段或嵌套路径；调用方实际启用了某项可选能力（如 `UserVpc`、`Datasets`、`Labels`）而其子字段必填性本页未记录。这两类按[核对 PAI-DSW 资源定义与取值](knowledge://clouds/aliyun/products/pai/verify-dsw-resource-schema.md)的查询顺序处理，不据本页推断，也不主动添加业务未要求的可选属性。

- `EcsSpec`：实例使用的 ECS 规格，可用规格受账号、地域和工作空间等运行时条件影响。
- `ImageUrl`：镜像地址，不要把任意镜像 URL 当作可用镜像。
- `InstanceName`：仅允许字母、数字和下划线，长度 1–27，官方 `AllowedPattern` 为 `^[_a-zA-Z0-9]{1,27}$`；不要套用中文、短横线等常见资源命名习惯，经参数传入时取值仍须满足该约束。

三项取值由调用方提供时直接采用；未提供时才按官方资源页给出的查询入口（`ListEcsSpecs`、`ListImages`）与[PAI 官方文档](https://help.aliyun.com/zh/pai/)确认，不要凭常见规格推断白名单。

把这三项输入参数化时声明类型且不设 `Default`：无默认值即必填，创建栈未传值时 ROS 报错；调用方说的「必填参数」是这层语义，不是点名 `Required` 字段。`Required` 仅是控制台/前端的必填展示提示，不参与校验也不决定必填性，仅当调用方明确点名该字段或其展示行为时才添加（[Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。不要将资源约束直接复制成参数级 `AllowedPattern` 或 `AllowedValues`。按[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)核实并设置 `AssociationProperty`、标签和分组。DSW 规格或镜像的关联类型未确认时先查 ROS 文档，不直接套用 ECS 的关联类型。

## 复用已有资源还是同栈创建

- **复用已有工作空间、VPC、安全组或数据集**：资源由其他流程管理、本栈不接管其生命周期时，经参数或已核实字面量传入 ID，不重复创建同名资源。
- **同栈创建配套资源**：生命周期随本栈统一管理时，把 `WorkspaceId`、`Properties.UserVpc.VpcId` 或 `Properties.UserVpc.SecurityGroupId` 指向同栈资源或其输出；引用关系已建立创建顺序，不再用 `DependsOn` 重复表达。数据集配套资源能否同栈创建按对应官方资源定义核对。
- 依据是所有权与生命周期，不是「必须创建所有依赖」。未启用的能力不要保留半段嵌套配置或主动补默认值，默认行为以官方 schema 为准。

## 工作空间、网络与数据

- `WorkspaceId`（`String`，可选）：实例需要归属指定 PAI 工作空间时提供，关联 `ALIYUN::PAI::Workspace`；工作空间 ID 可按官方资源页给出的 `ListWorkspaces` 查询入口确认。未指定时的归属行为以官方资源定义与服务行为为准，不要虚构默认工作空间。
- `UserVpc`（`Map`，可选）：实例需要访问用户 VPC 内资源时提供。当前官方 ROS 资源页的 `UserVpc` 语法只列出 `Properties.UserVpc.VpcId`、`Properties.UserVpc.SecurityGroupId`（子属性表均标为可选），分别关联 `ALIYUN::ECS::VPC`、`ALIYUN::ECS::SecurityGroup`；复用时确认 VPC 与安全组匹配。DSW [CreateInstance API](https://help.aliyun.com/zh/pai/developer-reference/api-pai-dsw-2022-01-01-createinstance) 的 `UserVpc` 另列出 `VSwitchId`（交换机）、`DefaultRoute`（默认路由）与 `ExtendedCIDRs`（扩展网段），这些是 API 字段，当前 ROS 属性表未列出；能否写入 ROS、字段大小写与条件必填以 ROS 资源定义/`GetResourceType` 为准，不按 API 字段补写 ROS 属性。
- `Datasets`（`List`，可选）：挂载数据集时提供，已核实列表项字段 `Properties.Datasets[*].DatasetId`、`Properties.Datasets[*].MountPath`；写入前确认数据集与挂载路径指向预期对象，本页不推断数据集资源结构。

### 同栈创建工作空间：ALIYUN::PAI::Workspace

`ALIYUN::PAI::Workspace` 创建 PAI 工作空间，是实例归属与可见性（`Accessibility`）的作用范围。由本栈统一管理工作空间生命周期时声明该资源，再把实例 `WorkspaceId` 指向其 `WorkspaceId` 输出（`Fn::GetAtt`）；复用已有工作空间时经参数传入 ID。必填属性为 `WorkspaceName`、`Description`（不超过 80 字符）、`EnvTypes`（[官方资源页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pai-workspace)）：

- `WorkspaceName` 长度 3–23，仅字母、数字和下划线，必须以字母开头，当前地域内唯一；与 DSW `InstanceName`（1–27，可以数字或下划线开头）不同，不能互相套用。
- `EnvTypes`（列表）声明包含的环境，官方取值示例为 `prod`（生产）、`dev`（开发），完整取值见官方资源页：简单模式只有生产环境，标准模式含开发与生产；按是否需要开发/生产隔离选择。
- `DisplayName` 可选，缺省为工作空间名称。**创建后不能靠栈更新改动的字段**：官方属性表把 `WorkspaceName`、`EnvTypes` 标为不允许更新，`Description`、`DisplayName` 标为允许更新；名称与环境类型须在创建前定好，事后改名或改环境类型不能按「改模板即生效」处理，具体处理方式查官方资源定义与 PAI 操作文档。其余属性与输出以官方资源页为准，不从 DSW 字段推断工作空间结构。

## 运行环境、协作与保存行为

- `EnvironmentVariables`（`Map`，可选）：只放非敏感配置；密钥、令牌等凭据由应用的密钥管理方案提供，不在模板正文或栈输出暴露。
- `Labels`（`List`，可选）：用户自定义标签。键值结构、长度、受限前缀与 URL 内容条件、创建前逐项核对与失败定位见[配置与排查 PAI-DSW 实例标签](knowledge://clouds/aliyun/products/pai/troubleshoot-dsw-instance-labels.md)。
- `Accessibility`（`String`，可选，允许更新）：可见性以实例关联的工作空间为范围。只允许本人和该工作空间管理员查看选 `PRIVATE`；需要该工作空间所有用户查看选 `PUBLIC`。`PUBLIC` 不是工作空间外公开访问；仅请管理员协助调试时保持 `PRIVATE`，不要为获得管理员可见性改成 `PUBLIC`。业务未要求共享时不主动添加；未设置时的默认值未知（[ROS 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paidswapi-instance)）。

### 保存环境后是否关闭实例：SaveImage

`SaveImage` 是可选 `Boolean` 输入，官方定义为「保存环境后是否关闭实例」，属性表标记不允许更新（[ROS 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paidswapi-instance)）。保存后仍需继续使用实例选 `false`（保存环境后不关闭实例）；接受保存后关闭实例选 `true`。取值应在创建前确定，不要假定改模板即改变已有实例的保存行为；已创建实例如何调整查官方资源定义与 PAI 操作文档。

排查「保存后实例意外关闭」：先还原 `Properties.SaveImage` 经参数/变量传入后的最终取值。为 `true` 且业务保存后仍需继续使用实例时，与该现象一致；为 `false` 时不要归因于该字段；未设置时省略默认未知（官方摘录未给出），先查官方资源定义确认默认再判断归因，不要直接排除。其他原因另行核实，本页不推断。取值只决定保存后是否关闭，不据此推断计费、数据/镜像保留或停机时长（查[PAI 官方文档](https://help.aliyun.com/zh/pai/)）。业务未明确该运维语义时不主动添加。

## 输出

创建资源可通过 `Fn::GetAtt` 输出：`Accessibility`、`Datasets`、`EcsSpec`、`EnvironmentVariables`、`ImageUrl`、`InstanceId`、`InstanceName`、`InstanceUrl`、`JupyterlabUrl`、`Labels`、`PaymentType`、`TerminalUrl`、`UserVpc`、`WebIDEUrl`、`WorkspaceId`。`Ref` 该资源返回 `InstanceId`，可作为同模板数据源的查询输入或栈输出来源。输出资源实际返回的属性时用 `Fn::GetAtt` 取上列属性名（实例 ID 为 `InstanceId`），不用 `Ref` 或输入参数替代返回值。`Instance` 只是类型末段，实例 ID 的属性名是 `InstanceId`；`Fn::GetAtt`/`Ref` 的目标是 `Resources` 下声明的逻辑 ID。

输出项字段以[ROS Outputs 语法](https://help.aliyun.com/zh/ros/user-guide/outputs)为准：`Value` 必需，`Condition` 等按调用方要求；官方语法没有 `Export` 字段，不要因「导出/交付」字样或输出名新增导出块，该限制只约束输出块字段。实例按业务开关条件化创建时，启用门槛按 `Conditions` 中各条件的实际表达式（开关取何值才创建）选定，不按条件名或旧稿沿用；已声明匹配条件时复用它，不新增等价条件。资源与引用其输出的输出项使用同一 `Condition`；条件为假时不要保留对 `InstanceId`、`InstanceUrl` 等创建资源输出的无条件引用（[ROS 条件说明](https://help.aliyun.com/zh/ros/user-guide/conditions)）。

`InstanceUrl`、`JupyterlabUrl`、`TerminalUrl`、`WebIDEUrl` 是访问入口类输出；`PaymentType` 的输入输出边界见[查询已有 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/query-existing-dsw-instance.md)。

## 容易踩的坑

- 不要把 API/SDK 参数名推断为 ROS 层级，嵌套路径按官方 schema 写全。
- 参数绑定逐项对应：`EcsSpec`、`ImageUrl`、`InstanceName` 各读承载规格、镜像、名称的来源，不要把业务开关、实例名或其他字段误绑到 `EcsSpec`；调用方改用另一输入承载某属性时，只把该属性改绑到点名输入，原参数声明按要求保留（即使不再被引用），其余参数、属性、条件与输出原样保留；输出新建实例的 `InstanceId` 时，`Fn::GetAtt`/`Ref` 目标必须是本栈创建该实例的资源，指向数据源只会回读被查询实例。
- 本页未覆盖的字段、规格或镜像取值再查[核对 PAI-DSW 资源定义与取值](knowledge://clouds/aliyun/products/pai/verify-dsw-resource-schema.md)，无法确认时保持未知。
