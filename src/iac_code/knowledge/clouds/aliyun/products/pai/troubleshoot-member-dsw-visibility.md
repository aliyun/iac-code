# 排查 PAI 工作空间成员看不到 DSW 开发机

[返回人工智能平台 PAI 主入口](knowledge://clouds/aliyun/products/pai/pai.md)

同事被加入开发机所属工作空间后仍看不到 DSW 开发机，或需核对 `ALIYUN::PAI::Member` 配置与输出时采用本页。该资源用于添加用户到工作空间，是创建/配置资源，不是只读查询；本组证据未收录对应的 Member 只读数据源，是否另有只读资源以官方 ROS 资源目录为准，未确认时保持未知。

若目标不是排查可见性，而是把控制台或其他流程已登记的成员改由资源栈统一维护，先按[迁移已有 PAI 工作空间成员到资源栈](knowledge://clouds/aliyun/products/pai/migrate-existing-workspace-member-to-stack.md)判别所有权与角色基线。新建工作空间后尚未确定登记对象时，先按[判别 PAI 工作空间成员登记对象](knowledge://clouds/aliyun/products/pai/identify-workspace-member-registration-targets.md)区分创建者与受邀协作的 RAM 用户，再进入本页的配置与排查。

本页“配置约束”与“输出与登记核对”已对照[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pai-member)核实，可直接作为 schema 依据；条件化启用按 ROS 条件语义核对。已核实字段无需为字段事实加读其他产品专题或通用参数规范页，也不必重抓官方页面；本页不替代 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)阅读与模板校验。仅当本页标注“保持未知”、摘录截断致语义不明或来源冲突时，才按主入口“关键约束”的查询顺序向外查询；在线资料不可用时以本页已核实结论为准，查询失败不说明资源或字段不受支持。其他部署模式的条件必选项仍以官方定义为准。

## 配置约束（已核实）

- **资源逻辑 ID 与引用**：`ALIYUN::PAI::Member` 是 `Type` 字段的取值，不是模板中的资源逻辑 ID（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pai-member)）；官方示例把资源命名为 `ExtensionResource`，并在该名称上用 `Fn::GetAtt` 读取 `UserId` 等输出，说明资源逻辑 ID 与类型名无关。调用方以「业务对象名 对应 PAI 的 Member」这类表述点名目标资源时，业务对象名才是该资源在模板中的逻辑 ID，句中的 `Member` 只是类型短名：`Resources` 的键、`Condition` 的挂载资源、`Ref` 与 `Fn::GetAtt` 的第一个元素都用该逻辑 ID，`Fn::GetAtt` 的第二个元素才是输出属性名。不要把类型短名 `Member` 改写成资源键或参数前缀，也不要让本页或官方示例的逻辑 ID 覆盖调用方明确指定的名称；回读时以调用方明确给出的逻辑 ID、参数名与引用目标为准。通用绑定规则见[核对 PAI-DSW 资源定义与取值](knowledge://clouds/aliyun/products/pai/verify-dsw-resource-schema.md)。
- 必填与更新：`Roles`（角色列表，List，官方 `Length` 最小 0、最大 7）、`UserId`（用户 ID，String）、`WorkspaceId`（工作空间 ID，String）均在 `Properties` 下且必填；仅 `Roles` 允许更新，调整角色经栈更新即可，不必重建登记，两个 ID 须创建前定稿。长度下限 0 不表示空角色列表一定被服务接受。“不允许更新”只说明不支持原地更新，表现为报错还是替换资源官方摘录未给出，不要推断；换用户或换工作空间先核对官方定义与服务行为，并评估对既有登记与下游引用的影响。
- 输入绑定：三个输入各自绑定调用方指定的对应参数，不互相混用，也不把角色列表绑到无关开关参数或其他资源输入。调用方直接给出一个 `Json` 参数作为 `Roles` 时，`Roles` 直接绑定该参数；仅当调用方明确说明该参数是包含 `Roles` 键的对象时，才用 `Fn::Select` 提取，不要凭参数名、交接场景或其他资源的对象输入增加层级。改绑前逐项核对调用方指定的绑定、其余参数命名和下游引用，确认不是误用另一资源的输入。`Roles` 用 `Json` 列表，不写成单个字符串；`UserId`、`WorkspaceId` 用 `String`。必填性由省略 `Default` 表达，不额外写 `Required`（[ROS 参数定义](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。`EcsSpec`、`ImageUrl`、`InstanceName`（`ALIYUN::PaiDswApi::Instance`）与 `InstanceId`（`DATASOURCE::PaiDswApi::Instance` 的查询输入）都不是成员属性；实例已核实属性集不含 `UserId`，不要跨资源套用或补必填项。
- 依赖与运行时前提：`WorkspaceId` 指向已存在的工作空间——复用传入已核实 ID，或同栈引用 `ALIYUN::PAI::Workspace` 的 `WorkspaceId` 输出；引用已表达创建顺序，不必再写冗余依赖字段。成员加入的工作空间必须与开发机归属一致；两侧 `WorkspaceId` 都不允许更新（[实例资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paidswapi-instance)），归属只能创建前定稿。`UserId` 由调用方提供，官方摘录未说明其账号体系或获取方式，不要按显示名称、昵称或邮箱推断。用户与目标工作空间登记前须已存在；模板结构核对不能证明该前提。工作空间自身字段与更新约束见[创建与配置 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/create-dsw-instance.md)。
- 条件化启用：成员登记受条件控制时，读取其输出的输出项应与该资源使用同一条件，避免引用被跳过资源的输出；先核对条件表达业务要求的启用时机，再核对输入绑定。

## 输出与登记核对

`Fn::GetAtt` 输出集合（已核实）：`MemberId`（成员 ID，标识登记记录）、`UserId`（用户 ID，标识被加入用户、与同名输入对应）、`DisplayName`（成员显示名称）、`Roles`（角色列表）、`MemberName`（用户名称）、`CreateTime`（创建 UTC 时间，ISO8601）。身份核对用 `UserId`、`MemberName`、`DisplayName`，确认登记的是反馈问题的同事而非同名或相邻账号；角色用 `Roles` 逐项比对；登记存在与时间用 `MemberId`、`CreateTime`。`MemberId` 与 `UserId` 不可互换；读取被加入用户的 ID 一律用输出属性 `UserId`。官方把 `UserId` 描述为“资源的第一个 ID”只是措辞差异，不改变属性名与“用户 ID”语义，该映射已核实，无需为确认属性名重抓官方页。`Ref` 该资源返回什么官方摘录未给出，保持未知，不要假设等同于 `MemberId` 或 `UserId`。下游要登记结果时读资源输出，不要回显输入参数；也不要把成员输出名套到 DSW 资源，或把 DSW 的 `InstanceId` 当作成员标识。

工作空间归属不在输出集合中：用成员创建时绑定的 `WorkspaceId` 与开发机所属比对，同栈开发机读创建资源的 `WorkspaceId` 输出，栈外实例按[查询已有 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/query-existing-dsw-instance.md)查询；不一致即加入的不是开发机所属工作空间。

登记由控制台、其他栈或其他流程完成时，本栈没有该成员的输出可读：改按[PAI 官方文档](https://help.aliyun.com/zh/pai/)的工作空间成员管理核对名单与角色，再与开发机所属工作空间比对；不要为读取名单而新建 `ALIYUN::PAI::Member`（重复添加行为见“保持未知的边界”）。

## 分层排查顺序

先分清反馈类别：「列表里看不到这台开发机」按下列顺序核对；「能看到但打不开或不能操作」涉及访问入口与权限，不能用成员角色或可见性取值推断，访问入口类输出仅创建资源提供（见[查询已有 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/query-existing-dsw-instance.md)）。前一步未确认前不要跳到改角色或改可见性；不要反复添加成员、盲目改角色或直接设 `PUBLIC`：

1. **工作空间一致性**：按上文“依赖与运行时前提”中的工作空间归属比对两侧 `WorkspaceId`，确认是同一个工作空间而非同名或相邻；登记缺失、用户或工作空间不符时先修正登记。
2. **角色列表与预期一致**：按上节比对 `Roles` 与预期角色，并确认用户身份、登记存在与时间；不符时先核对登记。
3. **查可见性**：回读实例 `Accessibility` 实际取值，不要按名称或用途推断；两值语义、回读方式与成员/管理员名单核对见[选择 PAI-DSW 工作空间内可见性](knowledge://clouds/aliyun/products/pai/choose-dsw-visibility.md)。成员登记与角色调整都不改变实例的可见范围，也不产生授权，加入工作空间不会让 `PRIVATE` 开发机对普通成员可见。
4. **确需普通成员可见时再显式改可见性**：先确认业务确需共享，再显式选择 `PUBLIC` 并经创建资源更新 `Accessibility`（协作范围影响见步骤 3 的可见性专题）；改可见性不是改成员角色。
5. **仍不可见或不可操作时停止推断**：角色权限映射、重复添加行为与失败错误码按下节保持未知，按实际账号与工作空间向官方资料核实。

## 保持未知的边界

以下官方摘录均未给出，保持未知，不要推断或臆造：

- 角色与具体权限的映射、各角色能否看到或操作某开发机；`Roles` 长度 0–7 只是资源约束，不表达权限含义。
- 重复添加同一用户的行为（幂等、报错或覆盖）。
- 添加失败的错误码与原因；失败时先核对输入绑定与必填项，再查[PAI 官方文档](https://help.aliyun.com/zh/pai/)与[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pai-member)。
