# 按条件启用角色与资源组查询

产品入口与资源组选型见[阿里云资源管理（Resource Management）](knowledge://clouds/aliyun/products/resourcemanager/resourcemanager.md)「核心选型」。

## 何时采用

同一模板服务多环境，调用方用 `String` 环境参数（可用 `AllowedValues` 限定）决定是否创建角色或执行资源组查询；条件不成立的资源不创建、不执行。调用方未要求条件时不声明 `Conditions`，无需按本页排查。管控策略的条件创建与引用处置见[按条件创建管控策略](knowledge://clouds/aliyun/products/resourcemanager/control-policy-conditional.md)。

资源组场景先分清目的：只传已有资源组 ID 时无需声明数据源，调用方直接传 ID；需要账号、状态、标签等元数据才查询。选型与属性判断见[查询已有资源组](knowledge://clouds/aliyun/products/resourcemanager/query-resource-group.md)「只传组 ID 与查询元数据」，查询目标绑定与账号 ID 输出核对见同页「调用方绑定与输出核对」。查询只在部分环境启用、下游用状态或标签做分账与启用判断、资源组又可能在栈外变更时，另按本页「资源组查询启用后的刷新决策」核对栈更新是否取到最新元数据。

## 条件链与语义核对

逐环节核对，任一不一致可致条件永不成立或启用环境颠倒：

1. 调用方实际取值 → `Fn::Equals` 的比较字面量（`Ref` 环境参数）→ 字面量须在参数 `AllowedValues` 中，拼写、大小写一致。
2. 资源所挂 `Condition` 名与 `Conditions` 声明逐字一致，不另造同语义条件；调用方要求保留的条件与参数不因排查删除。
3. 名称一致仍须核语义：字面量须对应调用方要求启用该资源的环境（创建角色或执行查询），挂成另一个合法条件会颠倒启用环境；资源与输出各挂不同条件时，先按启用语义判定哪方挂错并修正，再确认该环境跳过是否预期。

最短常见示例：

```json
"Conditions": {"IsProduction": {"Fn::Equals": [{"Ref": "Environment"}, "prod"]}}
```

控制参数误绑到业务属性的修正见[创建资源管理角色](knowledge://clouds/aliyun/products/resourcemanager/create-role.md)「调用方绑定与引用一致性」。

## 下游引用处置：角色

被跳过资源的 `Ref`/`Fn::GetAtt` 引用项须携带与该资源同名且启用语义正确的 `Condition`，否则栈失败。

1. **全模板引用清单**：查 `Fn::GetAtt` 第一元素为该角色逻辑 ID 的表达式与直接 `Ref` 该角色的位置，覆盖其他资源 Properties 与全部 Outputs（不能只看 Outputs）；逐项记录引用属性（`Arn`、`RoleId`、`RoleName` 等）、位置与条件状态（同条件/无条件/不同条件）。
2. **逐项择一处置并记录理由**，不同引用项可不同：
   - 同条件跳过：引用项只在新建角色的环境才有意义时，按上述条件规则一并跳过；被跳过资源自身的下游引用继续按清单追查，避免失败点后移。
   - 复用既有角色：引用项在该环境也必须存在、且设计上本就复用栈外既有角色时，由调用方经专用输入参数传入既有标识，引用处改为 `{"Ref": "<参数名>"}`。**标识语义核对**：`Arn` 与 `RoleId` 不可互替，需要哪种与调用方确认；该参数须是调用方为既有标识指定的专用输入，不得挪用新建角色的创建输入（`RoleName` 是角色名，不是 `Arn`/`RoleId`）或其他资源输入（包括资源组 ID）；既有角色须实际存在、策略允许预期主体扮演，且既有授权覆盖下游所需操作与目标资源或资源组范围（云端核实）。
   - 随环境切换：同一引用项需在新建角色输出与既有标识间切换时，条件函数写法官方摘录未确认，先查[ROS 条件（Conditions）官方文档](https://help.aliyun.com/zh/ros/user-guide/conditions)与官方定义，不臆造函数或取值。
   两分支均保留角色自身条件，不为消错删条件或强行创建。
3. **修正后重扫**：按第 1 步清单逐项确认处置已落地、无遗漏项，不用一句“已加条件”代替逐项结论；实际创建与输出以栈事件和返回为准。

先完成标识引用处置，再判断授权：新建与复用两分支都不得仅凭标识可引用视为权限等价。下游要操作资源时，按[核对角色授权就绪](knowledge://clouds/aliyun/products/resourcemanager/role-authorization.md)逐分支核对受信主体、操作、范围、授权来源与状态；本页只处理条件与引用，不证明授权。

## 下游引用处置：资源组查询

对被跳过的 `DATASOURCE::ResourceManager::ResourceGroup`，同样先做全模板引用清单（覆盖其他资源 Properties 与全部 Outputs），再按引用目的分流：

- 只需资源组 ID：复用为该组 ID 声明的专用输入参数，引用处用 `{"Ref": "<参数名>"}`；参数名在调用方点名时逐字保留，未点名时按资源逻辑 ID 拼接属性原名的约定命名，规则见[查询已有资源组](knowledge://clouds/aliyun/products/resourcemanager/query-resource-group.md)「调用方绑定与输出核对」。若下游输出/资源本身也被条件控制，按调用方要求保持条件关联；不要改为引用被跳过数据源的 `ResourceGroupId` 返回值，也不得挪用角色 `RoleId`/`Arn`。
- 需要组元数据（`AccountId`、`Status`、`RegionStatuses`、`Name`、`DisplayName`、`CreateDate`、`Tags`）：引用项必须携带与数据源同名且启用语义正确的 `Condition`，随查询一起跳过；若该环境确实仍需这些元数据，应不跳过查询或改为已核来源，不留无条件 `Fn::GetAtt`，也不得改用角色输出替代。需要标签时另核 `IncludeTags`；启用后是否随栈更新刷新元数据（默认 `Never`，需最新值才显式 `Always`）见下文「资源组查询启用后的刷新决策」；取值与输出语义见[查询已有资源组](knowledge://clouds/aliyun/products/resourcemanager/query-resource-group.md)「依赖与配置判断」「输出与引用」。
- 角色与查询各自核对返回属性：数据源返回组元数据，`RoleId`、`Arn` 属于角色。组 ID 与组元数据的区分及引用写法见[查询已有资源组](knowledge://clouds/aliyun/products/resourcemanager/query-resource-group.md)「只传组 ID 与查询元数据」；输出属性核对见同页「调用方绑定与输出核对」。

依据：[ALIYUN::ResourceManager::Role 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-role) 与[DATASOURCE::ResourceManager::ResourceGroup 资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-resourcemanager-resourcegroup) 的 `Fn::GetAtt` 返回值。

## 资源组查询启用后的刷新决策

适用场景：同一模板仅在治理环境按条件启用 `DATASOURCE::ResourceManager::ResourceGroup`，下游用 `Status`、`RegionStatuses` 或 `Tags` 做分账、启用判断，而资源组可能在栈外被改动（状态、地域状态、标签、显示名变化）。

先纠正误判：**「条件为真」或「发生栈更新」都不等于取到最新元数据**。条件启用、标签返回、更新刷新是三层独立判断，互不替代；条件启用本身不强制 `Always`，只有下游判断必须随栈外变更更新时才显式 `Always`：

1. 条件启用（`Condition`）：只决定本环境是否执行查询。为真才执行只读查询；为假则数据源不创建，没有任何返回属性可引用。它不保证栈更新时重新读取。
2. 标签返回（`IncludeTags`）：只决定查询结果是否包含 `Tags`，默认 `false` 不返回，需要标签内容才显式设 `true`。它不改变结果新旧，也不触发刷新。
3. 更新刷新（`RefreshOptions`）：只决定栈更新时是否重新查询。官方默认 `Never`：更新栈时从不刷新数据源，下游 `Fn::GetAtt` 沿用上次查询结果，可能已过期；`Always`：每次栈更新都重新查询。它不决定标签是否返回。取值语义见[查询已有资源组](knowledge://clouds/aliyun/products/resourcemanager/query-resource-group.md)「依赖与配置判断」。

按启用/跳过分支给出可执行结论：

- 启用分支，下游依赖最新状态、地域状态、所属账号或标签（判断须随栈外变更更新）：显式写 `RefreshOptions: Always`；需要标签时同时显式 `IncludeTags: true`。两个开关互不替代，按本次栈更新是否重查判断：
  - `Never`＋`IncludeTags: false`（默认）：本次栈更新不重查，沿用上次结果；不能靠当前开关补取标签。
  - `Never`＋`IncludeTags: true`：本次栈更新仍不重查；只有上次查询已返回标签时才有 `Tags`，栈外改标签不会随栈更新进入引用。
  - `Always`＋`IncludeTags: false`：每次栈更新重查，但重查不返回 `Tags`，标签判断无值可用。
  - `Always`＋`IncludeTags: true`：每次栈更新重查并返回 `Tags`，是需要最新状态与标签时的组合。
- 启用分支，下游只需查询时点的既有结果（栈外变更不影响判断）：可保留默认 `Never`（可省略该属性），但要接受栈外变更不会进入栈内引用；日后改用最新值时把 `RefreshOptions` 改为 `Always`，该属性允许更新，原地修改步骤见[查询已有资源组](knowledge://clouds/aliyun/products/resourcemanager/query-resource-group.md)「存量栈迁移：切换查询目标与既有资源保护」。
- 启用分支的元数据引用：经 `Fn::GetAtt` 读实际返回属性（`AccountId`、`Status`、`RegionStatuses`、`Name`、`DisplayName`、`CreateDate`、`Tags`），不直接引用数据源自身，也不挪用角色 `RoleId`/`Arn`；输出语义见[查询已有资源组](knowledge://clouds/aliyun/products/resourcemanager/query-resource-group.md)「输出与引用」。
- 跳过分支：该环境无查询结果；`RefreshOptions` 无论省略（默认 `Never`）还是显式 `Never`/`Always`，`IncludeTags` 无论 `false`/`true`，都写在数据源 `Properties` 内并随资源一起不生效，不能靠它们让被跳过的查询返回值。组 ID 需求走调用方传入的既有组 ID 专用输入参数，元数据引用与数据源同条件跳过或改用调用方提供的已核来源，逐项处置见上文「下游引用处置：资源组查询」。不为取最新值删条件、强行启用查询，也不把 `Always` 当补救。

启用分支同时需要标签与最新值时的最短局部片段（常见示例，完整属性定义见官方资源定义）：

```json
"IncludeTags": true, "RefreshOptions": "Always"
```

触发边界：官方把刷新策略的作用时机定义为「资源栈更新」。资源组在栈外的变更不会主动写回栈，也不会触发数据源重新查询；默认 `Never` 下即使发生栈更新也取不到这些变更。要把栈外变更纳入下游判断，须显式 `Always` 并在变更后经由一次栈更新重新查询，核对以栈事件与实际输出（`Status`、`RegionStatuses`、`Tags`）为准。摘录未展开的其他触发时机不作推断，查[数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-resourcemanager-resourcegroup)或 ROS `GetResourceType`。

核对时按启用/跳过分支分别记录：`RefreshOptions` 实际取值或省略时的默认 `Never`、本次栈更新是否重查、`IncludeTags` 是否返回 `Tags`、下游 `Fn::GetAtt` 是同条件跳过/改用已核来源/读取实际返回属性；不用一句「已刷新」代替逐项结论。

依据：[DATASOURCE::ResourceManager::ResourceGroup 资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-resourcemanager-resourcegroup)的 `RefreshOptions`（默认 `Never`）、`IncludeTags`（默认 `false`）与返回值清单。
