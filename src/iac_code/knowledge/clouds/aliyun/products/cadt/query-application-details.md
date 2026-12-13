# 按应用 ID 查询应用详情（CADT）

返回主入口：[云速搭 CADT（BPStudio）](knowledge://clouds/aliyun/products/cadt/cadt.md)。

## 何时采用

- 用户已有 CADT 应用（无论是否本栈创建，例如在控制台或其他栈中创建），需要在 ROS 模板中读取该应用的状态、名称、资源组等详情，用于输出或供其他资源引用：声明 `DATASOURCE::BPStudio::Application`。
- 该数据源只读，不创建、修改或部署应用，也不代表运行时健康已验证。与相邻操作的区分：
  - 新建应用：用 `ALIYUN::BPStudio::Application` 依据模板创建，见[创建 CADT 应用与查询模板](knowledge://clouds/aliyun/products/cadt/create-application.md)；本数据源不能替代创建。同栈新建的应用直接引用创建资源的 `Fn::GetAtt` 输出即可，无需再加详情数据源。
  - 查询模板元数据：用 `DATASOURCE::BPStudio::Template` 按 `TemplateId` 查询；本数据源按 `ApplicationId` 查询的是应用详情，不是模板详情。查询键与可用输出都不可混用。

## 依赖与查询条件

依据[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-bpstudio-application)与 ROS 资源目录属性摘要核对：

- `ApplicationId`（String，必填）：要查询的应用 ID，是唯一必填查询条件，需指向已存在的 CADT 应用。可由调用方参数提供（`Ref` 已声明的 String 参数），也可引用同栈创建应用资源的 `ApplicationId` 输出。缺失不满足 schema 约束；本页不验证该应用的存在性与访问权限。
- `RefreshOptions`（String，可选）：资源栈更新时数据源的刷新策略，仅两个有效值：
  - `Never`（默认值）：更新栈时从不刷新数据源，输出沿用已有查询结果；栈更新期间读到的应用状态可能是旧值。
  - `Always`：每次更新栈时都重新查询应用详情。

  取舍：只读取应用 ID 等一次性标识时，默认 `Never` 即可；需要在栈更新时拿到最新 `Status` 等易变详情（例如应用状态可能已变化、下游引用依赖最新状态），显式设为 `Always`。不写该属性即采用默认 `Never`，仅在需要控制刷新行为时写入，不主动补默认值。该属性仅影响栈更新时的数据源刷新行为，不影响应用本身。

两个属性均为 `Resources.<逻辑ID>.Properties` 的直接 String 标量，无嵌套配置对象或列表项。

## 输入绑定与参数命名

属性名不等于参数名：`ApplicationId`、`RefreshOptions` 是 `Properties` 下的属性键，参数名是 `Parameters` 下的声明键，两者分属不同层，不能因属性叫 `ApplicationId` 就认定必须再声明一个同名参数。逐个输入按下面顺序核对（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-bpstudio-application)、[Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）：

1. **显式绑定优先**：调用方已为某个属性指定参数名时，该属性直接 `Ref` 那个已声明的参数，参数名逐字沿用，不改写、不另起别名；参数类型与属性类型一致，本数据源两个输入均为 String。调用方只给出参数名而未给出参数定义时，按该名称在 `Parameters` 中声明（类型随属性定义，必填则不写 `Default`），仍不得改用默认命名或另建同义参数。
2. **专用参数按官方属性类型承载单值**：调用方说明某参数「交付」某属性时，它就是该属性的取值入口，`Type` 随官方属性类型（本数据源两个输入均为 String 标量），属性值直接 `Ref` 它；不得仅凭参数名形似「上游/流水线输入」就把它改判为 Json 信封。不要把单值包装成 Json 参数再拆键还原：[`Fn::GetJsonValue`](https://help.aliyun.com/zh/ros/user-guide/function-getjsonvalue) 的官方定义是解析 JSON 字符串、取第一层键对应的值，适用于从 JSON 字符串（如资源返回数据）中取字段；只有属性本身是对象/列表，或调用方明确说明该参数承载多字段结构化载荷时，才用 `Json` 参数并按调用方指定的方式取值。`NoEcho` 等元数据只按调用方对该参数的要求写入，不为套用「Json 参数开启 NoEcho」一类要求把 String 属性升格为 Json（[Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
3. **禁止重复默认参数**：已被显式绑定的属性不得再生成默认命名的参数，否则同一属性出现两个输入来源，取值可能分歧，还会多出未被消费的冗余参数。
4. **其余输入才用默认命名**：只有调用方未指定参数名的输入才按调用方给定的默认命名约定声明新参数；命名约定来自调用方要求，不是产品 schema。参数类型遵循官方属性定义，本数据源两个输入均为 String 标量，按默认命名新建的供值参数同样用 `String`。
5. **必填性看默认值而不是标志位**：`ApplicationId` 必填，缺失不满足 schema 约束；参数必填性只靠「不写 `Default`」表达（未传值且无默认值时 ROS 报错）。`Required` 仅在控制台前端体现效果、不参与参数校验，调用方要求「必填参数」时无 `Default` 即已满足，不得为此写入；`Description`、`Label` 等说明性元数据同为可选，调用方未逐项指定时不补。属性可选性与参数必填性是两层判断：`RefreshOptions` 不写即默认 `Never`，不主动补默认值，但其供值参数仍可按调用方要求必填、无默认值；`AllowedValues` 不得超出官方枚举 `Always`、`Never`，排列顺序按调用方要求执行。
6. **不要误用另一资源的输入**：本数据源输入只有 `ApplicationId` 与 `RefreshOptions`。`TemplateId` 是模板数据源与创建应用的输入键，`TopoUrl`、`ImageUrl` 是创建应用的必填输入，都不能填进本数据源的 `Properties`。

核对方法：先正向逐项检查 `Properties` 中每个属性的引用目标（调用方指定的参数、按命名约定声明的参数或资源输出），再反向核对每个已声明参数都被引用或为调用方明确要求，排除为已显式绑定属性重复生成的默认参数，并确认参数定义只含调用方要求及类型、取值约束所需字段（含 `Type` 与官方属性类型一致，标量属性直接 `Ref` 供值参数而非 Json 取键）。

## 输出引用

`Fn::GetAtt` 可用输出仅限以下五项，不得引用列表之外的属性：

- `Status`：应用状态（状态取值枚举未在离线摘录中给出，不推断完整枚举）。
- `ApplicationName`：应用名。
- `ResourceGroupId`：资源组 ID。
- `ImageUrl`：数据库中图片地址（官方描述）。
- `ApplicationId`：应用 ID。

核对输出引用时，以 `Fn::GetAtt` 第一个元素逻辑 ID 对应资源类型的实际输出列表为准，不得套用另一资源的输出列表：向本数据源取 `TemplateId`、向创建资源取 `Status` 均不合规。输出取值用 `Fn::GetAtt` 读资源返回属性，不用 `Ref` 资源自身替代，也不要用输入参数冒充资源返回值。输入 `ApplicationId` 是查询条件，输出 `ApplicationId` 是回读结果，同名不同义。本数据源没有 `TemplateId`、`TopoUrl`、`TemplateName`、`CreateTime`、`Description` 输出，不得从模板数据源或应用资源的输出列表照搬；与创建资源 `ALIYUN::BPStudio::Application` 相比，详情数据源多 `Status`、少 `TemplateId`，两者输出列表不可互换。需要模板元数据时改用模板数据源。

## 按环境条件启用查询

- 本数据源的 `Properties` 只有 `ApplicationId` 与 `RefreshOptions`（见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-bpstudio-application)），没有环境、模式或部署阶段属性。「只在某个环境读取已有应用」属于模板层设计：由调用方提供的环境参数与 `Conditions` 决定，数据源侧仍只按 `ApplicationId` 查询，不要为此臆造属性或把环境值写进 `Properties`。
- 让数据源资源与引用它的输出使用同一个条件名，使查询与输出的启用范围保持一致；只给资源加条件、输出不加，会让两者的启用范围脱节。核对时把每个引用该数据源的输出列出来，确认其 `Condition` 与资源的条件名逐字相同，且该条件名已在 `Conditions` 中声明。
- `Condition` 与 `Type`、`Properties` 同级，写在资源对象或输出对象上，不是 `Properties` 内的属性（模板层条件语法见[条件（Conditions）](https://help.aliyun.com/zh/ros/user-guide/conditions)）。条件只决定该资源/输出是否参与本次栈操作，不改变查询键语义与可用输出列表，也不影响 `RefreshOptions` 的作用时机（仍只在栈更新时生效）。
- 条件不接管参数供值：官方条件文档说明条件是在模板的 `Resources` 与 `Outputs` 部分与资源关联，未给出参数级条件（[条件（Conditions）](https://help.aliyun.com/zh/ros/user-guide/conditions)）；[Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)说明创建栈时未传值且无默认值的参数会报错。因此把查询按环境开关后，仍要单独核对每个被 `Ref` 的参数是否有取值来源：条件为假不免除无默认值参数的取值，也不要为绕过条件自行给参数补 `Default`（是否给默认值由调用方要求决定，补默认值会改变必填语义）。复核时把「条件启用范围」「参数声明与供值」「输出引用属性」当作三项分别检查，任一项不能替代另一项。

## 最小查询片段与输出声明

以下仅为 `Resources` 内的资源片段与 `Outputs` 内的输出片段，不是完整模板。`AppIdParam` 只是占位符：调用方已指定参数名时逐字替换为该名称，`ApplicationId` 直接 `Ref` 它，不再为同一属性另建默认命名参数；该参数 `Type` 为 `String`、不预设默认值。`AppQuery`、`AppStatus`、`AppId` 同为示例占位符名称。

`Resources` 片段：

```json
"AppQuery": {
  "Type": "DATASOURCE::BPStudio::Application",
  "Properties": {
    "ApplicationId": { "Ref": "AppIdParam" }
  }
}
```

`Outputs` 片段：

```json
"AppStatus": { "Value": { "Fn::GetAtt": ["AppQuery", "Status"] } },
"AppId": { "Value": { "Fn::GetAtt": ["AppQuery", "ApplicationId"] } }
```

- 默认不写 `RefreshOptions`，即按 `Never` 处理；需要每次栈更新重新查询时，在 `Properties` 中加 `"RefreshOptions": "Always"`。
- 输出可替换为 `ApplicationName`、`ResourceGroupId`、`ImageUrl` 中任一合法输出属性；被取属性必须在上方输出列表内。
- 片段只表达查询与输出引用，不宣称部署或运行时结果，查询到的取值以实际应用为准。

## 易错边界

- 把 `ApplicationId` 误填成模板 ID：查模板用 `DATASOURCE::BPStudio::Template`，两者查询对象不同。
- 默认 `Never` 下栈更新不会刷新详情：排查「Status 与实际不一致」时先确认刷新策略，而不是认定查询失败；依赖最新 `Status` 的设计要显式写 `Always`。
- `Status` 只是 CADT 记录的应用状态回读，不代表资源部署成功或运行时健康；本数据源也不触发部署，不能当作创建或部署应用的手段。
- `RefreshOptions` 取 `Always`/`Never` 之外的值、引用上述五个输出之外的属性、或缺少必填 `ApplicationId`，均不合规。
- 为已被调用方显式绑定的属性再生成默认命名参数，或把属性名直接当作参数名另建一个参数：同一属性出现两个输入来源，属于不合规的重复输入。
- 把 String 单值属性包装成 Json 参数再取键还原，或为套用 `NoEcho` 要求升格参数类型：参数类型与官方属性类型不符，引用表达式也随之偏离直接 `Ref`。
- 查询依赖应用已存在；本页不验证应用存在性、权限或运行时状态。
