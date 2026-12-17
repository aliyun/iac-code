# 管理 PAI 工作空间成员

[返回人工智能平台 PAI 主入口](knowledge://clouds/aliyun/products/pai/pai.md)

`ALIYUN::PAI::Member` 把已有用户加入 PAI 工作空间，由资源栈新建并管理该成员关系与角色列表，适合团队用资源栈统一管理既有工作空间与 DSW 实例、需要新增协作者或调整成员角色的场景。它是创建/配置资源，声明即实际把用户加入工作空间，不是只读登记；不创建用户、工作空间或 DSW 实例（[ALIYUN::PAI::Member 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pai-member)）。

## 最短查阅路径

调用方已点名 `ALIYUN::PAI::Member`，用户 ID、工作空间 ID、角色列表由调用方提供（复用既有工作空间），且本次只处理该成员资源时，产品主入口＋本页两页即完整查阅清单：先按下方必填与长度边界写资源声明并逐项绑定参数，再按「输出与引用」用 `Fn::GetAtt` 取所需返回属性，读完即写模板。必填集合与类型、`Roles` 长度 0–7、允许更新标注、返回属性集合与「必填＝参数不设 `Default`」的参数语义本页已按官方资源定义核实，直接采用；不为确认这些结论抓取官方资源页、加载模板技能包，或打开 DSW 创建/查询/迁移专题与通用 ROS 语法页。需要加读的只有三类，按问题触发：同栈创建工作空间或 DSW 实例（读[创建与配置 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/create-dsw-instance.md)）；把已有实例的只读信息纳入本栈（读[查询已有 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/query-existing-dsw-instance.md)）；本页未覆盖的字段或角色取值、资料冲突与运行时取值（读[核对 PAI-DSW 资源定义与取值](knowledge://clouds/aliyun/products/pai/verify-dsw-resource-schema.md)，重试与缺失处理按该页执行）。

## 何时采用与依赖

- **工作空间须已存在**：`WorkspaceId` 指向目标工作空间。复用已有工作空间还是同栈创建 `ALIYUN::PAI::Workspace`，按生命周期所有权判别，工作空间必填字段与创建后不可更新字段见[创建与配置 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/create-dsw-instance.md)：复用时经参数传入已核实 ID（可按该专题记录的 `ListWorkspaces` 查询入口确认）；同栈创建时把成员 `WorkspaceId` 指向工作空间资源的 `WorkspaceId` 输出（`Fn::GetAtt`）。引用关系已建立创建顺序，不再用 `DependsOn` 重复表达。
- **用户须已存在**：`UserId` 指向要加入的用户 ID，本资源不创建用户。用户 ID、工作空间 ID 与角色取值由调用方提供；不要把 DSW 实例 ID、成员 ID 或角色名当作用户 ID 或工作空间 ID。
- **调整既有成员角色**：只改 `Roles`，属允许更新，不必重建成员，见下文更新边界。
- **换人、换空间**：`UserId`、`WorkspaceId` 不允许更新，不能靠原地改这两项实现，见下文更新边界。
- **与 DSW 实例的关系**：实例经 `ALIYUN::PaiDswApi::Instance` 的 `WorkspaceId` 归属同一工作空间；成员资源作用于工作空间成员关系，不创建、修改或重启实例，不要为加人重建实例。加入工作空间也不等于自动可见工作空间内全部实例：实例可见性另由实例自身 `Accessibility` 等配置决定（见创建专题），成员关系不替代该配置。只读查询已有实例用 `DATASOURCE::PaiDswApi::Instance`，边界见[查询已有 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/query-existing-dsw-instance.md)。
- **只读查询成员不用本资源**：只需把已有成员的只读信息引入当前栈时，该创建资源不适用；本组页面未核实成员查询类资源，需要时查[ROS 资源类型索引](https://help.aliyun.com/zh/ros/developer-reference/list-of-resource-types-by-service)，不杜撰类型。

## 必填输入与长度边界

官方属性表标注的必填输入只有三项，均位于 `Properties` 下（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pai-member)）：

- `UserId`（`String`，必填，不允许更新）：要加入工作空间的用户 ID。
- `WorkspaceId`（`String`，必填，不允许更新）：目标工作空间 ID。
- `Roles`（`List`，必填，允许更新）：角色列表，最小长度 0、最大长度 7。

判别要点：

- 三项缺一不可，「按资源定义补齐全部必填属性」对 Member 即补齐这三项；不要因角色可为空而省略 `Roles`。参数化时逐项绑定承载用户 ID、工作空间 ID、角色列表的来源，不互相代用。已覆盖的必填性、类型与长度直接采用，不为「保险」重复抓取该页。
- **必填不等于非空**：`Roles` 最小长度为 0，空列表同时满足必填与长度约束；不要把必填误读为至少授一个角色，也不要为「补齐」虚构角色。空列表是否满足业务授权目标、是否等同移除既有角色，当前资料未核实，不据此推断权限效果。
- **上限 7**：一次填入超过 7 个角色违反最大长度约束；先核对业务是否确需这么多角色，再按官方定义处理，不自行截断凑数。长度按列表元素个数计，不是字符串字符数；`Roles` 是 `List`，经参数传入时先还原最终列表再计数，不要把逗号分隔字符串当作列表。
- **长度约束在传值处生效**：0–7 作用于参数解析后的最终列表，模板里绑定 `Roles` 只表达引用关系，不证明长度合规；角色列表由调用方传入时，在传值处核对元素个数，静态结构核对不能替代这一步。
- **输入与返回值分开**：用户 ID 的输入属性名是 `UserId`；`MemberId` 是 `Fn::GetAtt` 返回值（成员 ID），不是输入属性。不要把 `MemberId` 写进 `Properties`，也不要用返回值名承载用户 ID 输入，否则会缺必填 `UserId`。
- 把这三项参数化时声明类型且不设 `Default`（无默认值即必填，创建栈未传值时 ROS 报错）；`Required` 仅是控制台/前端的必填展示提示，不参与校验也不决定必填性，仅当调用方明确点名该字段或其展示行为时才添加（[Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- 角色名合法取值与权限语义当前资料未枚举，需要具体角色时按官方资源页或 `GetResourceType` 核对，不从工作空间、DSW 实例字段或常见命名推断，也不把常见示例写成完整白名单；成员操作说明查 [PAI 官方文档](https://help.aliyun.com/zh/pai/)。

## 更新边界与生效条件

官方属性表对允许更新的标注（来源同上资源定义）：`Roles` 允许更新；`UserId`、`WorkspaceId` 不允许更新。

- **仅调 `Roles`**：属官方允许更新路径，不必删除重建成员；在 0–7 长度内增删角色（含清空为空列表）按栈更新评估。角色变更后的权限生效时点与业务影响未核实，变更前按官方操作文档确认。
- **改 `UserId` 或 `WorkspaceId`**：换人、换空间不能按「改模板即原地生效」处理；资源栈对这类变更会替换、报错还是采取其他处理，当前资料未核实，不预设结果。需要确认时按官方资源页与 `ROS/GetResourceType` 核对，核对顺序与临时失败重试纪律见[核对 PAI-DSW 资源定义与取值](knowledge://clouds/aliyun/products/pai/verify-dsw-resource-schema.md)，再决定变更方式（例如新增对应成员关系并另行处理旧成员），不把改字段当作默认路径。
- 同批变更夹带不允许更新的字段时，不套用 `Roles` 的允许更新结论。

## 输出与引用

`Fn::GetAtt` 可返回：`MemberId`（成员 ID）、`UserId`（用户 ID）、`CreateTime`（创建 UTC 时间，ISO8601 格式）、`DisplayName`（成员显示名称）、`Roles`（角色列表）、`MemberName`（用户名称）（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pai-member)）。

- 成员 ID（`MemberId`）与用户 ID（`UserId`）是不同输出，显示名称（`DisplayName`）与用户名称（`MemberName`）也不同，按下游需要的语义选择。要输出「用户的 ID」用 `Fn::GetAtt` 指向成员资源逻辑 ID 与 `UserId`。
- 输出资源实际返回的属性用 `Fn::GetAtt` 取上列属性名，不用输入参数替代返回值；`Fn::GetAtt` 的目标是 `Resources` 下声明的逻辑 ID。Member 的 `Ref` 返回语义当前摘录未给出，不预设 `Ref` 能取到用户 ID。
- Member 是创建资源，不套用 DSW 数据源或实例资源的返回属性。本页输入与返回属性名已按官方定义核实，写资源声明与输出直接采用即可，不需要先抓官方页复核拼写或 JSON 结构；完整 YAML/JSON 示例见[官方资源页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pai-member)，只服务本页未覆盖的语法，不是写前核对步骤。

## 容易踩的坑

- 漏填 `Roles`（以为可选），或把「必填」读成至少授一个角色（官方最小长度 0）；一次填入超过 7 个角色，或把逗号分隔字符串当作列表。
- 把 `MemberId` 当输入属性绑定用户 ID，导致缺必填 `UserId`；或把 `UserId` 输出误接为 `MemberId`。
- 以为仅调角色也须重建成员；直接改 `UserId`/`WorkspaceId` 期望原地生效，或预设栈必然替换/报错。
- 给参数加 `Required` 来表达必填：必填性由不设 `Default` 决定，`Required` 只影响前端展示。
- 三项属性未逐项绑定各自来源，把角色列表、用户 ID、工作空间 ID 混绑或互换；或用输入参数替代资源返回值。
- 用成员资源替代工作空间或 DSW 实例资源，或为加人重建实例；三者生命周期与作用对象不同。
- 从 DSW 实例或工作空间字段推断角色取值；角色名集合未核实前保持未知。
