# 查询与复用计算巢服务实例

[返回 ComputeNest 产品入口](knowledge://clouds/aliyun/products/computenest/computenest.md)

`DATASOURCE::ComputeNest::ServiceInstance` 读取已有计算巢服务实例的属性，不创建、修改或接管实例生命周期。其必填输入为 `Properties.ServiceInstanceId`（string），可用输出及刷新策略以[数据源官方 schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-computenest-serviceinstance)为准。只读查询、复用判定与读取实例返回属性以本页为准：本页已给出数据源自己的必填输入、输出列表与嵌套未知范围，只读任务无需打开创建专题；只有需要新建实例或配置创建侧属性时才读[创建与配置服务实例](knowledge://clouds/aliyun/products/computenest/service-instance-deployment.md)。资料查找顺序见入口「资料查找顺序」。

官方定义把它定位为「查询单个服务实例详情」，属性表列出的输入只有 `ServiceInstanceId`（必填）与 `RefreshOptions`（可选），没有按服务类型、来源、套餐或标签筛选的输入：实例只能按 ID 定位，候选实例的枚举与初筛须在调用方或目标服务侧完成。一个数据源资源只查询一个实例；需要比较多个候选实例时，为每个 ID 各声明一个数据源资源，再比对各自输出，不能指望一次查询返回候选列表。

## 查询前提与资源依赖

- **复用外部实例**：由调用方提供服务实例 ID，在数据源中以 `Ref` 引用对应的 `String` 参数。调用方必须提供已存在且符合业务目标的实例 ID；模板中的字符串本身不能证明实例存在，ID 存在也不等于适合复用，适用性按下文「复用前适用性核对」逐项判定。
- **同栈先创建后查询**：用 `Fn::GetAtt` 读取 `ALIYUN::ComputeNest::ServiceInstance` 的 `ServiceInstanceId` 输出，使数据源依赖创建资源（本页占位符不是固定命名）：

  ```json
  "ServiceInstanceId": {"Fn::GetAtt": ["<创建资源逻辑ID>", "ServiceInstanceId"]}
  ```

  不要把创建资源的 `Ref` 返回值假定为实例 ID；现有资料未确认该语义。创建能力见[创建与配置服务实例](knowledge://clouds/aliyun/products/computenest/service-instance-deployment.md)。
- **条件化查询**：查询由条件控制时，条件为假表示不执行查询，依赖查询结果的输出须使用一致条件，避免条件为假时仍求值；数据源仍须显式保留必填的 `Properties.ServiceInstanceId`，条件为假不代表可以改用另一资源类型的属性结构。条件与函数的通用语法见[ROS 模板结构与最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。
- **栈更新刷新**：`RefreshOptions` 取值为 `Never`（默认值，更新资源栈时从不刷新数据源）或 `Always`（更新资源栈时始终刷新数据源），见[数据源官方 schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-computenest-serviceinstance)。默认不刷新意味着栈更新后数据源可能仍保留旧值；只有需要让复用核对在栈更新时重新读取实例最新状态，才显式选择 `Always`。未要求时不填。

## 复用前适用性核对

拿到实例 ID 只说明可以发起查询，不代表实例适合当前业务。核对前先固定目标基准：目标服务类型与来源、所需套餐与模板、计划使用期结束时间、云市场订单关系、代运维与监控要求、目标环境与预期账号；缺少基准时先查目标服务定义或向调用方确认，不能把查询结果自身当作合格标准。下列判据按建议的核对顺序排列。决定直接复用还是新建前，用本数据源的只读输出逐项与目标需求比对（`Fn::GetAtt` 第二元素须在本数据源输出列表内）；任一关键项不符就改选实例或改用创建资源新建，不能仅凭 ID 存在即复用。各输出的完整取值与格式以[数据源官方 schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-computenest-serviceinstance)为准。

- **服务类型与来源**：`ServiceType`（服务类型）、`Source`（服务实例来源）须与目标服务的类型和来源一致；不符说明实例不是目标交付形态，应另选实例或新建。官方摘录未给出二者的取值枚举，比对基准取目标服务定义与官方完整定义，不能据示例推断完整枚举或自拟校验白名单。
- **套餐与模板**：`PredefinedParameterName`（套餐名称）、`TemplateName`（模板名称）标识实例部署所用的套餐与模板，须对应业务所需的套餐和模板；二者与部署参数是不同概念，不可互相替代，也不能凭名称相近推断等价。新建侧如何配置见[创建与配置服务实例](knowledge://clouds/aliyun/products/computenest/service-instance-deployment.md)。
- **许可有效期**：`LicenseEndTime`（许可到期时间）须晚于计划使用期的结束时间，而不是仅晚于当前时刻，否则许可不足以覆盖整个使用期。其时间格式、时区以及是否对所有实例返回未在摘录给出，须查官方定义或实际返回；为空或缺失时不能默认许可长期有效；在确认时间格式与时区之前，不要按字符串直接比较到期时间与计划使用期结束时间。
- **云市场归属**：`MarketInstanceId`（云市场实例 ID）用于识别实例是否关联云市场订单；涉及云市场时核对该 ID 与所购商品实例的对应关系，并考虑订单与计费约束（创建侧订单信息属 `Commodity`，见[创建与配置服务实例](knowledge://clouds/aliyun/products/computenest/service-instance-deployment.md)）。它是只读输出，不是数据源输入；非云市场实例该字段的取值与是否返回未确认。
- **代运维能力与开启状态是两个输出**：`EnableInstanceOps`（服务实例是否有代运维功能）表示是否具备代运维能力，`IsOperated`（服务实例的代运维功能是否开启）表示该能力当前是否已开启。具备能力不等于已开启；业务要求代运维生效时须确认 `IsOperated`，不能只看 `EnableInstanceOps` 就认定已代运维。创建侧的代运维输入见[创建与配置服务实例](knowledge://clouds/aliyun/products/computenest/service-instance-deployment.md)。
- **监控是否已启用**：`EnableUserPrometheus`（是否启用 Prometheus 监控）也是只读输出。业务要求复用实例已接入 Prometheus 监控时核对该输出，不能因创建侧存在同名可选输入就假定已有实例已开启。
- **归属、环境与部署状态佐证**：`UserId`（用户的 AliUid）可核对实例是否属于预期账号，`SupplierUid`（服务商 AliUid）辅助核对服务商归属；`ServiceInstanceName`（服务实例名称）、`ResourceGroupId`（资源组 ID）、`Tags`（用户自定义标签）辅助确认实例属于目标环境或项目，`CreateTime`、`UpdateTime`（创建时间、更新时间）辅助确认是否为预期的那次交付；`StatusDetail`（部署实例的状态描述）与 `Progress`（部署进度，单位 %）辅助判断实例是否处于可复用的部署状态；`Service`（服务信息）、`Parameters`（存储服务部署配置的信息）辅助比对服务与配置。同一服务存在多个候选实例时，先用这些标识收敛候选，再逐项核对上述判据。这些是辅助信息，不替代上述判据；`Tags` 的列表项结构未展开，引用子键前须查 schema。

核对只使用顶层输出；`Outputs`、`Service`、`Parameters`、`NetworkConfig`、`Components`、`Tags` 等嵌套结构的内部键仍未在现有资料展开，引用子键前须另查 schema，不臆造内部键。输出列表与嵌套键以目标版本数据源 schema 为准；本地结论与官方页冲突时按目标版本 schema 修正。本页的输入必填性、顶层输出名称与含义已按[数据源官方 schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-computenest-serviceinstance)核对，可直接用于模板，不必为这些已确认字段再联网复核；仍须查官方完整定义或目标版本 `GetResourceType` 的只有嵌套子键、取值枚举与版本差异。官方检索或在线页不可达时的处理见入口「资料查找顺序」。

数据源是只读查询，不会因核对不符而阻止栈操作，改选或新建是调用方的选型决策，也不能借它修改实例的类型、套餐、许可或代运维状态；许可续期、代运维或监控开启等变更不属于该数据源能力；模板侧只能在相应变更完成后重新读取结果。调用方要求交付核对依据时，用模板 `Outputs` 对相应只读输出逐项 `Fn::GetAtt`；未要求时不额外添加输出。返回值反映查询时点的状态，栈更新时是否重新读取由 `RefreshOptions` 决定；以上核对只是模板侧的选型判据，静态检查的能力边界见入口「验证边界」。

## 输出与易错边界

- 数据源官方输出列表包含 `UserId`、`Outputs`、`StatusDetail`、`ServiceInstanceId` 及上文复用核对所列属性。输出值可用 `Fn::GetAtt` 读取，但第二元素必须在数据源自己的输出列表内。
- `UserId`（用户的 AliUid）是数据源的顶层输出，读取实例归属账号 ID 时直接 `Fn::GetAtt` 该属性即可；它不在 `Outputs` 嵌套结构内，不必为读取它展开子键。读取任何指定返回属性都用 `Fn::GetAtt` 写明属性名：`Ref` 不是读取某个属性的方式，输入参数（如实例 ID）的值也不能替代资源实际返回的属性值。
- 数据源有 `Outputs`，没有 `Output`。不要跨资源混用输出；创建侧 `Output`/`Outputs` 的快照/版本差异见[创建与配置服务实例](knowledge://clouds/aliyun/products/computenest/service-instance-deployment.md)。嵌套结构内部键的未知范围与查证入口见上文「复用前适用性核对」末段。
- `EnableInstanceOps` 既是创建资源的可选输入，也是两类资源的已列出输出；`IsOperated` 在现有资料中仅列为输出，不是创建资源的已列出输入。不要把数据源输出回填为创建资源的 Properties。
- `ServiceInstanceId` 是数据源的必填输入，也是其已列出输出；这并不表示可以省略输入后靠输出反查。ID 缺失或目标不存在时，不能预期得到有效查询结果。
- 不要给数据源添加创建资源的 `Service`、`Parameters` 等输入，也不要把只读查询描述成部署或变更操作。
- 静态核对通过不证明实例存在、许可在云端实际有效、代运维已实际开启、调用权限足够或运行时健康；在线校验结果也应按其真实能力范围表述。静态核对项见入口「验证边界」。
