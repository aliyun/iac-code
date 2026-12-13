# 查询已有资源组

产品入口与核心选型见[阿里云资源管理（Resource Management）](knowledge://clouds/aliyun/products/resourcemanager/resourcemanager.md)。

## 何时采用：复用已有资源组还是同栈新建

- 复用账号内已存在的资源组：用 `DATASOURCE::ResourceManager::ResourceGroup` 查询其所属账号、名称、状态、标签等元数据，经 `Fn::GetAtt` 供 Outputs 或其他资源属性引用。它是只读数据源，不创建、不修改、不删除资源组；目标资源组须实际存在，离线核对不验证云端存在性。
- 同栈新建资源组：本数据源不适用，应查询资源管理创建类资源的官方 schema 后再声明，数据源不能替代。
- 已有栈上把查询目标从旧资源组切到新资源组（业务重组、成本分摊调整）：只读切换不等于资源迁移，判断步骤见下文「存量栈迁移」小节。
- 与 `ALIYUN::ResourceManager::Role` 无固有依赖，可独立声明；创建角色见[创建资源管理角色](knowledge://clouds/aliyun/products/resourcemanager/create-role.md)。

## 依赖与配置判断

属性全部可选，位于 `Resources.<逻辑ID>.Properties` 下：

- `ResourceGroupId`（string）：要查询的资源组 ID，长度 1–50。要定位目标资源组就显式传入，常见做法是由调用方经 `String` 参数以 `{"Ref": "<参数名>"}` 传入。省略时的查询行为官方摘录未给出，不要推断为查询默认资源组。
- `IncludeTags`（boolean）：查询结果是否包含资源组标签，默认 `false`（不返回）；需要引用 `Tags` 输出时显式设为 `true`。
- `RefreshOptions`（string）：栈更新时数据源资源的刷新策略，官方有效取值为 `Never`、`Always`。默认 `Never`：更新栈时从不刷新数据源结果，引用方可能拿到过期元数据；`Always`：每次栈更新都刷新数据源结果。存量栈切换查询目标时的选择步骤见「存量栈迁移」小节。经参数传入且调用方要求限定取值时，用参数 `AllowedValues` 限定为这两个取值；调用方未要求时不自行添加该字段。

依据：[DATASOURCE::ResourceManager::ResourceGroup 资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-resourcemanager-resourcegroup)。

## 存量栈迁移：切换查询目标与既有资源保护

已部署的栈因业务重组、成本分摊调整等需要把查询目标从旧资源组切到新资源组时，先分清「改查询」与「迁资源」，再按以下顺序判断：

1. 只读保护边界：该数据源仅查询资源组信息，不改动任何资源。切换 `ResourceGroupId` 只是改变读取对象：不会把任何资源迁入新资源组，也不会修改或删除新旧资源组，两组内资源的归属、按组分账与授权关系都不变。资源在资源组之间的实际迁移不在本数据源能力内，迁移途径须另查[资源管理产品指南](https://help.aliyun.com/zh/resource-management/)中资源组相关操作文档核实，不要把「改查询目标」当作「完成资源迁移」。
2. 可否原地更新：官方资源定义的属性表对三个属性的「允许更新」列均标注为是——`ResourceGroupId` 可直接改成新资源组 ID（仍须满足长度 1–50），`IncludeTags` 可按新口径开关标签返回，`RefreshOptions` 可直接把 `Never` 改成 `Always`。三者都可在已有栈上经栈更新原地修改，无需删除重建数据源，逻辑 ID 与下游 `Fn::GetAtt` 引用可保持不变。
3. 输入绑定与下游引用：切换目标一般只需把 `ResourceGroupId` 的 `{"Ref": "<参数名>"}` 改指调用方指定的新输入；调用方要求保留的原有参数继续在 `Parameters` 中声明，不因不再被引用而删除，也不要让新旧输入混用或彼此替代。数据源的输出属性集合不随查询目标变化（仍是 `AccountId`、`Status`、`RegionStatuses`、`Name`、`DisplayName`、`Tags` 等），下游 `Fn::GetAtt` 的逻辑 ID 与属性名都无需改写，变的只是取到的值。若同时调整启用条件，复用模板中已有的 `Conditions` 声明，并让资源与引用其属性的输出保持同一条件，见[按条件启用角色与资源组查询](knowledge://clouds/aliyun/products/resourcemanager/conditional-deployment.md)；参数声明与 `Ref` 语法见[ROS 模板结构（Parameters）官方文档](https://help.aliyun.com/zh/ros/user-guide/overview-10)。
4. 刷新策略选择：默认 `Never` 时栈更新从不刷新数据源结果，切换目标后若沿用默认值，下游可能仍引用切换前的过期元数据，导致成本分摊、授权等判断出错。下游（Outputs 或其他资源属性经 `Fn::GetAtt`）需要引用新目标组的最新状态（`Status`、`RegionStatuses`）、所属账号 `AccountId`、名称或标签时，显式把 `RefreshOptions` 设为 `Always`（每次栈更新都刷新）；需要标签时同时确认 `IncludeTags` 已显式设为 `true`（默认 `false` 不返回标签），否则即使选 `Always` 也取不到 `Tags` 内容。只有下游确实只需既有结果、不随栈更新变化时才保留 `Never`。
5. 更新后核对：以栈事件与实际输出（如 `AccountId`、`Status`）核对下游读到的确是新目标组的元数据，并逐项检查依赖旧组元数据的输出、分账与授权逻辑是否需同步调整。「允许更新」是 ROS 层面结论，云端实际效果以栈更新结果为准；资源是否已实际迁入新组仍须在资源管理侧核实，数据源结果不能证明迁移完成。

依据：[DATASOURCE::ResourceManager::ResourceGroup 资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-resourcemanager-resourcegroup)属性表的「允许更新」列与 `RefreshOptions`、`IncludeTags` 默认值说明。

## 输出与引用

可用输出属性：`AccountId`、`CreateDate`、`DisplayName`、`Name`、`RegionStatuses`、`ResourceGroupId`、`Status`、`Tags`。资源组名称对应 `Name`，显示名对应 `DisplayName`，所属账号对应 `AccountId`。局部写法如 `{"Fn::GetAtt": ["<数据源逻辑ID>", "AccountId"]}`。

`RegionStatuses` 与 `Tags` 的具体嵌套结构官方摘录未展开；引用其内部字段前先查官方定义或 ROS `GetResourceType`。

## 易错边界

- 资源组名称输出是 `Name`，不是 `ResourceGroupName`；不得凭 RAM API/SDK 字段名臆造未列出的属性。
- `Tags` 是否有内容取决于 `IncludeTags`；未开启标签查询时不要假定能取到标签内容。
- `RefreshOptions` 默认即 `Never`：未显式设置时栈更新不刷新结果，资源组侧变化不会反映到已有结果；存量栈切换目标后沿用默认值，下游可能仍引用旧组的过期元数据，见「存量栈迁移」小节。
- 切换目标后重建数据源或改写下游 `Fn::GetAtt` 的属性名：三属性均允许原地更新，输出属性集合也不随目标变化，需要改的只是输入绑定与刷新策略，见「存量栈迁移」小节。
- 把切换 `ResourceGroupId` 当作资源迁移：数据源只读，新旧资源组及组内资源归属都不变，实际迁移途径另查官方文档，见「存量栈迁移」小节。
- 按条件启用查询时，引用其属性的输出须带相同条件，见[按条件启用角色与资源组查询](knowledge://clouds/aliyun/products/resourcemanager/conditional-deployment.md)。
- 创建类与只读查询的输入、输出清单不同：`RoleId`、`Arn` 是 `ALIYUN::ResourceManager::Role` 的输出，本数据源输出列表不含这两项；两类资源的输入参数与返回属性不可互用，逐项以各自官方定义为准。
