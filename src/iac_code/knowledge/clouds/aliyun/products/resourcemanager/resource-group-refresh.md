# 资源组查询的刷新决策

产品入口与核心选型见[阿里云资源管理（Resource Management）](knowledge://clouds/aliyun/products/resourcemanager/resourcemanager.md)；条件启用与下游引用处置见[按条件启用角色与资源组查询](knowledge://clouds/aliyun/products/resourcemanager/conditional-deployment.md)，查询选型与属性语义见[查询已有资源组](knowledge://clouds/aliyun/products/resourcemanager/query-resource-group.md)。

## 适用场景与三层判断

适用场景：同一模板仅在治理环境按条件启用 `DATASOURCE::ResourceManager::ResourceGroup`，下游用 `Status`、`RegionStatuses` 或 `Tags` 做分账、启用判断，而资源组可能在栈外被改动（状态、地域状态、标签、显示名变化）。

先纠正误判：**「条件为真」或「发生栈更新」都不等于取到最新元数据**。条件启用、标签返回、更新刷新是三层独立判断，互不替代；条件启用本身不强制 `Always`，只有下游判断必须随栈外变更更新时才显式 `Always`：

1. 条件启用（`Condition`）：只决定本环境是否执行查询。为真才执行只读查询；为假则数据源不创建，没有任何返回属性可引用。它不保证栈更新时重新读取。
2. 标签返回（`IncludeTags`）：只决定查询结果是否包含 `Tags`，默认 `false` 不返回，需要标签内容才显式设 `true`。它不改变结果新旧，也不触发刷新。
3. 更新刷新（`RefreshOptions`）：只决定栈更新时是否重新查询。官方默认 `Never`：更新栈时从不刷新数据源，下游 `Fn::GetAtt` 沿用上次查询结果，可能已过期；`Always`：每次栈更新都重新查询。它不决定标签是否返回。取值语义见[查询已有资源组](knowledge://clouds/aliyun/products/resourcemanager/query-resource-group.md)「依赖与配置判断」。

## 按启用/跳过分支的结论

按启用/跳过分支给出可执行结论：

- 启用分支，下游依赖最新状态、地域状态、所属账号或标签（判断须随栈外变更更新）：显式写 `RefreshOptions: Always`；需要标签时同时显式 `IncludeTags: true`。两个开关互不替代，按本次栈更新是否重查判断：
  - `Never`＋`IncludeTags: false`（默认）：本次栈更新不重查，沿用上次结果；不能靠当前开关补取标签。
  - `Never`＋`IncludeTags: true`：本次栈更新仍不重查；只有上次查询已返回标签时才有 `Tags`，栈外改标签不会随栈更新进入引用。
  - `Always`＋`IncludeTags: false`：每次栈更新重查，但重查不返回 `Tags`，标签判断无值可用。
  - `Always`＋`IncludeTags: true`：每次栈更新重查并返回 `Tags`，是需要最新状态与标签时的组合。
- 启用分支，下游只需查询时点的既有结果（栈外变更不影响判断）：可保留默认 `Never`（可省略该属性），但要接受栈外变更不会进入栈内引用；日后改用最新值时把 `RefreshOptions` 改为 `Always`，该属性允许更新，原地修改步骤见[查询已有资源组](knowledge://clouds/aliyun/products/resourcemanager/query-resource-group.md)「存量栈迁移：切换查询目标与既有资源保护」。
- 启用分支的元数据引用：经 `Fn::GetAtt` 读实际返回属性（`AccountId`、`Status`、`RegionStatuses`、`Name`、`DisplayName`、`CreateDate`、`Tags`），不直接引用数据源自身，也不挪用角色 `RoleId`/`Arn`；输出语义见[查询已有资源组](knowledge://clouds/aliyun/products/resourcemanager/query-resource-group.md)「输出与引用」。
- 跳过分支：该环境无查询结果；`RefreshOptions` 无论省略（默认 `Never`）还是显式 `Never`/`Always`，`IncludeTags` 无论 `false`/`true`，都写在数据源 `Properties` 内并随资源一起不生效，不能靠它们让被跳过的查询返回值。组 ID 需求走调用方传入的既有组 ID 专用输入参数，元数据引用与数据源同条件跳过或改用调用方提供的已核来源，逐项处置见[按条件启用角色与资源组查询](knowledge://clouds/aliyun/products/resourcemanager/conditional-deployment.md)「下游引用处置：资源组查询」。不为取最新值删条件、强行启用查询，也不把 `Always` 当补救。

启用分支同时需要标签与最新值时的最短局部片段（常见示例，完整属性定义见官方资源定义）：

```json
"IncludeTags": true, "RefreshOptions": "Always"
```

## 触发边界与核对记录

触发边界：官方把刷新策略的作用时机定义为「资源栈更新」。资源组在栈外的变更不会主动写回栈，也不会触发数据源重新查询；默认 `Never` 下即使发生栈更新也取不到这些变更。要把栈外变更纳入下游判断，须显式 `Always` 并在变更后经由一次栈更新重新查询，核对以栈事件与实际输出（`Status`、`RegionStatuses`、`Tags`）为准。摘录未展开的其他触发时机不作推断，查[数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-resourcemanager-resourcegroup)或 ROS `GetResourceType`。

核对时按启用/跳过分支分别记录：`RefreshOptions` 实际取值或省略时的默认 `Never`、本次栈更新是否重查、`IncludeTags` 是否返回 `Tags`、下游 `Fn::GetAtt` 是同条件跳过/改用已核来源/读取实际返回属性；不用一句「已刷新」代替逐项结论。

依据：[DATASOURCE::ResourceManager::ResourceGroup 资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-resourcemanager-resourcegroup)的 `RefreshOptions`（默认 `Never`）、`IncludeTags`（默认 `false`）与返回值清单。
