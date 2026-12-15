# 创建与配置计算巢服务实例

[返回 ComputeNest 产品入口](knowledge://clouds/aliyun/products/computenest/computenest.md)

`ALIYUN::ComputeNest::ServiceInstance` 用于创建并管理计算巢服务实例。配置应同时满足 ROS 资源 schema 与目标服务自身的部署定义；本页只保留会改变配置、依赖或排查结论的判断，完整字段以[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-computenest-serviceinstance)为准。

## 产品能力与资源依赖

- `Properties.Service`（map）必填，表示服务详情；官方嵌套结构要求 `ServiceId`（string）必填、`Version`（string）可选，创建实例必须指明目标服务。不能写成顶层 `ServiceId` 或 `ServiceVersion`。`Properties.Parameters`（map）可选，键值须匹配目标服务定义，不能自行设计。
- 当调用方用一个 `Json` 类型参数整体提供服务详情时，可将该参数通过 `Ref` 赋给 `Service`：

  ```json
  "Service": {"Ref": "<已声明的 Json 参数>"}
  ```

  整体绑定不改变 `Service` 的嵌套必填项；调用方传入的 Json 仍须包含 `ServiceId`，按需包含 `Version`，模板静态检查无法验证 Json 内部字段是否齐全。敏感参数的展示规则可使用 ROS 参数能力（如 `NoEcho`），参见[参数定义与规则](knowledge://clouds/aliyun/products/ros/template-parameters.md)。外部输入参数的必填性表达与未要求展示元数据的边界见入口「关键约束与操作判断」；创建资源栈时未传值且无默认值的参数会报错，官方参数语法见[官方参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)。
- **外部输入的绑定单位是资源顶层 `Properties` 输入项，不是嵌套子键**：`Service` 与 `Parameters` 本身都是 map。当调用方契约为「外部输入逐项引用、未单独指定的参数按逻辑 ID 拼接属性原名命名、类型遵循资源定义」时，「逐项」枚举的是该资源的顶层输入属性（`Service`、`Parameters`），应分别为每个顶层属性声明一个参数并整体 `Ref`：`Service` → `<逻辑ID>Service`、`Parameters` → `<逻辑ID>Parameters`；类型遵循资源定义——map 与 list 用 `Json`，字符串用 `String`，整数用 `Number`，map 属性不得降格为 String。各 `Json` 参数按调用方要求分别落实必填（不设 `Default`）与 `NoEcho`。`ServiceId` 是 `Service` 内部的必填子键，不是独立的顶层外部输入，仍须在传入 `Service` 的 Json 值内满足必填；不能仅因调用方说「逐项引用」就把 `Service` 拆成独立的 `ServiceId` String 参数——那会同时改错参数命名基准（应为 `<逻辑ID>Service`）与类型（map 应为 `Json`），并丢失 `Version` 等其余子键的承载能力。仅当调用方明确单独提供或命名 `ServiceId`（显式给出该子键的参数名或明确要求单独绑定）时，才构造 `Service` map 并把 `ServiceId` 绑到对应 `String` 参数（形如 `"Service": {"ServiceId": {"Ref": "<服务ID参数>"}}`）。不要为同一字段同时声明整体 Json 与子项参数并假定会自动合并；整体 Json 的内部必填项静态检查无法验证，须由调用方输入契约保证，不能把必填子键藏进未展开的整体 Json 后声称已校验。
- **资源逻辑 ID 是引用锚点，调用方给定时原样保留**：ROS 的 `Ref`、`Fn::GetAtt`、`DependsOn` 以及资源/输出上的条件关联都按已声明的逻辑 ID 解析。调用方在需求中给资源命名的表述（如「某名称对应某产品的某资源类型，由栈负责新建或配置」）就是在声明该资源的逻辑 ID，应原样用作 `Resources` 下的键，并让所有下游引用指向它；不要把这个名称误读为输出/导出概念，也不要自行改用资源类型短名另起逻辑 ID。逻辑 ID 被改动后，调用方据其推导的参数命名基准与全部 `Ref`/`Fn::GetAtt` 目标会整体错位；调用方若以逻辑 ID 为基准推导其余名称，基准必须是调用方给定的那个逻辑 ID。仅当调用方未指定逻辑 ID 时才自行命名，并保证模板内唯一、引用一致。
- **输入参数复核**：先判定绑定单位——调用方按顶层 `Properties` 命名/定类型时以顶层属性为单位，只有调用方显式单独提供的子键才单独成参数；再按资源逐项核对调用方明确绑定的属性是否落在正确层级、其余参数是否按调用方命名规则对应实际输入属性、下游引用是否读取本资源已确认输出。不要把「逐项引用」误读为拆分嵌套 map。名称相近时，先区分创建资源输入、数据源输入与各自输出，不要跨资源替代，也不要把数据源输出或另一资源的输入误当作创建资源返回值。
- ROS 参数名称须符合[官方参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)：仅使用英文字母和数字，且同模板内唯一。调用方已指定名称时原样保留；若指定名称与官方语法冲突，先澄清，不静默改写。参数名与资源 `Properties` 键是两套命名，后者只按资源 schema；下游引用须核对绑定目标与资源输出，不要把数据源输出或另一资源的输入误当作创建资源返回值。
- 当前官方页列出 `Commodity` 的 `PayPeriod`/`PayPeriodUnit`（均可选）；`Parameters` 的内部键取决于目标服务定义。嵌套结构、枚举或条件必选项被截断时，按目标版本 ROS 资源定义、`GetResourceType` 或官方完整定义补齐；未确认项保持未知，不得把 API 请求体、无关示例或历史答案当作 ROS Properties。资料查找顺序与官方检索不可达时的处理见入口「资料查找顺序」。
- **离线可用范围**：本页已标注的顶层输入与输出可直接用于模板；存在官方快照差异的字段（如名称输入、`DryRun`、`ResourceAutoPay`）仍按目标版本 schema 确认。官方在线页不可达时，把未确认的嵌套子键、取值枚举与版本差异保持未知并说明，不为已确认的顶层字段反复联网重试。

## 配置决策

- **基本治理**：需要便于识别或统一治理时，再按目标版本 schema 配置名称、`ResourceGroupId`、`Tags`。当前官方页名称输入为 `Name`（服务名称），另一官方摘要为 `ServiceInstanceName`（服务实例名称）；二者语义与可更新性须按目标版本确认，不互相替代。`Tags` 最多 20 项，列表项结构仍须查 schema。不要为凑齐字段而添加标签或资源组。
- **云市场与计费**：`Commodity` 是云市场购买订单信息，官方明确服务未上云市场或按量计费时不必传；其他计费/部署模式仍查目标服务与 schema。`SpecificationCode` 是商品规格 Code。当前官方页还列出 `MarketInstanceId`（云市场实例 ID）为可选输入；它也是数据源只读输出，复用核对见[查询与复用服务实例](knowledge://clouds/aliyun/products/computenest/service-instance-query.md)。自动扣款涉及费用，不应默认开启。
- **套餐与模板**：目标服务提供套餐或指定模板时，分别核对并使用 `PredefinedParameterName`、`TemplateName`。套餐名称、模板名称与部署参数是不同概念，不可互相替代。复用已有实例时，这两个名称也是数据源的只读输出，核对判据见[查询与复用服务实例](knowledge://clouds/aliyun/products/computenest/service-instance-query.md)。
- **运维与监控**：需要代运维、Prometheus 监控或报警联系人组时，分别按服务支持情况配置 `EnableInstanceOps`、`EnableUserPrometheus`、`ContactGroup`。布尔值应表达明确需求，而不是机械补齐默认值。创建侧 `EnableInstanceOps` 是可选布尔输入；复用已有实例时，代运维「能力」与「是否已开启」是查询侧两个不同输出，判据见[查询与复用服务实例](knowledge://clouds/aliyun/products/computenest/service-instance-query.md)。
- **变更识别**：需要标识变更操作时配置 `OperationName`。它不改变服务实例的部署定义，也不能替代状态排查。
- **版本/快照差异**：另一官方摘要列出 `ServiceInstanceName`、`DryRun`、`ResourceAutoPay` 等，当前官方页未列出这些输入而列出 `Name`、`MarketInstanceId`。若目标版本 schema 列出 `DryRun`，它用于创建请求 PreCheck（含权限和实例状态校验），不等同实际创建成功；若列出 `ResourceAutoPay`，它控制是否自动从余额扣款，不应默认开启。配置前以目标版本 schema 确认字段是否存在、必填性、可更新性与实际含义，不互相替代。

## 输出与后续依赖

创建资源的可用输出以目标版本 schema 为准；常用输出包括 `ServiceInstanceId`、`UserId`、`Progress`、`StatusDetail`、`Outputs`。`ServiceInstanceId` 可供同栈数据源查询使用，`Progress` 与 `StatusDetail` 可用于定位部署状态；具体引用方法见[查询与复用服务实例](knowledge://clouds/aliyun/products/computenest/service-instance-query.md)。需要向下游交付实例的实际返回（如归属用户 `UserId`）时，用 `Fn::GetAtt` 读取创建资源的对应输出，不得以输入参数的值替代资源返回值。

`Output` 与 `Outputs` 不能因名称相近互换：另一官方摘要在创建侧同时列出二者，当前官方页列出 `Outputs` 但未列出 `Output`；二者语义与内部键均未展开，只能在目标版本 schema 确认后选择并核对嵌套键。数据源侧只列 `Outputs`，见[查询与复用服务实例](knowledge://clouds/aliyun/products/computenest/service-instance-query.md)。

## 易错边界

- 仅显式配置调用方要求、必填或条件必填的属性。`Commodity`、`DryRun`、`EnableInstanceOps`、`RefreshOptions` 等不能因“常见”而自动加入；其中 `RefreshOptions` 属于查询专题所述数据源，不是创建资源的已确认输入。
- 服务未上架云市场、采用不同计费方式或部署模式时，条件必选项可能不同。应依据目标服务和官方资源定义判断，不能从单一示例推广。
- 模板静态检查只能发现结构、类型、引用及部分约束问题。实际交付还需在具备云端能力时核对服务可用性、库存、权限、订单与部署状态，不能把静态通过表述为云端验收通过。
- 自检引用时须以调用方给定的逻辑 ID 为基准；用自拟 ID 反推断言只会验证自己的假设，不能证明符合给定标识。
