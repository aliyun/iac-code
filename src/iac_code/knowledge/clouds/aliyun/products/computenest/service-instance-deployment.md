# 创建与配置计算巢服务实例

[返回 ComputeNest 产品入口](knowledge://clouds/aliyun/products/computenest/computenest.md)

`ALIYUN::ComputeNest::ServiceInstance` 用于创建并管理计算巢服务实例（部署服务商服务）。配置须同时满足 ROS 资源 schema 与目标服务自身的部署定义；本页只保留会改变配置、依赖或排查结论的判断，完整字段以[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-computenest-serviceinstance)为准。

## 服务详情与部署参数

- `Properties.Service`（map）必填，表示服务详情；`Properties.Parameters`（map）可选，表示部署服务实例时输入的参数，键值须符合目标服务定义，不能脱离服务定义自行设计。
- 官方属性列表没有顶层 `ServiceId` 或 `ServiceVersion`：服务配置必须写在 `Service` map 下，不能把服务标识或版本写成顶层属性；服务标识、版本等字段在 `Service` 内部的层级须查官方 schema 确认，不得凭 OpenAPI/SDK 参数名或字段名推断 ROS 属性层级。嵌套字段须写明所属资源与完整属性路径，区分 Properties、配置对象与列表项。
- 调用方用一个 `Json` 类型参数整体提供服务详情（或部署参数）时，可将该参数通过 `Ref` 赋给对应属性，引用写在 `Service`（或 `Parameters`）下，不得写到 `ServiceId` 等未列出的属性下：

  ```json
  "Service": {"Ref": "<已声明的 Json 参数>"}
  ```

  敏感参数的展示规则可使用 ROS 参数能力（如 `NoEcho`），参见[参数定义与规则](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
- 官方离线摘要未展开 `Service`、`Parameters`、`Commodity` 的内部结构。写入前查目标版本的 ROS/GetResourceType 或官方服务文档，核对完整属性路径、嵌套层级与条件必选项；API 请求体与 ROS Properties 不一一对应，无法确认的字段在交付说明中写明未核实，不得虚构。

## 配置决策

- **基本治理**：需要便于识别或统一治理时，再配置 `ServiceInstanceName`、`ResourceGroupId`、`Tags`。`Tags` 最多 20 项（Length.Max=20），列表项内部结构仍须查 schema；不要为凑齐字段而添加标签或资源组。
- **云市场与计费**：`Commodity` 是云市场购买订单信息，服务未上架云市场时无需传入；其余免传条件在摘要中不完整，不能推广为普遍规则。`SpecificationCode` 是商品规格 Code，`ResourceAutoPay` 控制资源费用是否自动从余额扣款，取值说明摘录不完整，启用前核对官方原文。只在实际购买、规格和支付流程要求下配置，并核对订单及服务条件；自动扣款涉及费用，不应默认开启。
- **套餐与模板**：目标服务提供套餐或指定模板时，分别核对并使用 `PredefinedParameterName`（套餐名称）、`TemplateName`（模板名称）。套餐名称、模板名称与部署参数是不同概念，不可互相替代。
- **运维与监控**：需要代运维、Prometheus 监控或报警联系人组时，按服务支持情况分别配置 `EnableInstanceOps`（true 表示实例具备代运维能力，完整取值见官方文档）、`EnableUserPrometheus`（true=启用，false=不启用）、`ContactGroup`。布尔值应表达明确需求，而不是机械补齐默认值。
- **变更识别**：需要标识变更操作时配置 `OperationName`。它不改变服务实例的部署定义，也不能替代状态排查。
- **创建预检**：`DryRun` 对创建请求执行 PreCheck，官方摘要明确其包含权限和实例状态校验，但取值说明被截断，启用前核对官方原文；预检不能当作实际创建成功或运行健康的证明。

## 显式配置与条件一致性

- 仅显式配置业务要求、必填或条件必填的属性，不主动补齐可选默认值；`Commodity`、`DryRun`、`EnableInstanceOps`、`Tags` 等不因“常见”而自动加入。`RefreshOptions` 是[查询专题](knowledge://clouds/aliyun/products/computenest/service-instance-query.md)所述数据源的属性，不是创建资源的已确认输入。
- 文字明确指定的模式、版本或规格，须映射到经 schema 确认的 ROS 属性并显式写入，即使与默认值相同；无法确认映射时说明未知，不得创造属性或预设未核实的取值。
- 服务未上架云市场、采用不同计费方式或部署模式时，条件必选项可能不同；依据目标服务和官方资源定义判断，不从单一示例推广。
- 每个资源（含条件化资源）显式写出 `Properties` 与必填属性；条件为假只表示不执行资源操作，不代表可以省略必需结构或改写成其他资源类型的属性。
- 资源与依赖其结果的输出使用一致条件，避免条件为假时输出仍求值；模式条件声明与 `Condition` 层级写法见[查询与条件化服务实例](knowledge://clouds/aliyun/products/computenest/service-instance-query.md)。

## 引用目标

- `Ref` 的合法目标：已声明参数、已声明资源、支持的 ROS 伪参数。`Fn::GetAtt` 的合法目标：仅已声明资源（含数据源）的合法输出属性，第一元素是资源逻辑 ID，第二元素必须在该资源类型的输出列表内。参数与伪参数可作 `Ref` 目标，但不可作 `Fn::GetAtt` 对象，两条规则不得合并。数据源侧的输出对照见查询专题。本页示例中的占位符不是固定命名，也不代表可用取值。

## 模板逐项静态检查

交付前逐项核对，全部通过也只代表静态正确：

1. 模板为可解析 JSON/YAML；`ROSTemplateFormatVersion`（2015-09-01）与按需的 `Parameters`/`Conditions`/`Resources`/`Outputs` 结构完整。
2. 资源类型、属性名与必填项对照官方 schema；条件必填项按目标服务场景核对；枚举与长度约束（如 `Tags` 最多 20 项）合法。
3. 每个资源显式写出 `Properties`；`Ref`/`Fn::GetAtt` 目标已声明，所取属性在该资源类型的输出列表内。
4. 引用的条件名已在 `Conditions` 中声明，资源与依赖其结果的输出条件一致。
5. 在线校验（如 ROS/ValidateTemplate）仅在运行环境实际提供相应 API 能力时进行，结果按其真实能力范围表述，并注明未完成的在线校验。静态检查只能发现结构、类型、引用及部分约束问题，不代表实例存在、权限充足、云端部署成功或运行时健康；实际交付还需在具备云端能力时核对服务可用性、库存、权限、订单与部署状态。

## 输出与后续依赖

创建资源的官方输出列表包含 `ServiceInstanceId`、`UserId`、`Progress`、`StatusDetail`、`Output`、`Outputs` 等（常见示例，完整列表见官方 schema）。`ServiceInstanceId` 可供同栈数据源查询，`Progress` 与 `StatusDetail` 可用于定位部署状态；同栈引用方法、`Fn::GetAtt` 在数据源侧的目标限制与 `Output`/`Outputs` 对照见[查询与条件化服务实例](knowledge://clouds/aliyun/products/computenest/service-instance-query.md)。
