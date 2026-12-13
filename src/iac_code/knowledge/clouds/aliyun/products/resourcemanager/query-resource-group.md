# 查询已有资源组

产品入口与核心选型见[阿里云资源管理（Resource Management）](knowledge://clouds/aliyun/products/resourcemanager/resourcemanager.md)。

## 何时采用：复用已有资源组还是同栈新建

- 复用账号内已存在的资源组：用 `DATASOURCE::ResourceManager::ResourceGroup` 查询其所属账号、名称、状态、标签等元数据，经 `Fn::GetAtt` 供 Outputs 或其他资源属性引用。它是只读数据源，不创建、不修改、不删除资源组；目标资源组须实际存在，离线核对不验证云端存在性。
- 同栈新建资源组：本数据源不适用，应查询资源管理创建类资源的官方 schema 后再声明，数据源不能替代。
- 与 `ALIYUN::ResourceManager::Role` 无固有依赖，可独立声明；创建角色见[创建资源管理角色](knowledge://clouds/aliyun/products/resourcemanager/create-role.md)。

## 依赖与配置判断

属性全部可选，位于 `Resources.<逻辑ID>.Properties` 下：

- `ResourceGroupId`（string）：要查询的资源组 ID，长度 1–50。要定位目标资源组就显式传入，常见做法是由调用方经 `String` 参数以 `{"Ref": "<参数名>"}` 传入。省略时的查询行为官方摘录未给出，不要推断为查询默认资源组。
- `IncludeTags`（boolean）：查询结果是否包含资源组标签；需要引用 `Tags` 输出时显式设为 `true`。
- `RefreshOptions`（string）：栈更新时的刷新策略，schema 合法取值为 `Always`、`Never`。`Never` 表示栈更新时不刷新查询结果，引用方可能拿到过期信息；默认值与 `Always` 的完整语义官方摘录未给出，选择前查官方定义。经参数传入且调用方要求限定取值时，用参数 `AllowedValues` 限定为这两个取值；调用方未要求时不自行添加该字段。

依据：[DATASOURCE::ResourceManager::ResourceGroup 资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-resourcemanager-resourcegroup)。

## 输出与引用

可用输出属性：`AccountId`、`CreateDate`、`DisplayName`、`Name`、`RegionStatuses`、`ResourceGroupId`、`Status`、`Tags`。资源组名称对应 `Name`，显示名对应 `DisplayName`，所属账号对应 `AccountId`。局部写法如 `{"Fn::GetAtt": ["<数据源逻辑ID>", "AccountId"]}`。

`RegionStatuses` 与 `Tags` 的具体嵌套结构官方摘录未展开；引用其内部字段前先查官方定义或 ROS `GetResourceType`。

## 易错边界

- 资源组名称输出是 `Name`，不是 `ResourceGroupName`；不得凭 RAM API/SDK 字段名臆造未列出的属性。
- `Tags` 是否有内容取决于 `IncludeTags`；未开启标签查询时不要假定能取到标签内容。
- 选 `Never` 时栈更新不刷新结果，资源组侧变化不会反映到已有结果。
- 按条件启用查询时，引用其属性的输出须带相同条件，见[按条件启用角色与资源组查询](knowledge://clouds/aliyun/products/resourcemanager/conditional-deployment.md)。
- 创建类与只读查询的输入、输出清单不同：`RoleId`、`Arn` 是 `ALIYUN::ResourceManager::Role` 的输出，本数据源输出列表不含这两项；两类资源的输入参数与返回属性不可互用，逐项以各自官方定义为准。
