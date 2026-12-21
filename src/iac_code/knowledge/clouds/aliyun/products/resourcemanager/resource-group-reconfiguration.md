# 资源组改配的标识与引用保护

产品入口与核心选型见[阿里云资源管理（Resource Management）](knowledge://clouds/aliyun/products/resourcemanager/resourcemanager.md)；只读查询、组 ID 直传与元数据语义见[查询已有资源组](knowledge://clouds/aliyun/products/resourcemanager/query-resource-group.md)，查询刷新见[资源组查询的刷新决策](knowledge://clouds/aliyun/products/resourcemanager/resource-group-refresh.md)。调用方点名的逻辑 ID、参数与输出如何逐字保留，未点名参数如何命名，见[查询已有资源组](knowledge://clouds/aliyun/products/resourcemanager/query-resource-group.md)「调用方绑定与输出核对」。

## 何时采用与先决基线

适用：已部署栈内的 `ALIYUN::ResourceManager::ResourceGroup` 要修改显示名，或业务要求更换唯一标识，而下游仍引用旧组 ID。只读查询既有组不是改配手段；多账号组织关系或可扮演身份另按产品入口选型，不用资源组替代。

由栈新建并持续管理单账号资源组时才声明创建类资源。调用方已持有组 ID 时直接经专用输入传给下游；需要 `Status`、`CreateDate`、`Tags` 等元数据时用 `DATASOURCE::ResourceManager::ResourceGroup`。创建资源组不等于把既有云资源迁入该组。

改配前先固定基线，四类标识分列，不用一个「旧组名称」概括：

- 记录旧资源逻辑 ID、旧 `Name`（唯一标识）、组 ID（栈内返回的 `ResourceGroupId`/`Id` 或调用方已核实组 ID）与 `DisplayName`（显示名）。
- 逐项列出全模板引用：承载组 ID 的参数及 `Ref`、创建资源返回组 ID 的 `Fn::GetAtt`、其他资源属性、数据源查询目标、全部 Outputs；条件启用时记录条件状态。
- 每条引用写清目标是组 ID、唯一标识还是显示名；下游属性是否接受组 ID，先查该资源自身官方 schema。
- 模板外的云资源归属、外部系统引用和调用方依赖不在模板内可见，另行以云端证据核对；离线模板核对不能证明组已改名、引用已切换或资源已转组。

## 影响改配的官方字段与输出

官方属性表共列 `DisplayName`、`Name`、`Tags` 三项，必填即 `DisplayName` 与 `Name`；补齐创建模板必填属性时据此即可，不为确认该清单再访问官方页面。标签细节与可运行示例见[ALIYUN::ResourceManager::ResourceGroup 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-resourcegroup)。

- `DisplayName`：必填，显示名，长度 1–30 个字符，可包含汉字、英文字母、数字和短划线（-）；允许更新。
- `Name`：必填，唯一标识，长度 3–12 个字符，必须以英文字母开头，可包含英文字母、数字和短划线（-）；不允许更新。它不是组 ID，也不因显示名更新而变化。
- `Tags`：可选，允许更新；`Key` 必填、`Value` 可选，二者官方标注不可更新。摘录给出创建时最多 20 个标签的常见示例，完整约束查官方定义。标签用于分类分账等管理口径，不是组身份，不能替代唯一标识或组 ID。
- 返回值：`ResourceGroupId` 与 `Id` 均为资源组 ID，`Name` 为唯一标识，`DisplayName` 为显示名，另有 `AccountId`、`RegionStatuses`。下游需要组 ID 时经 `Fn::GetAtt` 点名组 ID 返回属性，或用调用方专用组 ID 输入；官方同义列出 `ResourceGroupId` 与 `Id` 时，调用方逐字点名且确在返回值清单内则照用，未点名时（包括以「资源组 ID」「ResourceGroup 的 ID」描述该返回值）选 `ResourceGroupId`，不为消歧再检索其他产品页面。不得填 `Name`、`DisplayName` 或其他资源标识。官方摘录未展开直接 `Ref` 创建类资源的返回语义，模板已使用时先按栈输出或官方定义核实。
- 创建类与只读查询的输入、输出清单不同；需要 `Status`、`CreateDate`、`Tags` 等查询字段时另用数据源，逐项以各自官方定义核对。

## 只改显示名

`DisplayName` 允许更新，适用于只调整组名展示、不换组身份的场景。更新该属性绑定值时保持 `Name` 与组 ID 引用不变，不把显示名调整当作换组处理；更新后以栈事件和实际输出核对显示名、唯一标识与组 ID。

若显示名由 `DATASOURCE::ResourceManager::ResourceGroup` 读取，默认 `Never` 可能沿用旧结果；是否需要 `Always` 按[资源组查询的刷新决策](knowledge://clouds/aliyun/products/resourcemanager/resource-group-refresh.md)判断。更新失败时先核对长度、字符集和绑定值，不因消错改 `Name`、删除既有资源或重建资源组。

## 更换唯一标识与保护旧组

`Name` 不允许更新。官方摘录未说明既有栈上把 `Name` 改成新值时，栈会原地改名、自动替换还是拒绝更新；三种结果都不得预设。先经官方定义、ROS `GetResourceType` 或实际栈事件核实；调用方提供可控预演或变更预览时，以该预演结果为准。核实结论只对本次模板与栈生效。

核实后按业务目标选择保守路径：

- **保留复用旧组**：业务只需要称呼或展示变化时，不更换 `Name`，只更新 `DisplayName`；旧组 ID 与下游引用继续复用，这是引用影响最小的方案。
- **新建目标组并切换引用**：确需新唯一标识时，用新的资源逻辑 ID 声明 `ALIYUN::ResourceManager::ResourceGroup`，取新组 ID，再按基线逐项切换确需指向新组的下游字段。新组创建成功、输出可读、引用切换完成且外部依赖核验前，保留旧组与原引用；不把删除旧组当作切换前提。
- **预演显示替换或删除**：若可用预演显示旧资源将被替换或删除而旧组仍被引用，先停止本次更新，改走前两条路径；是否可用导入等机制官方摘录未给出，不推断。
- **更新被拒绝或行为不符**：不删条件或既有资源，不挪用另一资源输入消错；回到保留复用或新建目标组路径，并按已核实行为处置。

引用切换只改变模板表达式指向，不表示云资源已经从旧组迁入新组，也不迁移授权或分账口径。需要迁移云资源时，另行核实[资源管理产品指南](https://help.aliyun.com/zh/resource-management/)中资源组相关操作和目标资源能力，并以云端实际归属为准。旧组退役前另行确认无模板引用、无云资源归属、无外部依赖，并核实删除后果；官方摘录未给删除前置条件，不在本页推断。

## 引用切换与核验

- 需要组 ID 的下游属性使用 `ResourceGroupId`/`Id` 返回值或调用方专用组 ID 输入；数据源查询目标改用其 `ResourceGroupId` 输入，存量切换与刷新判断见[查询已有资源组](knowledge://clouds/aliyun/products/resourcemanager/query-resource-group.md)「存量栈迁移：切换查询目标与既有资源保护」。
- 调用方要求保留的原参数、输出与既有配置不因「看起来不再引用」直接删除；新旧组并存期间逐条标注引用属于旧组、新组还是与组无关，避免一半旧一半新却被误判为切换完成。
- 更新后复扫全模板引用，核对栈事件与实际输出：只改显示名时确认 `Name`、组 ID 未变；换标识或新组时确认新 `Name`、组 ID、`DisplayName` 与调用方要求一致，旧引用无残留。
- 云资源归属、授权与账单归属按资源管理侧实际状态核实；模板侧与产品侧结论分开记录，不用栈更新成功替代产品侧核验。

## 易错边界

- 把 `Name` 当组 ID、把 `DisplayName` 当唯一标识，或把二者填入需要组 ID 的下游字段。
- 把 `Name` 不可更新推断为必然原地改名、自动替换或更新失败；官方摘录未给该行为。
- 只改显示名却连带改写组 ID 引用；换标识后漏扫 Outputs、其他资源属性或数据源查询目标。
- 新组、输出与引用未核验前删除旧组，或把引用切换、查询目标切换说成云资源已转组。
- 创建类与只读查询的输入、输出互用，或向创建资源索要 `Status`、`CreateDate`、`Tags` 等查询字段。

依据：[ALIYUN::ResourceManager::ResourceGroup 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-resourcegroup)、[DATASOURCE::ResourceManager::ResourceGroup 资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-resourcemanager-resourcegroup)、[什么是资源管理](https://help.aliyun.com/zh/resource-management/product-overview/what-is-resource-management)。
