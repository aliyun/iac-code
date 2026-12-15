# 创建与配置计算巢服务实例

[返回 ComputeNest 产品入口](knowledge://clouds/aliyun/products/computenest/computenest.md)

`ALIYUN::ComputeNest::ServiceInstance` 用于创建并管理计算巢服务实例（部署服务商服务）。配置须同时满足 ROS 资源 schema 与目标服务自身的部署定义，完整字段以[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-computenest-serviceinstance)为准。

## 服务详情与部署参数

- `Properties.Service`（map）必填，表示服务详情；`Properties.Parameters`（map）可选，表示部署服务实例时输入的参数，键值须符合目标服务定义，不能脱离服务定义自行设计。
- 官方属性列表没有顶层 `ServiceId` 或 `ServiceVersion`：服务配置必须写在 `Service` map 下，不能写成顶层属性。[官方资源正文](https://help.aliyun.com/zh/ros/developer-reference/aliyun-computenest-serviceinstance)的 Service 语法已确认：`ServiceId`（String，必填，不允许更新）、`Version`（String，可选，不允许更新，服务商版本）；`Service` 内不存在 `ServiceVersion`——它是 [CreateServiceInstance OpenAPI](https://help.aliyun.com/zh/compute-nest/developer-reference/api-computenest-2021-06-01-createserviceinstance) 侧的请求参数名，不得移植为 ROS 属性名。属性写法与派生参数命名都须先核对 schema 属性原名，不得凭 OpenAPI/SDK 参数名或臆造名称反推；嵌套字段须写明所属资源与完整属性路径，区分 Properties、配置对象与列表项。
- 把 `Service`、`Parameters` 这类 map 属性外部化为模板输入时，输入粒度与类型由资源级属性定义决定：各用一个承载整个 map 的 `Json` 参数（按该顶层属性原名命名），整体 `Ref` 绑到该顶层属性，引用写在 `Service`（或 `Parameters`）处，不得写到 `ServiceId` 等子属性下：

  ```json
  "Service": {"Ref": "<以 Service 原名命名的 Json 参数>"},
  "Parameters": {"Ref": "<以 Parameters 原名命名的 Json 参数>"}
  ```

  敏感参数的展示规则可使用 ROS 参数能力（如 `NoEcho`），参见[参数定义与规则](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
- 输入参数的必填与字段纪律：要求“必填、无默认值”的输入以不写 `Default` 表达——[ROS 模板参数官方语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)明确：创建资源栈时未传值且未定义 `Default` 即报错。`Required` 字段仅在前端生效、不影响参数校验，未被要求时不添加；参数定义只写调用方要求且官方语法支持的字段（如 `Type`、`NoEcho`、`AllowedValues`），不自行补写其他元数据。
- 必填性按资源属性层级判断：`Service` 必填指提供整个 map，`Service.ServiceId` 必填只是 map 内容的约束，不构成把服务 ID 单独外部化为 `String` 输入的理由；“补齐必填属性”指显式写出顶层必填属性并给出完整取值。把顶层 map 拆成逐子属性的标量参数（如只把服务 ID 绑到 `Service.ServiceId`、在模板内联拼 map）会改变输入的类型与粒度，违反 map 用 `Json` 的类型约定，并丢失 `Version` 等其余子字段。顶层字符串服务标识是 OpenAPI（请求参数 `ServiceId`/`ServiceVersion`，无 `Service` 对象）与数据源（`ServiceInstanceId`）的输入形态，不是创建资源的输入形态，不得移植。
- 只有调用方明确把各子字段作为独立输入逐项提供时，才在 `Service` 下逐项写 `ServiceId`、`Version` 等已核实子属性，且各子字段参数按该子属性原名命名；“逐项”“补齐必填属性”“接入外部输入”这类泛化措辞不构成这种明确声明，默认按整体 map 绑定处理。`Parameters` 同理。
- 出现输入参数或资源属性问题时，逐个资源核对调用方的明确绑定、其余参数的命名与类型、参数字段是否超出明确要求及下游引用，确认没有把顶层对象误拆成子属性输入、没有误用另一资源或另一用途的输入；数据源侧实例 ID 绑定核对见[查询与条件化服务实例](knowledge://clouds/aliyun/products/computenest/service-instance-query.md)。
- `Parameters`、`Commodity` 的内部结构与 `Service` 其余子字段（如 `ServiceInfos`、`DeployType`）的完整定义在官方摘录中未展开：写入前查目标版本的 ROS/GetResourceType 或官方服务文档，核对属性路径、嵌套层级与条件必选项；API 请求体与 ROS Properties 不一一对应，无法确认的字段标注未核实，不得虚构。

## 配置决策

- **基本治理**：需要便于识别或统一治理时，再配置 `ServiceInstanceName`、`ResourceGroupId`、`Tags`。`Tags` 最多 20 项（Length.Max=20），列表项内部结构仍须查 schema；不要为凑齐字段而添加标签或资源组。
- **云市场订单信息（Commodity 取舍）**：`Commodity`（map，可选）是云市场购买订单信息。[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-computenest-serviceinstance)正文明确“服务未上云市场或按量计费不必传”，两条情形并列成立：①未上架云市场；②已上架但按量计费，命中任一条即不必传 `Commodity`。“非必填”标注不构成自行构造订单信息的理由，误填可能形成错误的购买配置；其余情形（如已上架且非按量计费）是否传入及内部字段须按目标服务与订单的实际要求核对官方 schema 的 Commodity 属性，不把免传条件推广为普遍规则。
- **规格与支付**：`SpecificationCode` 是商品规格 Code，`ResourceAutoPay` 控制资源费用是否自动从余额扣款；适用条件官方摘录未给出，启用前核对官方原文，只在实际购买、规格和支付流程要求下配置，并核对订单及服务条件；自动扣款涉及费用，不应默认开启。
- **套餐与模板**：目标服务提供套餐或指定模板时，分别核对并使用 `PredefinedParameterName`（套餐名称）、`TemplateName`（模板名称）。套餐名称、模板名称与部署参数是不同概念，不可互相替代。
- **运维与监控**：需要代运维、Prometheus 监控或报警联系人组时，按服务支持情况分别配置 `EnableInstanceOps`（true=具备代运维功能，false=不具备）、`EnableUserPrometheus`（true=启用，false=不启用）、`ContactGroup`。布尔值应表达明确需求，而不是机械补齐默认值。
- **变更识别**：需要标识变更操作时配置 `OperationName`。它不改变服务实例的部署定义，也不能替代状态排查。
- **变更生效（允许更新）**：[官方资源正文](https://help.aliyun.com/zh/ros/developer-reference/aliyun-computenest-serviceinstance)的属性表中，允许更新的只有 `Parameters`、`PredefinedParameterName`、`ResourceGroupId`、`EnableUserPrometheus`，可在栈更新中调整；其余属性（`Service`、`Commodity`、`DryRun`、`Tags`、`TemplateName` 等）不允许更新，改动它们须按新建或替换实例设计，不能指望原地更新生效。
- **创建预检**：取值语义与切换判断见下文“创建前预检与正式交付（DryRun）”。

## 创建前预检与正式交付（DryRun）

[官方资源正文](https://help.aliyun.com/zh/ros/developer-reference/aliyun-computenest-serviceinstance)明确 `DryRun`（Boolean，可选，不允许更新）对此次创建请求执行预检，预检范围包括权限、实例状态校验等（官方表述为“包括……等”，不是完整校验清单）。两个取值的完整语义：

- `true`：发送请求，但不创建服务实例，仅执行预检。
- `false`：发送请求，检查通过后创建服务实例。

切换判断：正式交付前需要先确认权限、实例状态等条件时，先以 `DryRun: true` 提交创建请求做预检，让权限或配置问题在产生真实实例之前暴露，此时不会创建实例；确认预检通过并决定正式交付后，在正式创建的配置中改用 `DryRun: false` 再次提交创建请求。该属性不允许更新，预检与正式创建是两次独立的创建请求配置，不能靠更新已按 `true` 发起的资源完成正式交付；变更取值时栈的具体处理行为官方摘录未给出，不据此推断。跳过预检直接创建，权限或配置问题会到实际部署时才暴露并可能产生真实实例；误以为 `true` 也会创建实例，则可能重复操作。

未核实边界：官方摘录未给出 `DryRun` 的默认值，也未给出预检失败时的返回细节（错误码、返回结构），均标注未核实、不得虚构；需要时查官方资源 schema 或 [CreateServiceInstance API 文档](https://help.aliyun.com/zh/compute-nest/developer-reference/api-computenest-2021-06-01-createserviceinstance)。预检通过不是部署成功或运行健康的证明；正式创建后仍须按下文“验证范围”复查 `Progress` 与 `StatusDetail`。要求预检或正式创建时显式写出对应取值，不依赖未核实的默认值；无预检需求时不必添加该属性（见下文显式配置纪律）。

## 显式配置与条件一致性

- 仅显式配置业务要求、必填或条件必填的属性，不主动补齐可选默认值；`Commodity`、`DryRun`、`EnableInstanceOps`、`Tags` 等不因“常见”而自动加入。`RefreshOptions` 是[查询专题](knowledge://clouds/aliyun/products/computenest/service-instance-query.md)所述数据源的属性，不是创建资源的已确认输入。
- 文字明确指定的模式、版本或规格，须映射到经 schema 确认的 ROS 属性并显式写入，即使与默认值相同；无法确认映射时说明未知，不得创造属性或预设未核实的取值。
- 服务未上架云市场、采用不同计费方式或部署模式时，条件必选项可能不同；依据目标服务和官方资源定义判断，不从单一示例推广。
- 每个资源（含条件化资源）显式写出 `Properties` 与必填属性；条件为假只表示不执行资源操作，不代表可以省略必需结构或改写成其他资源类型的属性。
- 资源与依赖其结果的输出使用一致条件，避免条件为假时输出仍求值；模式条件声明与 `Condition` 层级写法见[查询与条件化服务实例](knowledge://clouds/aliyun/products/computenest/service-instance-query.md)。

## 引用目标

- `Ref` 的合法目标：已声明参数、已声明资源、支持的 ROS 伪参数。`Fn::GetAtt` 的合法目标：仅已声明资源（含数据源）的合法输出属性，第一元素是资源逻辑 ID，第二元素必须在该资源类型的输出列表内。参数与伪参数可作 `Ref` 目标，但不可作 `Fn::GetAtt` 对象，两条规则不得合并。数据源侧的输出对照见查询专题。本页示例中的占位符不是固定命名，也不代表可用取值。

## 验证范围

静态检查可核对属性层级、必填与条件必填项、约束以及引用与条件一致性，但不能证明实例已存在、权限充足、库存可用、订单配置正确或部署成功；这些需在具备云端能力时核对，`Progress` 与 `StatusDetail` 可辅助定位部署进展。`DryRun: true` 的云端预检可提前暴露权限与实例状态问题，但预检通过不等于部署成功（见上文预检一节）。在线校验（如 ROS/ValidateTemplate）仅在运行环境实际提供相应 API 能力时进行，结果按其真实能力范围表述，未完成的在线校验不得视为已通过。

## 输出与后续依赖

创建资源的官方输出列表包含 `ServiceInstanceId`、`UserId`、`Progress`、`StatusDetail`、`Output`、`Outputs` 等（常见示例，完整列表见官方 schema）。`ServiceInstanceId` 可供同栈数据源查询，`Progress` 与 `StatusDetail` 可用于定位部署状态；同栈引用方法、`Fn::GetAtt` 在数据源侧的目标限制与 `Output`/`Outputs` 对照见[查询与条件化服务实例](knowledge://clouds/aliyun/products/computenest/service-instance-query.md)。
