# 查询已有资源组

产品入口与核心选型见[阿里云资源管理（Resource Management）](knowledge://clouds/aliyun/products/resourcemanager/resourcemanager.md)。

## 何时采用：只传 ID、查询元数据还是同栈新建

- 只需把已有资源组 ID 交给下游：不必声明 `DATASOURCE::ResourceManager::ResourceGroup`，判断与引用写法见下文「只传组 ID 与查询元数据」。
- 需要资源组元数据：才声明本数据源，查询其所属账号、唯一标识/显示名、状态、标签等元数据，经 `Fn::GetAtt` 供 Outputs 或其他资源属性引用；返回属性与适用判断见下文「只传组 ID 与查询元数据」「输出与引用」。它是只读数据源，不创建、不修改、不删除资源组；目标资源组须实际存在，离线核对不验证云端存在性。
- 同栈新建资源组：本数据源不适用，应查询资源管理创建类资源的官方 schema 后再声明，数据源不能替代。
- 已有栈上把查询目标从旧资源组切到新资源组（业务重组、成本分摊调整）：判断步骤见下文「存量栈迁移」小节。
- 与 `ALIYUN::ResourceManager::Role` 无固有依赖，可独立声明；创建角色见[创建资源管理角色](knowledge://clouds/aliyun/products/resourcemanager/create-role.md)。

## 只传组 ID 与查询元数据

按下游真正需要的值决定是否查询，先区分「组 ID」与「组元数据」两类需求：

- **只需组 ID**（下游资源属性、输出或外部系统只要资源组标识）：调用方经专用 `String` 参数传入既有组 ID，引用处写 `{"Ref": "<参数名>"}`，不声明本数据源。官方定义中 `ResourceGroupId` 既是查询输入也在返回属性中；调用方已持有组 ID 时，为取回该 ID 而启用只读查询不新增标识信息，还引入目标组须存在、可读以及数据源须启用（条件场景）的额外要求。
- **需要组元数据**（`AccountId`、`Status`、`RegionStatuses`、`Name`、`DisplayName`、`CreateDate`、`Tags`）：才声明本数据源，并按需配置 `IncludeTags`、`RefreshOptions`。下游用于分账、授权、状态判断或标签判断时，经 `Fn::GetAtt` 引用这些实际返回属性，写法见「输出与引用」。
- **查询被条件跳过时**：仍需组 ID 的下游改用调用方传入的既有组 ID 专用输入参数（`{"Ref": "<参数名>"}`），不要引用被跳过数据源的任何返回（包括其 `ResourceGroupId` 输出）；需要组元数据的输出或资源属性与数据源同条件跳过，或改为调用方提供的已核来源，不留无条件 `Fn::GetAtt`。条件链核对与全模板引用清单见[按条件启用角色与资源组查询](knowledge://clouds/aliyun/products/resourcemanager/conditional-deployment.md)「条件链与语义核对」「下游引用处置」。
- **两种需求并存**：ID 引用走输入参数，元数据引用走 `Fn::GetAtt`，不为统一写法把 ID 也绕经数据源。
- 两类需求都不得改用 `ALIYUN::ResourceManager::Role` 的 `RoleId`、`Arn`、`RoleName`：角色标识与资源组 ID 语义不同，角色输出也不含组元数据。

依据：[DATASOURCE::ResourceManager::ResourceGroup 资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-resourcemanager-resourcegroup)属性表与返回值清单。

## 调用方绑定与输出核对

- 调用方点名的数据源逻辑 ID、参数名、输出名与引用表达式逐字保留；业务场景词只描述需求语境，不是 ROS 类型、逻辑 ID 或属性名，未点名的资源、参数与字段不得据此补写；但调用方用来指名资源的名称仍是逻辑 ID，须逐字保留、不得改用类型短名，见[创建资源管理角色](knowledge://clouds/aliyun/products/resourcemanager/create-role.md)「调用方绑定与引用一致性」。调用方要求「无默认值的必填输入」时，必填性用不设 `Default` 表达，不要自动翻译成 `Required: true`；`Required`、`MinLength`/`MaxLength` 等参数元数据仅在调用方逐字点名时写入，也不把资源属性的长度或取值约束自动映射为参数字段。参数语义见[ROS 模板结构（Parameters）官方文档](https://help.aliyun.com/zh/ros/user-guide/overview-10)。账号 ID 的返回属性名是 `AccountId`，完整 `Fn::GetAtt` 写法见「输出与引用」。
- 区分「属性名」与「参数名」：调用方只点名要把 `ResourceGroupId` 属性传给本数据源而未点名参数名时，该组 ID 是外部输入，为它声明专用 `String` 参数且不设 `Default`；参数名按资源逻辑 ID 拼接属性原名的约定命名（例如逻辑 ID 为 `GroupQuery` 时是 `GroupQueryResourceGroupId`），属性用 `{"Ref": "<该参数名>"}` 绑定。调用方明确以「参数」点名时才逐字保留该名；不要把属性名自动当作未点名参数的参数名，也不复用角色或其他资源的输入。
- `ResourceGroupId` 是本数据源的查询输入。同一模板还声明其他资源时，先核对这些资源自身 schema 是否包含资源组字段，不能因语义相近把组 ID 绑定到无关属性；`ALIYUN::ResourceManager::Role` 的输入与输出均不承载资源组 ID 或组元数据。
- 需要账号 ID 时按「输出与引用」读取实际返回属性 `AccountId`；不要直接引用数据源资源自身，也不要用 `ResourceGroupId` 返回值替代账号、状态、标签等元数据。查询被条件跳过后的 ID 与元数据处置见[按条件启用角色与资源组查询](knowledge://clouds/aliyun/products/resourcemanager/conditional-deployment.md)「下游引用处置」。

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
3. 输入绑定与下游引用：切换目标一般只需把 `ResourceGroupId` 的 `{"Ref": "<参数名>"}` 改指调用方指定的新输入；调用方要求保留的原有参数继续在 `Parameters` 中声明，不因不再被引用而删除，也不要让新旧输入混用或彼此替代。数据源的输出属性集合不随查询目标变化（仍是 `AccountId`、`Status`、`RegionStatuses`、`Name`、`DisplayName`、`Tags` 等），下游 `Fn::GetAtt` 的逻辑 ID 与属性名都无需改写，变的只是取到的值。若同时调整启用条件，条件复用与资源/输出的条件关联见[按条件启用角色与资源组查询](knowledge://clouds/aliyun/products/resourcemanager/conditional-deployment.md)「条件链与语义核对」；参数声明与 `Ref` 语法见[ROS 模板结构（Parameters）官方文档](https://help.aliyun.com/zh/ros/user-guide/overview-10)。
4. 刷新策略选择：切换目标后沿用默认 `Never`，下游可能仍引用切换前的过期元数据，导致成本分摊、授权等判断出错。下游（Outputs 或其他资源属性经 `Fn::GetAtt`）需要新目标组的最新状态（`Status`、`RegionStatuses`）、所属账号 `AccountId`、名称或标签时，显式把 `RefreshOptions` 设为 `Always`；需要标签时同时确认 `IncludeTags` 已显式设为 `true`，否则即使选 `Always` 也取不到 `Tags` 内容。只有下游确实只需既有结果、不随栈更新变化时才保留 `Never`。取值语义见「依赖与配置判断」。
5. 更新后核对：以栈事件与实际输出（如 `AccountId`、`Status`）核对下游读到的确是新目标组的元数据，并逐项检查依赖旧组元数据的输出、分账与授权逻辑是否需同步调整。「允许更新」是 ROS 层面结论，云端实际效果以栈更新结果为准；资源是否已实际迁入新组仍须在资源管理侧核实，数据源结果不能证明迁移完成。

依据：[DATASOURCE::ResourceManager::ResourceGroup 资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-resourcemanager-resourcegroup)属性表的「允许更新」列与 `RefreshOptions`、`IncludeTags` 默认值说明。

## 输出与引用

可用输出属性：`AccountId`、`CreateDate`、`DisplayName`、`Name`、`RegionStatuses`、`ResourceGroupId`、`Status`、`Tags`。`ResourceGroupId` 是资源组 ID，`Name` 是唯一标识，`DisplayName` 是显示名，`AccountId` 是所属账号 ID；语义不可互换，`ResourceGroupId` 也不替代其他元数据。局部写法如 `{"Fn::GetAtt": ["<数据源逻辑ID>", "AccountId"]}`。

`RegionStatuses` 与 `Tags` 的具体嵌套结构官方摘录未展开；引用其内部字段前先查官方定义或 ROS `GetResourceType`。

## 易错边界

- 只需组 ID 却声明数据源、查询被条件跳过后仍从 `Fn::GetAtt` 取组 ID 或元数据、把 `RoleId`/`Arn` 当资源组 ID：分别按「只传组 ID 与查询元数据」处理。
- `Name` 是资源组唯一标识，`DisplayName` 是显示名；不得臆造 `ResourceGroupName` 或凭 RAM API/SDK 字段名推断未列出属性。
- `Tags` 是否有内容取决于 `IncludeTags`；未开启标签查询时不要假定能取到标签内容。
- 存量栈切换目标的三类误判：沿用默认 `Never` 而拿到旧组过期元数据、为切换而重建数据源或改写下游 `Fn::GetAtt` 属性名、把改查询目标当作资源迁移；判断与处置见「存量栈迁移」小节。
- 按条件启用查询时的条件核对与下游引用处置，见[按条件启用角色与资源组查询](knowledge://clouds/aliyun/products/resourcemanager/conditional-deployment.md)「下游引用处置」。
- 创建类与只读查询的输入、输出清单不同：`RoleId`、`Arn` 是 `ALIYUN::ResourceManager::Role` 的输出，本数据源输出列表不含这两项；两类资源的输入参数与返回属性不可互用，逐项以各自官方定义为准。
