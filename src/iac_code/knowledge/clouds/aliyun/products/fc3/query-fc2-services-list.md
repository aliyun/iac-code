# 按前缀查询 FC 2.0 服务列表

返回入口：[函数计算 FC ROS 产品参考](knowledge://clouds/aliyun/products/fc3/fc3.md)。

何时采用：目标账号已有按“服务—函数”组织的 FC 2.0 服务，新资源栈只读筛出名称以指定前缀开头的服务，并把名称或服务级配置作为输出或后续选型依据时，使用 `DATASOURCE::FC::Services`（[官方 Schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-fc-services#concept-2f94fd6)）。它只查询，不创建、不修改、不删除、不接管既有服务；FC 3.0 函数是顶层资源、没有服务层，本查询不适用于 FC 3.0 函数列表。新建或变更 FC 2.0 服务、在服务下创建函数、查询指定服务别名，见[使用 FC 2.0 服务与查询别名](knowledge://clouds/aliyun/products/fc3/use-fc2-service-and-aliases.md)。

## 只读查询与随栈创建

- 只读获取既有服务信息 → 只声明 `DATASOURCE::FC::Services`，不要为了“拿到服务信息”在栈内声明 `ALIYUN::FC::Service`。管理资源表达创建与生命周期管理，仅为读取而指向既有服务，可能让栈尝试接管、更新或重建该服务。
- 需要新建服务或修改服务级配置 → 用 `ALIYUN::FC::Service`，下游用其输出关联服务；数据源不能创建或修改服务。是否适合修改既有服务，按管理资源官方 Schema 与栈更新语义核对。
- 创建与只读查询的返回属性分别核对：数据源返回 `ServiceNames`、`Services`；`ALIYUN::FC::Service` 返回 `ServiceId`、`ServiceName`、`Role`、`LogProject`、`Logstore`、`InternetAccess`、`VpcId`、`Tags`。需要单个新建服务的 `ServiceId` 用管理资源输出；需要既有服务列表用数据源输出，不跨资源借用属性名。
- 若查询只在特定环境启用，数据源与其输出可绑定同一 ROS `Condition`；条件表达式写法以 ROS 官方文档为准。
- 本数据源官方 Schema 未声明必填属性；按前缀筛选用 `Prefix`，需要栈更新重查时用 `RefreshOptions`。不要把 `ALIYUN::FC::Service` 的 `ServiceName` 等管理资源输入套到本数据源，也不要为了补必填而新增字段。

## Prefix：前缀匹配与空结果排查

- `Prefix` 是可选字符串，语义是名称前缀过滤：返回的服务名必须以 `Prefix` 开头。官方示例 `Prefix` 为 `a` 时，返回的资源名均以 `a` 开始；这是常见示例，不是取值白名单。匹配是字面前缀，不是包含、后缀、通配、正则或标签过滤。
- 由 ROS 参数传入前缀时，参数类型用 `String`，并在资源 `Prefix` 属性上用 `Ref` 绑定该参数；不要把承载其他语义的输入当作前缀。
- 资源属性可选与模板参数必填是两层含义：数据源 Schema 决定资源 `Prefix` 是否可选；调用契约决定模板参数是否必须传入。要求“无默认值的必填参数”时，只写 `Type` 等必要字段并省略 `Default`，创建资源栈未传值即报错；`Required` 仅影响控制台前端是否显示必填，不参与校验，除明确要求该前端效果外不要额外写入，未要求默认值时也不要补 `Default`（[ROS 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- 调用契约未要求必填时，按契约决定默认值或可选；显式传入前缀不等于自动补 `Required`，也不要把资源属性可选误读为“模板参数不能必填”。
- `Prefix` 只承载名称前缀，不要误绑开关、模式或另一资源的输入；误绑会把其他值当作前缀，常见结果是空列表。输入参数异常时，先逐项核对本资源 `Prefix` 的绑定值、调用方输入与下游输出引用，确认没有把另一资源的输入当作前缀。
- 未设置 `Prefix` 时的完整返回范围官方 Schema 未载明，以官方 Schema 与资源栈配置为准，不在模板中推断过滤条件。
- 查询结果为空时按顺序排查：
  1. 回读 `Prefix` 的参数类型与 `Ref` 目标，确认没有把开关、模式或另一资源的输入当作前缀。
  2. 逐字符核对前缀与既有服务名开头的匹配，包括大小写与分隔符。
  3. 确认部署目标与资源栈配置是否指向存放这些 FC 2.0 服务的账号与地域；查询作用范围以官方 Schema 与资源栈配置为准。FC 3.0 函数没有服务层，不会出现在结果中。
  4. 服务为新建而列表仍为空或过期时，继续核对 `RefreshOptions`。
- 列表为空是合法查询结果；下游按索引取详情前先确认列表非空。离线模板校验只能确认引用与类型合法，不能证明服务存在、不存在或数量。
- 若确无匹配服务，再按业务决定调整 `Prefix` 或创建服务；不要为了读取信息把只读查询替换成管理资源。

## RefreshOptions：栈更新时的刷新策略

- `RefreshOptions` 可选，控制资源栈更新时数据源资源的刷新，有效值为 `Never`、`Always`：
  - `Never`（默认值）：更新堆栈时，从不刷新数据源资源；账号中后续新增或删除的服务不会因一次普通栈更新自动进入旧结果。
  - `Always`：更新堆栈时，始终刷新数据源资源，每次栈更新都重新查询。
- 需要每次栈更新拿到当前列表时，显式设置 `RefreshOptions` 为 `Always`；不写该属性默认 `Never`，不要把“栈更新成功”误读为“列表已刷新”。
- 输出与账号实际不一致时先核对：是否未设 `Always` 而停留在旧结果；新服务名是否满足 `Prefix`；部署目标是否覆盖这些服务。
- 刷新策略只影响数据源重新查询，不创建、不修改、不删除被查询的服务。

## ServiceNames 与 Services 两类输出

- `ServiceNames` 是服务名称列表。下游只需要名称、列表数量或继续做名称筛选时选它，取不到配置字段。
- `Services` 是服务详情列表。需要逐服务判断配置时选它；官方返回数据的元素含 `ServiceName`、`ServiceId`、`Description`、`CreatedTime`、`LastModifiedTime`、`LogConfig`、`VpcConfig`、`InternetAccess`、`NasConfig`、`VendorConfig`、`TracingConfig`。常见含义：`LogConfig` 是函数日志写入的配置，`VpcConfig` 配置后函数可访问指定 VPC 资源，`InternetAccess` 表示是否允许函数访问公网，`NasConfig` 配置后函数可访问指定 NAS 资源，`TracingConfig` 与链路追踪集成后记录请求耗时、冷启动时间等；字段完整定义以官方 Schema 为准。
- 按下游需要选择输出；需要两种信息时可分别引用，但不要用名称列表替代详情列表，也不要把详情列表当名称列表或单个对象使用。
- 用 `Fn::GetAtt` 读取本数据源的 `ServiceNames` 或 `Services`，属性名大小写敏感；不要用 `Ref` 直接引用资源本身替代返回属性，`ALIYUN::FC::Service` 的单服务输出也不能替代本数据源的列表输出，且不能与 `DATASOURCE::FC::Aliases` 的 `AliasNames`、`Aliases` 混用（[Fn::GetAtt 语法](https://help.aliyun.com/zh/ros/user-guide/function-getatt)）。

## 易错边界

- 数据源只读：不能用它创建、修改或删除服务；需要变更服务级配置时用 `ALIYUN::FC::Service` 或对应产品操作。
- 模板报输出属性不存在或不支持时，先分清资源是数据源还是管理资源，再核对该类型官方返回值。
- FC 3.0 无服务层，不要把本数据源用于 FC 3.0 函数信息查询；FC3 查询选型先见入口页。
- 官方 Schema 未载明的字段、枚举或未设置 `Prefix` 的行为，不臆造；先查官方定义再写模板。
