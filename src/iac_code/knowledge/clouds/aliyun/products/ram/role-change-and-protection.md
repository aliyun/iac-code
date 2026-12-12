# 既有 RAM 角色的纳管、配置变更与删除保护

返回产品入口：[访问控制 RAM](knowledge://clouds/aliyun/products/ram/ram.md)。

本页针对 `ALIYUN::RAM::Role` 的三类操作：把账号中已存在的手工角色纳入 ROS 模板管理、修改受管角色配置、删除或重建角色。事实依据为[官方 ALIYUN::RAM::Role 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ram-role)的属性表；本页给出编写与评审判断，不宣称云端执行结果。

## 何时采用

- 角色已在被业务扮演，只需把 `Arn`/`RoleId` 等信息传给模板其他资源：用 `DATASOURCE::RAM::Role` 按名称只读查询即可，模板不改动角色，风险最低。
- 需要模板中出现该角色的声明（例如统一命名与参数化），但角色不能重建：用 `ALIYUN::RAM::Role` 配合 `IgnoreExisting: true` 避免命名冲突，同时按下文比对差异。
- 希望信任策略与权限完全由模板管理：优先新建受管角色（换名或迁移使用方），而不是指望同名声明覆盖既有配置。

## IgnoreExisting 的语义：避免冲突不是接管

官方取值说明（属性表）：

- `false`：ROS 执行唯一性检查，账号中已存在同名角色时创建报错。
- `true`：不做唯一性检查，存在同名角色时跳过角色创建；并且非 ROS 创建的角色在更新和删除阶段都会被忽略——模板后续修改不会落到该角色，删除栈也不会删除它。
- 默认值未在官方摘录中给出，依赖默认行为前用 `GetResourceType` 核对官方 schema。

由此可得的配置结论（语义推论，非云端验证）：`IgnoreExisting: true` 只是避免命名冲突的共存写法，不是真正接管——模板中写的 `AssumeRolePolicyDocument`、`Policies`、`PolicyAttachments`、`MaxSessionDuration` 不会因此落到既有角色上，删除栈也不会回收该角色的权限。要真正统一配置，需先在 RAM 侧把既有角色对齐到模板期望，或按官方支持的既有资源纳管方式处理；官方 Role 摘录未给出导入语义，不得推断 `IgnoreExisting` 具备接管效果，具体能力与操作以 [RAM 官方文档](https://help.aliyun.com/zh/ram/)与官方 schema 为准。

## 接管前的差异比对

逐项比对现有角色与模板期望，再决定只读引用、先对齐后纳管，还是新建并迁移；差异未比对清楚前不要切换使用方：

1. 名称与描述：`RoleName` 是否逐字一致，`Description` 是否需要变化；两者都不允许更新（见下方更新边界）。
2. 信任策略：`Principal` 的 `RAM`/`Service`/`Federated` 主体及 `Action`、`Effect`、`Condition` 是否与模板一致；差异意味着可扮演者集合变化。
3. 权限：内联 `Policies` 与按名称挂载的 `PolicyAttachments` 分别与现状比对；挂载引用的策略必须已存在，策略自身内容不由本资源属性管理。
4. 会话时长：`MaxSessionDuration` 现值与业务所需是否一致。
5. 标签：`Tags` 现值与期望是否一致。
6. 引用方：哪些资源或流程通过 `Arn`/`RoleId`/角色名引用该角色，迁移时需要同步改哪些引用。

比对可用 `DATASOURCE::RAM::Role` 的输出（含 `Description`、`MaxSessionDuration`、`CreateDate`、`UpdateDate`）辅助判断；数据源输出不含信任策略与策略挂载明细，这部分需经 RAM 控制台或官方 API 核对（入口：https://help.aliyun.com/zh/ram/ ）。

## 属性更新边界

官方属性表的“允许更新”列（仅对 ROS 受管角色生效；被忽略的非 ROS 角色不受模板更新影响）：

- 允许更新：`AssumeRolePolicyDocument`（信任策略）、`MaxSessionDuration`（最大会话时间）、`Policies`（内联权限策略）、`PolicyAttachments`（策略挂载）、`DeletionForce`。
- 不允许更新：`RoleName`、`Description`、`IgnoreExisting`。

影响面与操作判断：

- 信任策略：改变可扮演主体集合。收紧前确认 `Principal` 中的主体仍覆盖正在使用的身份，避免服务无法扮演。
- 会话时长：调整前与扮演方确认所需时长；取值范围与默认值见[信任策略、权限与取值约束](knowledge://clouds/aliyun/products/ram/role-trust-and-permissions.md)。
- 权限：内联策略内容与按名称挂载分开核对；挂载依赖目标策略已存在，策略自身内容的变更不在本资源属性范围内。
- `DeletionForce` 允许更新，但它只影响删除阶段是否强制解除关联策略；启用前按下方保护清单确认。
- “不允许更新”只说明该属性不能原地更新，并不等于必然替换或必然报错。改动这些属性前，先向官方 schema（ROS `GetResourceType`，`ResourceType` 传 `ALIYUN::RAM::Role`，或官方资源文档）确认该资源的变更行为（是否触发替换及替换条件），不凭推断断言替换结果。`IgnoreExisting` 本身也不可更新，创建后不能靠改这个开关补接管。
- 若官方 schema 确认会替换（删除重建）：按新建资源处理，其他资源引用的 `Arn`/`RoleId` 需重新指向，删除旧角色前先走下方检查清单。

## 数据源输出是否同步

`DATASOURCE::RAM::Role` 的 `RefreshOptions` 取值 `Always`/`Never`：`Never` 表示栈更新时从不刷新数据源资源，角色变更后其输出可能仍是旧值；`Always` 的具体行为与默认值未在官方摘录中展开，依赖前核对[数据源官方定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-ram-role)。需要最新值时，先确认刷新策略再依赖输出做判断。

## 删除保护与 DeletionForce

`DeletionForce` 默认 `false`，语义为不强制解除与角色关联的策略；设为 `true` 时删除角色会强制解除关联策略。删除时策略的具体处置与失败行为以官方 schema 与文档为准，不据“默认 false”推断删除一定报错。

删除或重建前的检查清单（逐项确认；操作建议，不代表已执行）：

1. 盘点信任策略中的可信实体（云账号、云服务、身份提供商）与实际正在扮演该角色的工作负载、服务与自动化流程，评估删除窗口内的权限中断影响，确认停用或切换窗口。
2. 记录角色实际关联的系统/自定义策略、信任策略与内联策略内容，作为回滚基线；模板中的 `Policies`/`PolicyAttachments` 与控制台实际挂载可能不一致，以实际状态为准。
3. 确认替代角色或替代授权已就位并可用，再切换引用方（`Arn`/`RoleId`/角色名）。
4. 目标改动若落在允许更新属性上，优先原地更新，避免删除重建。
5. 明确是否允许强制解绑：只有确认关联策略可被解除且业务已切换时，才写 `DeletionForce: true`；否则保留默认 `false`，并按官方文档处理策略解绑。
6. 顺序上先建新角色、重新挂载策略并就绪、切换引用，再删旧角色，避免权限真空。
7. `IgnoreExisting: true` 跳过的非 ROS 角色在删除阶段被忽略：删栈不会删除它、也不会解绑其策略，不要据此以为模板能清理其权限，需在 RAM 侧单独确认。

## 易错边界

- 把 `IgnoreExisting: true` 当接管：它只跳过创建，非 ROS 创建的角色在更新与删除阶段被忽略。
- 把 `DeletionForce: true` 当“安全删除”：它会强制解除关联策略，可能造成权限中断。
- 把 `Description` 当可随手修改的备注、把 `IgnoreExisting` 当更新阶段可切换的开关（两者均不允许更新）。
- 认为删栈必然回收手工角色的权限。
- 属性表之外的属性或嵌套键的变更行为：逐一查官方 schema，不臆造。

## 官方来源

- ALIYUN::RAM::Role（属性表、允许更新列、IgnoreExisting 与 DeletionForce 语义）：https://help.aliyun.com/zh/ros/developer-reference/aliyun-ram-role
- DATASOURCE::RAM::Role（输出属性、RefreshOptions）：https://help.aliyun.com/zh/ros/developer-reference/datasource-ram-role
- 访问控制 RAM 文档入口（控制台/API 核对既有角色配置）：https://help.aliyun.com/zh/ram/
