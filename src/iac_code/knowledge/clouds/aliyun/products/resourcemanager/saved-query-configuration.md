# 自定义查询模板的配置约束与条件启用

产品入口与核心选型见[阿里云资源管理（Resource Management）](knowledge://clouds/aliyun/products/resourcemanager/resourcemanager.md)「核心选型」；通用条件链、预期跳过与引用处置沿用[按条件启用角色与资源组查询](knowledge://clouds/aliyun/products/resourcemanager/conditional-deployment.md)「条件链与语义核对」。本页处理 `ALIYUN::ResourceManager::SavedQuery` 的用途、字段约束、多环境条件启用、被跳过模板的下游引用与创建/搜索边界。

## 何时采用与依赖边界

- 需要由资源栈管理生命周期，并把查询表达式沉淀为自定义查询模板时，声明 `ALIYUN::ResourceManager::SavedQuery`。仅执行搜索、获取资源清单、读取既有模板元数据或复用栈外模板，不因治理环境存在而自动声明本资源；本类型创建并配置模板，不是只读查询数据源。
- 同一模板服务多环境时，仅在调用方指定要沉淀查询表达式的治理环境创建模板；多个环境都需要模板时按环境分别条件启用，并分别满足名称唯一性，不能因复用同一表达式而忽略目标环境语义。
- 官方摘录未给出本类型与资源目录、管控策略、委派管理员、角色或资源组的固有栈依赖；组合部署按各资源定义和调用方绑定逐项核对，不新增未证实依赖。
- 资源中心支持跨账号、跨产品、跨地域搜索资源；该能力说明搜索场景，不代表创建模板即执行搜索或返回资源清单。

## 字段与输出核对

属性写在 `Resources.<逻辑ID>.Properties` 顶层；调用方给业务别名时仍映射到官方 schema 名称，不按别名改写字段：

- `Expression`：String，必填，允许更新，是模板的查询表达式。表达式语法、运算符与完整取值不在本页转述，按[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-savedquery)核对。
- `SavedQueryName`：String，必填，允许更新，是模板名称；长度 1 到 64 个字符，可包含字母、数字、下划线（`_`）和连字符（`-`），且模板名称必须唯一。官方未说明唯一性的账号、目录或资源中心范围，跨环境复用或改名前先查官方定义与产品指南，不推断冲突行为。
- `Description`：String，可选，允许更新；提供时长度为 1 到 256 个字符。是否提供按调用方意图与治理需要决定，不因可选而自动填占位值。

调用方指定的专用输入逐项绑定到对应属性；环境或控制开关参数只用于条件比较，不得替代 `SavedQueryName`、`Expression` 或 `Description`。

参数取舍：只写必填与调用方明确要求的属性、参数/输出字段、条件与依赖；「无默认值的必填参数」用不设 `Default` 表达（未传值且无默认值时 ROS 报错），不据此补写 `Required: true`：官方定义中 `Required` 只影响控制台参数配置页面的必填展示、不影响参数校验，仅调用方逐字点名该字段时才写。`AllowedValues`、`MinLength`、`MaxLength`、`AllowedPattern`、`Label`、参数定义 `Description`、`AssociationProperty` 等参数级约束与元数据字段同样只在调用方明确指定时写入；`SavedQueryName` 的长度与字符规则、`Description` 的长度规则是属性值核对依据，不自动搬成参数约束。写法见[ROS 模板结构（Parameters）官方文档](https://help.aliyun.com/zh/ros/user-guide/overview-10)。

声明前核对本次名称不与既有自定义查询模板冲突；后续更新仍按同一规则核对，并用 `UpdateTime` 等实际返回与栈事件确认变更，不以字段允许更新推定云端已更新。

属性与输出命名防错：官方属性名是 `SavedQueryName`，返回标识是 `SavedQueryId`，不要写成 `Name`、`QueryName`、`QueryId` 等同义缩写，也不得挪用其他资源的输入或输出；`SavedQueryId` 是返回值，不是创建输入。需要复用既有模板或只读查询时，先核对对应官方类型或调用方方案。

输出经 `Fn::GetAtt` 读取实际返回属性：`Description`、`Expression`、`CreateTime`、`UpdateTime`、`SavedQueryId`、`SavedQueryName`。需要模板 ID 用 `SavedQueryId`，需要模板名称用 `SavedQueryName`，两者不可互替；不直接引用资源自身，也不用未核实别名。

输出条目只写调用方明确要求的字段与正确性必需的关联；`Value` 是输出项必需字段，`Description`、`Label` 等为可选展示字段（官方输出语法见[ROS 输出官方文档](https://help.aliyun.com/zh/ros/user-guide/outputs)），调用方限定输出字段时不自动补可选元数据。

输出取模板 ID 的最短局部片段（常见示例，`<模板逻辑ID>` 按实际逻辑 ID 替换，完整语法见[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-savedquery)）：

```json
"Value": {"Fn::GetAtt": ["<模板逻辑ID>", "SavedQueryId"]}
```

## 条件启用与预期跳过

先按调用方意图核对启用环境，再核对条件链，最后核对字段；顺序颠倒容易把其他治理动作误当作本环境要创建模板：

1. **环境语义**：记录调用方要求创建自定义查询模板的环境，不以条件名猜测语义。仅启用资源目录、管控策略、委派管理员、角色或资源组查询的环境，不因这些治理配置存在而自动需要 `SavedQuery`。
2. **条件链**：调用方实际环境取值 → `Fn::Equals` 比较字面量 → 字面量在参数 `AllowedValues` 中且拼写、大小写一致 → 资源所挂 `Condition` 名与 `Conditions` 声明逐字一致，并确认字面量对应要求创建模板的环境；挂成另一个合法条件会该建不建、不该建反而建。资源与输出同时受开关控制时挂同一条件。
3. **字段完整性**：条件成立的环境必须提供 `Expression` 与 `SavedQueryName`，满足名称长度、字符与唯一性；需要描述时提供 1 到 256 个字符的 `Description`。
4. **分流**：调用方明确该环境不需要模板时，条件为假是预期跳过，不是模板创建失败，不能为消错删条件、删参数或强行创建。调用方要求创建但条件为假、比较字面量错绑、条件名不一致或必填字段缺失，是配置错误，修正绑定、字面量或字段，不另造同语义条件。模板启用但创建失败时，核对必填字段、名称唯一性与长度字符规则、可选描述长度及属性名书写；跳过与否看条件语义，字段问题看属性约束，两层不混用。

## 被跳过模板的下游引用

模板被跳过时没有 `SavedQueryId` 等返回值。先做全模板引用清单，覆盖其他资源 `Properties` 与全部 `Outputs` 中 `Fn::GetAtt` 第一元素为该模板逻辑 ID 的表达式和直接 `Ref` 该资源的位置，逐项记录引用属性与条件状态，再逐项处置：

- 引用只在创建模板的环境有意义：给引用项挂与资源同名且启用语义正确的 `Condition`，随模板一起跳过；被跳过资源自身的下游引用继续按清单追查，避免失败点后移。
- 跳过环境仍需要模板 ID：由调用方提供经核实的既有 `SavedQueryId` 专用输入，或改为已核来源，或先确认该环境本应创建模板；不得引用被跳过资源的输出，也不得把 `SavedQueryName`、`Expression`、角色 `RoleId`/`Arn`、资源组 ID 或环境参数当作模板 ID。
- 需要随环境在新建输出与既有 ID 间切换时，条件函数写法先查[ROS 条件（Conditions）官方文档](https://help.aliyun.com/zh/ros/user-guide/conditions)与资源定义，不臆造函数或取值。
- 两分支均保留模板自身条件，不为引用消错删除条件；修正后按清单重扫，确认没有无条件引用残留；实际创建、更新与输出以栈事件和返回为准。

## 创建与搜索的边界

`ALIYUN::ResourceManager::SavedQuery` 的官方语义是创建自定义查询模板。创建成功只说明模板存在并返回模板元数据；官方返回值清单没有资源清单或搜索结果字段，也未声明创建时自动执行查询。需要搜索结果时，另行核对资源中心的官方操作入口、权限与调用方式，并按实际调用结果验证；不要把 `SavedQueryId`、`Expression` 或 `UpdateTime` 输出解释为资源已返回、搜索已执行或权限已满足。

## 未核实项

以下内容官方摘录未覆盖，不推断补写：名称唯一性的适用范围与冲突报错细节、自定义查询模板的前置开通与权限、执行搜索的 API/控制台流程、是否存在对应 ROS 查询资源、模板共享、跨账号使用或删除后的行为。查[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-savedquery)、[资源管理产品指南](https://help.aliyun.com/zh/resource-management/)或 ROS `GetResourceType`。

依据：[ALIYUN::ResourceManager::SavedQuery 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-savedquery)的创建语义、必填与允许更新结论、名称和描述约束、`Fn::GetAtt` 返回清单；[什么是资源管理](https://help.aliyun.com/zh/resource-management/product-overview/what-is-resource-management)的资源中心搜索能力；参数与输出字段语义见[ROS 模板结构（Parameters）官方文档](https://help.aliyun.com/zh/ros/user-guide/overview-10)与[ROS 输出官方文档](https://help.aliyun.com/zh/ros/user-guide/outputs)；条件链与被跳过引用处置沿用[按条件启用角色与资源组查询](knowledge://clouds/aliyun/products/resourcemanager/conditional-deployment.md)。
