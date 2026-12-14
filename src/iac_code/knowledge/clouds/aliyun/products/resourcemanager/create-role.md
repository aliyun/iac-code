# 创建资源管理角色

产品入口与核心选型见[阿里云资源管理（Resource Management）](knowledge://clouds/aliyun/products/resourcemanager/resourcemanager.md)。

## 何时采用

栈内需要新建一个可被受信主体扮演的角色，并随栈管理其生命周期时，使用 `ALIYUN::ResourceManager::Role`。谁能扮演角色由 `AssumeRolePolicyDocument` 决定；角色名与扮演策略由调用方提供。只是引用已有角色时，由调用方传入其标识即可，无需声明本资源。

本类型只管理角色本身，属性中不含资源组字段，创建角色不依赖资源组；查询资源组见[查询已有资源组](knowledge://clouds/aliyun/products/resourcemanager/query-resource-group.md)。为角色附加权限策略等其他能力未在官方摘录中确认，需要时查官方资源定义。

## 依赖与配置判断

属性位于 `Resources.<逻辑ID>.Properties` 下，为顶层字段，无嵌套配置对象。官方资源定义的属性表共以下四项，必填仅 `RoleName` 与 `AssumeRolePolicyDocument`，没有其他必填属性；据此即可补齐全部必填项，不必为确认「是否还有额外必填属性」另行联网查询：

- `RoleName`（string，必填）：角色名称。
- `AssumeRolePolicyDocument`（map，必填）：扮演角色的权限策略内容，JSON 对象。可经 `{"Ref": "<Json 参数名>"}` 引用 `Json` 类型参数传入。策略内部结构属于策略文档本身，不是 ROS 属性嵌套；语法以官方策略文档与资源定义为准，策略应只允许预期主体扮演角色。
- `Description`（string，可选）：角色描述，按需写入。
- `MaxSessionDuration`（integer，可选）：角色最大会话时间，取值 3600–43200 秒，默认 3600。需要更长会话时显式设置并核对范围；调用方明确指定时，即使等于默认值也写入。

参数字段取舍：官方取值范围（如 `MaxSessionDuration` 的 3600–43200）是资源属性约束，经参数传值时按该范围核对；参数定义内只写调用方明确要求的字段（如被要求的 `NoEcho`、`AllowedValues`、`MinValue`/`MaxValue`），不自行把范围限制或描述补进参数定义。参数约束字段的语法见官方参数文档与主入口链接的模板参数规范。

必填与默认值：调用方要求外部输入引用“无默认值的必填参数”时，落实方式是对应参数不设置 `Default`——创建资源栈时未传值且模板未定义默认值，ROS 即报错。参数字段 `Required`（取值 true/false）仅影响控制台前端的必填展示，不参与参数校验；调用方未明确要求该字段时，不要因参数必填而额外补写 `Required: true`，在调用方限定只使用要求字段时更是如此。依据[ROS 模板结构（Parameters）官方文档](https://help.aliyun.com/zh/ros/user-guide/overview-10)。

敏感内容处理：扮演策略等敏感参数可按需在参数定义中设置 `NoEcho: true` 避免回显；敏感参数与策略全文不应作为栈输出。

依据：[ALIYUN::ResourceManager::Role 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-role)。属性与约束如有版本差异，以该定义页为准。

## 可用输出

`Fn::GetAtt` 第二元素的合法取值：`Arn`、`AssumeRolePolicyDocument`、`CreateTime`、`Description`、`MaxSessionDuration`、`RoleId`、`RoleName`、`UpdateDate`。常用 `RoleId` 与 `Arn`，局部写法如 `{"Fn::GetAtt": ["<角色逻辑ID>", "RoleId"]}`。

官方摘录未给出 `Ref` 对该角色的返回值；需要角色标识时优先使用上述输出，必要时查官方定义，不要假定 `Ref` 语义。

## 栈更新时的属性变更判断

在已部署的栈上修改角色属性前，先按[ALIYUN::ResourceManager::Role 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-role)属性表的「允许更新」列判断该变更能否原地生效：

- `AssumeRolePolicyDocument`（扮演策略）：允许更新，可在栈更新中原地修改。
- `MaxSessionDuration`（最大会话时间）：允许更新，可原地修改，新值仍须在 3600–43200 秒范围内。
- `RoleName`（角色名）：不允许更新。
- `Description`（描述）：不允许更新。

对不允许更新的属性（`RoleName`、`Description`），不要直接改模板提交，按以下顺序决策，不臆断云端结果：

1. 先经官方资源定义或 ROS `GetResourceType` 核实该属性变更的实际更新行为：是触发资源替换重建，还是更新被拒绝；官方标注与 schema 均未说明时标注“未核实，需查询官方 schema”，不先行执行更新。
2. 若发生替换重建，角色是新建实例，`Arn`、`RoleId` 等输出会随之变化；逐项核对经 `Fn::GetAtt` 引用这些属性的 Outputs、其他资源属性、授权策略及外部系统中固化引用旧 `Arn`/`RoleId` 的位置，先安排引用迁移或同步修改。
3. 确认处置方式与下游影响可接受后，再修改模板执行更新，并以栈事件和实际返回核对结果。

只需调整谁能扮演角色或会话时长时，优先修改允许更新的 `AssumeRolePolicyDocument` 或 `MaxSessionDuration`，避免为改名或改描述触发不必要的处置。“允许更新”仅表示 ROS 层面可原地变更，云端生效情况仍以栈更新结果为准。

## 调用方绑定与引用一致性

- 调用方明确指定的逻辑 ID、参数名、输出名与引用表达式须原样保留，不要替换为“更语义化”的名称或 ROS 类型名。调用方以“某名称对应某产品的某类型、由栈负责新建或配置”点名资源时，该名称就是资源逻辑 ID，不是输出名；输出名由调用方另行指定，即使其中包含资源名或与之相近，也不可把两套绑定互换。类型短名（如 `Role`）只属于 `Type` 字段：`Resources` 下的资源键须逐字等于调用方点名的名称，即使该名称是与类型无关的业务词，也不得以“更贴合类型”为由把资源键改写成类型短名。
- 未单独指定的参数按调用方约定命名，常见约定是资源逻辑 ID 拼接属性原名；参数类型遵循资源定义：整数用 `Number`（如 `MaxSessionDuration`），对象及列表用 `Json`（如 `AssumeRolePolicyDocument`），字符串用 `String`。
- 逐项绑定调用方指定的输入参数：`RoleName`、`Description`、`MaxSessionDuration` 各接自己的输入，`AssumeRolePolicyDocument` 接调用方指定的专用策略输入；不要误用其他资源的输入（如把资源组查询的输入传给角色）。供 `Conditions` 比较用的环境/交付开关类控制参数也不是业务输入，只用于 `Conditions` 比较、不接任何业务属性：它是取值受 `AllowedValues` 限定的 `String` 环境字面量，把它 `Ref` 进 `AssumeRolePolicyDocument` 等 map 属性提供不了策略内容，属于误绑。发现后只改回该属性的引用，按约定命名（资源逻辑 ID 拼接属性原名）指向对应的 `Json` 策略参数；控制参数及其 `Conditions` 引用是条件部署所需，不因修正误绑而删除。
- 输出应读取资源实际返回的属性（角色 ID 对应 `RoleId`），经 `Fn::GetAtt` 获取，第一元素用该资源逻辑 ID，不直接引用资源自身；经调用方同意调整逻辑 ID 时，须同步核对派生命名的参数、全部 `Ref` 与 `Fn::GetAtt` 及条件关联，保持上下游一致。回读模板的顺序：先核对 `Resources` 键逐字等于调用方点名，再核对派生参数名前缀、每个 `Fn::GetAtt` 第一元素与资源/输出的条件关联都用同一个逻辑 ID；任何一处被换成类型短名或其他名称，都要连带改回，而不是只改资源键。
- 输出条目的字段集合同样按调用方要求取舍：调用方限定仅使用要求字段时，Outputs 条目只写被要求的字段与正确性必需的关联（引用条件资源时须携带相同 `Condition`，见[按条件启用角色与资源组查询](knowledge://clouds/aliyun/products/resourcemanager/conditional-deployment.md)），不自行补写输出级 `Description`、`Label` 等元数据。资源属性 `Description` 是角色描述、绑定调用方专用输入，与输出条目的描述元数据是两回事，不要因资源带了该属性就给输出也补描述或标签；输出值仍按上条经 `Fn::GetAtt` 读取资源返回属性。输出条目的完整字段定义见[ROS 模板结构官方文档](https://help.aliyun.com/zh/ros/user-guide/overview-10)。

## 易错边界

- `MaxSessionDuration` 超出 3600–43200 不符合资源定义；经参数传值时按该范围核对。
- 不要把策略内部字段拆成 ROS 资源属性；策略结构问题查官方策略文档，不是资源 schema。
- 输出属性以官方列表为准，不得凭 RAM API/SDK 字段名臆造未列出的属性。
- 按条件启用角色时，其他资源与输出对其属性的引用须逐项核对条件：角色被跳过而引用方既未同条件跳过、也未改接调用方传入的既有角色标识时会失败，排查顺序与选型见[按条件启用角色与资源组查询](knowledge://clouds/aliyun/products/resourcemanager/conditional-deployment.md)的「排查被条件跳过的角色的下游引用」小节。
- 把 `RoleName` 或 `Description` 当作可原地更新的属性直接提交，可能触发替换重建或更新失败；先按「栈更新时的属性变更判断」小节核实处置方式。
- 用类型短名（如 `Role`）充当资源逻辑 ID 替代调用方点名，或改动逻辑 ID 后未同步派生命名的参数与下游 `Ref`/`Fn::GetAtt`，会同时破坏调用方绑定、参数命名与下游引用；落笔与回读都按「调用方绑定与引用一致性」小节逐项核对。
