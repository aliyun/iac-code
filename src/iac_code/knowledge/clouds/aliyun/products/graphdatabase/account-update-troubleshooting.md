# GDB 账号配置更新与故障排查

本页处理修改已有资源栈中 GDB 账号配置的场景：判断哪些属性变更能原地生效、哪些会触发替换或失败，更新前用更改集预览核对替换影响，更新失败或账号被意外重建后按属性逐项定位。产品入口与资源选型见[图数据库 GDB 主参考](knowledge://clouds/aliyun/products/graphdatabase/graphdatabase.md)。

## 何时采用本页

- 更新已有资源栈，修改 `ALIYUN::GraphDatabase::Account` 的账号名、密码、描述或所属实例 ID。
- 账号资源更新失败，需要定位是哪个属性变更导致。
- 更新后账号被意外重建（删除旧账号、创建新账号），应用连接中断。
- 仅新建账号、不涉及已有栈更新时，按主参考的选型与依赖说明操作，无需本页。

## 官方允许更新约束

官方 [`ALIYUN::GraphDatabase::Account`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-graphdatabase-account) 文档的“允许更新”列给出：

- `AccountPassword`：允许更新 = 是。修改密码原地更新生效，账号不重建。
- `AccountName`：允许更新 = 否。不能原地改名，须按有计划的替换处理。
- `AccountDescription`：允许更新 = 否。仅改描述也不能原地更新，不要因它只是描述信息就假设可随意修改。
- `DbInstanceId`：允许更新 = 否。相当于在另一实例上重建账号，不是“移动账号”。

即仅账号密码允许原地更新。对不支持直接修改的属性，ROS 提供替换更新：删除旧资源后重新创建，资源物理 ID 变化，且需显式启用（控制台更新流程在“配置资源栈”区块开启，创建更改集时选择“是否启用替换更新”，见[替换更新资源](https://help.aliyun.com/zh/ros/user-guide/perform-a-replacement-update-for-a-stack-resource)）。未启用替换更新时，此类变更不会原地生效，按更新失败处理（具体错误以资源栈事件为准）；启用后旧账号被删除、新账号重建：应用连接中断，依赖旧账号名/密码的连接配置失效；改名后旧账号名失效，引用旧账号名的数据源、栈输出与应用配置都需同步调整。实际表现以更改集预览与资源栈事件为准，不要凭字段名假设。

用 API/CLI 控制该开关时，对应 `CreateChangeSet` 的可选参数 `ReplacementOption`：取值 `Enabled`、`Disabled`，仅在 `ChangeSetType` 为 `UPDATE` 时生效（[CreateChangeSet](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-createchangeset)）。官方同时说明“修改更新的优先级高于替换更新”，因此开启替换更新不会把 `AccountPassword` 这类允许更新的属性变更变成删除重建，密码轮换不必担心被开关牵连。`ReplacementOption` 的默认值为 `Disabled`（不允许替换更新），即未显式开启该开关时，不可更新属性的变更按更新失败处理而非删除重建；确需允许替换时显式传 `Enabled`。无论取何值，都以更改集预览确认实际变更动作。

## 核对顺序与工具选择

判断账号属性能否原地更新时按以下顺序取证，不跳步、不凭字段名或 API/SDK 参数推断：

1. 官方资源页的“允许更新”列：[`ALIYUN::GraphDatabase::Account`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-graphdatabase-account) 已给出上述四个属性的结论，日常判断以此为准。
2. 需要机器可读确认，或核对官方页未列出的属性时，查询 ROS 资源定义：`aliyun ros GetResourceType --ResourceType ALIYUN::GraphDatabase::Account`。返回的 `Properties.<属性名>` 含 `Required`、`Type`、`UpdateAllowed`、`Immutable`、`Constraints` 等字段，`UpdateAllowed` 为 `false` 即“允许更新 = 否”（命令与字段结构见[官方 CLI 参考](https://help.aliyun.com/zh/ros/developer-reference/cli-reference/)）。账号类型的具体返回值以实际查询为准，本页不抄录未核实的 schema 输出；账号名/密码的长度与字符集约束同样按此查询，不臆造。
3. 文档或 schema 结论与预期不符、或涉及同栈联动影响时，以更改集预览的实际变更动作作为最终判据（见下文更改集预览一节）；两者冲突时先复核模板与参数值的真实差异，不要直接执行更新。

工具选择：只判断“某属性能不能改”用官方资源页或 `GetResourceType`；判断“本次更新会不会重建账号、波及哪些资源”必须用更改集预览，资源定义不体现具体变更动作与联动影响。

## 按属性可更新性分流的处理决策

- 只改 `AccountPassword`（原地更新分支）：修改密码属性值或其引用的参数值后更新栈，账号本身不重建。更新生效后应用侧需同步使用新密码，否则出现认证失败——这类连接中断来自凭据不一致，不是资源替换。密码参数可设 `NoEcho: true` 避免回显（是否写入以用户要求为准），并核对参数引用与取值传递正确。
- 改 `AccountName`（不可更新分支）：无法原地改名。确需改名时按“新建账号 + 应用迁移 + 下线旧账号”处理：在模板中新增目标名称的账号资源（新逻辑 ID），应用切换并验证后再移除旧账号资源；不要直接修改原资源的 `AccountName` 并期望原地生效。
- 改 `AccountDescription`（不可更新分支）：同样进入替换/失败分支。描述非业务必需时保持原值不动；确需变更时按替换流程评估影响，或接受账号重建窗口。
- 改 `DbInstanceId`（不可更新分支）：相当于把账号迁移到另一实例，不能原地更新。应在目标实例上新建账号资源，完成迁移后再下线原实例上的账号资源；不要依赖替换更新完成“迁移”，替换会删除原实例上的账号。
- 混合变更：同一次更新既有密码又有不可更新属性的改动时，整体按不可更新分支处理；先拆出密码变更单独原地更新，不可更新属性的变更单独走替换/迁移流程，避免一次更新同时触发重建与凭据变化，放大连接中断面。替换/迁移类变更安排在维护窗口执行。

## 更新前：用更改集预览核对替换影响

更改集（Change Set，亦称变更集）用于在更新生效前预览影响，可确认是否会删除或替换关键资源；只有更改集执行成功后更新才真正生效，执行前仍可检查、修改模板或放弃（[使用更改集更新资源栈](https://help.aliyun.com/zh/ros/user-guide/create-a-change-set)）。操作步骤：

1. 比对新旧模板与参数值，逐项列出账号四个属性的实际变化；`Ref` 指向的参数值变化同样构成属性变更，不能只 diff 模板文本。
2. 按上方允许更新取值逐项分类：仅 `AccountPassword` 变化可原地更新；出现任何不可更新属性变化即进入替换/失败分支。
3. 为目标栈创建更改集：控制台在目标资源栈的“更改集”页签单击“创建更改集”，在“配置更改集”区块设置失败时回滚、是否启用替换更新等策略；或调用 `CreateChangeSet` 并设 `ChangeSetType` 为 `UPDATE`（指定栈名、地域、模板与更改集名）。
4. 查看更改集详情（`GetChangeSet`，控制台“检查并确认”页面），逐项核对账号资源的变更动作：仅密码变更应表现为原地修改；若预览显示替换或删除重建，核对是否改动了 `AccountName`、`AccountDescription`、`DbInstanceId`，并确认是否波及同栈数据源或其他关键资源。
5. 替换影响不可接受（账号重建、应用连接中断）时，不执行该更改集：先核对影响面——哪些应用使用该账号连接、删除重建期间的中断窗口、是否改走“新账号并行切换”方案；再把不可更新属性恢复为原值，仅保留密码变更后重新创建更改集预览。确认变更动作与预期一致后再执行更改集（`ExecuteChangeSet`）。

## 更新失败后：按属性逐项比对定位

1. 读取资源栈事件与错误信息，确认失败资源的逻辑 ID、类型与失败阶段，区分失败发生在账号资源本身还是联动资源（数据源、输出）。
2. 逐项比对新旧模板与参数中该账号资源的 `AccountName`、`AccountPassword`、`AccountDescription`、`DbInstanceId`，找出被改动的不可更新属性；若含此类变更且未启用替换更新，首要原因即不可更新属性：回退该变更或改走上文的新增资源流程；同时核对本次更新的替换更新开关（控制台“是否启用替换更新”或 `CreateChangeSet` 的 `ReplacementOption`），确认走的是失败分支还是替换分支。这是确定性约束，输入未变的原样重试不会成功：重试前先确认已回退不可更新属性、显式启用替换更新，或改走新增资源流程。
3. 仅改 `AccountPassword` 仍失败：核对密码参数引用与取值传递；密码长度、字符集、复杂度等服务端校验规则先通过[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-graphdatabase-account)或 ROS `GetResourceType` 核实再下结论，不臆造约束。
4. 账号被意外重建（物理 ID 变化、应用连不上）：检查本次更新是否触及不可更新属性（尤其 `AccountName`、`DbInstanceId`）且启用了替换更新；确认后同步恢复应用连接，调整引用旧账号名的数据源与栈输出，并评估旧账号的善后。
5. 更新成功后验证应用连接；同栈若有 `DATASOURCE::GraphDatabase::Account` 查询该账号：账号替换或改名会使其 `AccountName` 查询目标失效，需同步调整；`RefreshOptions` 为 `Never` 时栈更新不刷新数据源，其输出可能过期，按业务改为 `Always` 或另行触发刷新（定义见[数据源官方文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-graphdatabase-account)）。

## 边界

- 更新操作作用于已有栈与已存在的 GDB 实例；本页不改变创建期的资源依赖规则（`DependsOn` 隐式/显式判定见主参考），不重复依赖示例。
- 预览与离线核对通过不代表部署结果或运行时健康已验证；执行更改集与实际更新是独立环节。

## 官方来源

- `ALIYUN::GraphDatabase::Account`（属性必填与“允许更新”列）：https://help.aliyun.com/zh/ros/developer-reference/aliyun-graphdatabase-account
- `DATASOURCE::GraphDatabase::Account`（`RefreshOptions`）：https://help.aliyun.com/zh/ros/developer-reference/datasource-graphdatabase-account
- 替换更新资源（显式启用、删除重建、物理 ID 变化）：https://help.aliyun.com/zh/ros/user-guide/perform-a-replacement-update-for-a-stack-resource
- 使用更改集更新资源栈（`CreateChangeSet`、`ChangeSetType=UPDATE`、预览与执行）：https://help.aliyun.com/zh/ros/user-guide/create-a-change-set
- CreateChangeSet API（`ReplacementOption` 取值与生效条件、修改更新优先级）：https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-createchangeset
- ROS CLI 参考（`GetResourceType` 命令与 `UpdateAllowed` 等属性字段）：https://help.aliyun.com/zh/ros/developer-reference/cli-reference/
- 什么是更改集（预览影响、执行后生效）：https://help.aliyun.com/zh/ros/user-guide/change-set-management/
- 产品入口：[knowledge://clouds/aliyun/products/graphdatabase/graphdatabase.md](knowledge://clouds/aliyun/products/graphdatabase/graphdatabase.md)
