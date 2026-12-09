# 创建与配置计算巢服务实例

[返回 ComputeNest 产品入口](knowledge://clouds/aliyun/products/computenest/computenest.md)

`ALIYUN::ComputeNest::ServiceInstance` 用于创建并管理计算巢服务实例。配置应同时满足 ROS 资源 schema 与目标服务自身的部署定义；本页只保留会改变配置、依赖或排查结论的判断，完整字段以[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-computenest-serviceinstance)为准。

## 产品能力与资源依赖

- `Properties.Service`（map）必填，表示服务详情；`Properties.Parameters`（map）可选，表示部署服务实例时输入的参数。前者不能写成顶层 `ServiceId` 或 `ServiceVersion`，后者的键值也不能脱离目标服务定义自行设计。
- 当调用方用一个 `Json` 类型参数整体提供服务详情时，可将该参数通过 `Ref` 赋给 `Service`：

  ```json
  "Service": {"Ref": "<已声明的 Json 参数>"}
  ```

  敏感参数的展示规则可使用 ROS 参数能力（如 `NoEcho`），参见[参数定义与规则](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
- 官方离线摘要未展开 `Service`、`Parameters` 及 `Commodity` 的内部结构。实际写作前应查询目标版本的 ROS/GetResourceType 或官方服务文档，核对完整属性路径、嵌套层级和条件必选项；不得把 API 请求体直接当作 ROS Properties。

## 配置决策

- **基本治理**：需要便于识别或统一治理时，再配置 `ServiceInstanceName`、`ResourceGroupId`、`Tags`。`Tags` 最多 20 项，列表项结构仍须查 schema；不要为凑齐字段而添加标签或资源组。
- **云市场与计费**：`Commodity` 是云市场购买订单信息，`SpecificationCode` 是商品规格 Code，`ResourceAutoPay` 控制资源费用是否自动从余额扣款。只在实际购买、规格和支付流程要求下配置，并核对订单及服务条件；现有摘要未完整给出所有免传条件，不能推广为普遍规则。自动扣款涉及费用，不应默认开启。
- **套餐与模板**：目标服务提供套餐或指定模板时，分别核对并使用 `PredefinedParameterName`、`TemplateName`。套餐名称、模板名称与部署参数是不同概念，不可互相替代。
- **运维与监控**：需要代运维、Prometheus 监控或报警联系人组时，分别按服务支持情况配置 `EnableInstanceOps`、`EnableUserPrometheus`、`ContactGroup`。布尔值应表达明确需求，而不是机械补齐默认值。
- **变更识别**：需要标识变更操作时配置 `OperationName`。它不改变服务实例的部署定义，也不能替代状态排查。
- **创建预检**：`DryRun` 用于对创建请求执行 PreCheck，官方摘要明确其包含权限和实例状态校验，但取值说明被截断。启用前应核对官方原文；预检不能当作实际创建成功或运行健康证明。

## 输出与后续依赖

创建资源的官方输出列表包含 `ServiceInstanceId`、`UserId`、`Progress`、`StatusDetail`、`Output`、`Outputs` 等。`ServiceInstanceId` 可供同栈数据源查询使用，`Progress` 与 `StatusDetail` 可用于定位部署状态；具体引用方法见[查询与条件化服务实例](knowledge://clouds/aliyun/products/computenest/service-instance-query.md)。

`Output` 与 `Outputs` 是创建资源中两个不同的已列出属性，但现有资料没有解释二者语义或内部结构。只能在官方 schema 确认后选择，并核对嵌套键；不能因为名称相近就互换。其余可用输出也以目标版本 schema 为准。

## 易错边界

- 仅显式配置任务要求、必填或条件必填的属性。`Commodity`、`DryRun`、`EnableInstanceOps`、`RefreshOptions` 等不能因“常见”而自动加入；其中 `RefreshOptions` 属于查询专题所述数据源，不是创建资源的已确认输入。
- 服务未上架云市场、采用不同计费方式或部署模式时，条件必选项可能不同。应依据目标服务和官方资源定义判断，不能从单一示例推广。
- 模板静态检查只能发现结构、类型、引用及部分约束问题。实际交付还需在具备云端能力时核对服务可用性、库存、权限、订单与部署状态，不能把静态通过表述为云端验收通过。
