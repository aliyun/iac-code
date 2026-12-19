# 排查 PAI 工作空间成员看不到 DSW 开发机

[返回人工智能平台 PAI 主入口](knowledge://clouds/aliyun/products/pai/pai.md)

团队把同事加入开发机所属工作空间后，同事仍反馈看不到 DSW 开发机时采用本页。成员登记成功、开发机可见与角色授权是三件事：登记成功不等于可见，可见不等于已授权。不要为排查反复添加成员、盲目改动角色，或直接把开发机设为 `PUBLIC` 扩大可见范围。`Accessibility` 两值语义与边界见[选择 PAI-DSW 工作空间内可见性](knowledge://clouds/aliyun/products/pai/choose-dsw-visibility.md)。

本页的必填输入、更新标注与 `Fn::GetAtt` 输出集合已对照[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pai-member)核实，可直接作为 schema 依据。其他部署模式若出现条件必选项，仍按官方资源定义核对。

## 成员资源的用途与配置约束

`ALIYUN::PAI::Member` 用于添加用户到工作空间（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pai-member)）。影响排查与变更设计的已核实约束：

- 资源模式：创建/配置资源，不是只读查询。本组证据未收录对应的 Member 只读数据源；是否另有只读资源以官方 ROS 资源目录为准，未确认时保持未知。
- 必填输入（均位于 `Properties` 下，已对照官方资源页核实）：`Roles`（角色列表，List，官方 `Length` 约束最小 0、最大 7）、`UserId`（用户 ID，String）、`WorkspaceId`（工作空间 ID，String）。必填指属性必须出现；长度下限 0 不表示空角色列表一定被服务接受。
- 更新边界：`Roles` 允许更新，调整角色可经栈更新该属性，不必重建成员登记；`UserId` 与 `WorkspaceId` 不允许更新，须在创建前定稿。“不允许更新”只说明不支持原地更新，具体表现为报错还是替换资源官方摘录未给出，不要推断；确需换用户或换工作空间时先核对官方定义与服务行为，并评估对既有成员登记与下游引用的影响。
- 输入绑定：三个输入各自绑定调用方指定的对应参数。`Roles` 是列表，参数类型用 `Json`，不要写成单个字符串；`UserId`、`WorkspaceId` 用 `String`。三者均为无默认值必填参数：省略 `Default` 即必填，勿加 `Required`——仅前端展示必填、不参与验证，未要求时属多余字段（[ROS 参数定义](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。不要把角色列表绑到无关开关参数或其他资源输入，也不要把 `UserId` 与 `WorkspaceId` 互相混用。成员登记与开发机是两套输入：`EcsSpec`、`ImageUrl`、`InstanceName` 属于 `ALIYUN::PaiDswApi::Instance`，不是成员属性；该实例已核实属性表（见[创建与配置 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/create-dsw-instance.md)）不含 `UserId`，两侧输入不要互相套用，也不要跨资源补必填项。
- 依赖与运行时前提：`WorkspaceId` 指向已存在的工作空间——复用传入已核实 ID，或同栈引用 `ALIYUN::PAI::Workspace` 的 `WorkspaceId` 输出；引用关系已表达创建顺序，不必再写冗余依赖字段。成员加入的工作空间必须与开发机归属的工作空间一致，否则登记成功也看不到该开发机。成员与实例两侧的 `WorkspaceId` 都不允许更新（[实例资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paidswapi-instance)），归属只能在创建前核对确定，不能指望登记后原地改到另一个工作空间。`UserId` 由调用方提供，官方摘录未说明其账号体系或获取方式，不要按显示名称、昵称或邮箱推断。用户与目标工作空间在登记前须已存在；模板结构核对不能证明该前提已满足。工作空间创建、归属与更新约束见[创建与配置 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/create-dsw-instance.md)。

## 用成员输出核对登记结果

`Fn::GetAtt` 可读取的输出（已对照官方资源页核实）：`MemberId`（成员 ID）、`UserId`（用户 ID，官方输出描述为“资源的第一个 ID”）、`DisplayName`（成员显示名称）、`Roles`（角色列表）、`MemberName`（用户名称）、`CreateTime`（创建 UTC 时间，ISO8601 格式）。`MemberId` 是成员登记记录的标识，`UserId` 是被加入用户的标识、与同名输入对应；需要“用户 ID”时读 `UserId`，需要“成员 ID”时读 `MemberId`，两者不可互换。官方返回值表对 `UserId` 的文字描述含糊，这是描述措辞问题而非来源冲突：按属性名与同名输入语义即可定论，不要据描述改读其他属性或另造输出名。输出集合不含 `WorkspaceId`，不要假设能直接输出工作空间归属；`Ref` 该资源返回什么官方摘录未给出，保持未知，不要假设等同于 `MemberId` 或 `UserId`。

核对方法：

- 用户身份：用 `UserId`、`MemberName`、`DisplayName` 确认登记的用户就是反馈问题的同事，而不是同名或相邻账号。
- 角色列表：用 `Roles` 输出与预期角色逐项比对，确认登记的角色与业务预期一致。
- 登记存在与时间：`MemberId`、`CreateTime` 确认成员登记确实存在及其创建时间。
- 工作空间归属：成员输出不含 `WorkspaceId`，回到成员资源创建时绑定的 `WorkspaceId`（不允许更新），与开发机所属 `WorkspaceId` 比对。同栈开发机读创建资源的 `WorkspaceId` 输出；栈外实例按[查询已有 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/query-existing-dsw-instance.md)查询。两者不一致说明加入的不是开发机所属工作空间。

成员登记由控制台、其他栈或其他流程完成时，本栈没有该成员的 `Fn::GetAtt` 输出可读：改按[PAI 官方文档](https://help.aliyun.com/zh/pai/)的工作空间成员管理核对名单与角色，再与开发机所属工作空间比对。不要为了读取名单而新建 `ALIYUN::PAI::Member`（创建/配置资源非查询工具，重复添加行为保持未知，见下文）。

## 分层排查顺序

先分清反馈属于哪一类：「列表里看不到这台开发机」按本页顺序核对成员登记与 `Accessibility`；「能看到但打不开或不能操作」涉及访问入口与权限，不能用成员角色或可见性取值推断。访问入口类输出（`InstanceUrl`、`JupyterlabUrl`、`TerminalUrl`、`WebIDEUrl`）只有创建资源提供，见[查询已有 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/query-existing-dsw-instance.md)。

按以下顺序核对，前一步未确认前不要跳到改角色或改可见性：

1. **先核对成员登记**：按上节用输出确认用户身份、角色列表与登记时间，并核对成员绑定的 `WorkspaceId` 与开发机归属一致，确认指向同一个工作空间，而不是另一个同名或相邻工作空间。登记缺失、用户或工作空间不符时，先修正登记，不要先动开发机配置。
2. **再核对开发机可见性取值**：按[选择 PAI-DSW 工作空间内可见性](knowledge://clouds/aliyun/products/pai/choose-dsw-visibility.md)回读实例 `Accessibility` 实际取值（同栈创建读创建资源输出，栈外实例读数据源输出），不要按名称或用途推断。
3. **判断是否属于预期行为**：`PRIVATE` 下仅自己及管理员可见，普通工作空间成员本就看不到开发机；把同事加入工作空间不会让 `PRIVATE` 开发机对其可见，也不等于授予角色权限。`PUBLIC` 对工作空间所有用户可见。若该同事本身是工作空间管理员，`PRIVATE` 下仍在可见范围内；身份核对按可见性专题读同栈 `ALIYUN::PAI::Workspace` 的 `AdminNames`、`Users` 输出或查官方成员管理，不要从可见性取值反推名单。
4. **确需普通成员可见时再显式改可见性**：按业务显式选择 `PUBLIC`；`PUBLIC` 仅限工作空间所有用户可见，不等于公网开放，也不表达授权。先确认业务确需共享，再经创建资源更新该属性（`Accessibility` 允许更新，见可见性专题），调整前确认对协作范围的影响。可见性调整不是改成员角色。
5. **仍不可见或不可操作时停止推断**：不得推断某角色必然可见或可操作；角色权限映射、重复添加行为与失败错误码按下节保持未知，按实际账号与工作空间向官方资料核实。

字段核对顺序与资料冲突处理见[核对 PAI-DSW 资源定义与取值](knowledge://clouds/aliyun/products/pai/verify-dsw-resource-schema.md)。

## 常见故障与配置排查

按症状定位，约束依据在本页对应小节，不在此重复展开：

- **必填缺失、类型不符或取值无效**：按“成员资源的用途与配置约束”核对三个输入的明确绑定与类型；重点查是否互换 `UserId` 与 `WorkspaceId`，或把实例输入 `EcsSpec`、`ImageUrl`、`InstanceName`、数据源输入 `InstanceId` 套到成员上。
- **输出引用报错或取错值**：按“用成员输出核对登记结果”的已核实输出名引用；下游要登记结果时读资源输出，不要回显输入参数——输出才反映实际登记结果。不要把成员输出名套到 DSW 资源，也不要把 DSW 的 `InstanceId` 当作成员标识（见[查询已有 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/query-existing-dsw-instance.md)）。
- **更新报错或变更不生效**：按“更新边界”核对，`Roles` 可经栈更新、两个 ID 不能原地更新，变更方式先核对官方定义与服务行为。
- **启用条件错配**：成员登记受条件控制时，读取其输出的输出项应与该资源使用同一条件；条件为假时资源被跳过，引用被跳过资源的输出会失败（与数据源条件化同理，见[查询已有 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/query-existing-dsw-instance.md)）。先核对条件表达的是业务要求的启用时机，再按“成员资源的用途与配置约束”核对输入绑定，不要把业务属性绑到启用开关参数。
- **登记成功但看不到开发机**：属于可见性与授权层面，不是成员登记失败，按“分层排查顺序”处理。
- **添加失败、重复添加或角色权限疑问**：按下节保持未知处理，不臆造错误码含义或角色权限。

## 保持未知的边界

- 角色与具体权限的映射、各角色能否看到或操作某开发机：现有官方摘录未给出，保持未知；不得推断某角色必然可见或可操作，也不要用 `Accessibility` 取值反推授权；`Roles` 长度 0–7 只是资源约束，不表达任何权限含义。
- 重复添加同一用户的行为（幂等、报错或覆盖）：官方摘录未给出，保持未知；不要靠反复添加成员来“确保生效”。
- 添加失败的错误码与原因：官方摘录未给出，保持未知；失败时先核对输入绑定与必填项，再查[PAI 官方文档](https://help.aliyun.com/zh/pai/)与[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pai-member)，不要臆造错误码含义。
- 成员登记成功只说明资源操作完成，不能证明开发机可见、角色已授权或运行时可用；这些属于不同层面的核实。
