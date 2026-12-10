# 计算巢服务（ComputeNest）

计算巢服务实例承载一项服务的部署与运行配置：服务商定义服务与部署参数，用户侧通过创建服务实例完成部署，并可按需配置代运维、监控与报警。在阿里云 ROS 原生模板中，`ALIYUN::ComputeNest::ServiceInstance` 用于创建并管理服务实例，`DATASOURCE::ComputeNest::ServiceInstance` 用于读取已有实例的属性；后者是只读数据源，不创建或修改实例。先判断目标是交付新实例还是复用已有实例，再选择资源类型；其他 ComputeNest 资源类型不在本页范围。

## 核心选型

- **创建新实例**：使用 `ALIYUN::ComputeNest::ServiceInstance`，把服务商的服务部署为新的服务实例。必填 `Properties.Service`（map）提供服务详情，`Properties.Parameters`（map）按需传入部署参数；配置须同时满足 ROS schema 与目标服务自身的部署定义。服务详情与参数的结构、字段层级、可选能力的启用条件、显式配置要求与交付前静态检查，见[创建与配置服务实例](knowledge://clouds/aliyun/products/computenest/service-instance-deployment.md)；完整字段以[创建资源官方 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-computenest-serviceinstance)为准。
- **查询已有实例**：使用 `DATASOURCE::ComputeNest::ServiceInstance`，提供必填 `Properties.ServiceInstanceId`（string），目标实例须已存在（外部先行创建或同栈先创建）。查询结果可供其他资源或模板 Outputs 引用，但不能替代创建。同栈 ID 传递、输出读取与对照、栈更新刷新策略与条件化查询写法，见[查询与条件化服务实例](knowledge://clouds/aliyun/products/computenest/service-instance-query.md)；完整字段以[数据源官方 schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-computenest-serviceinstance)为准。

## 关键操作判断

- 两类资源的 Properties 与输出不可混用：创建以 `Service` 配置为中心，查询以 `ServiceInstanceId` 标识为中心；只读查询不创建、不修改实例。字段层级取舍见创建专题，输出属性对照见查询专题。
- 同栈可以“先创建后查询”：数据源输入引用创建资源的 `ServiceInstanceId` 输出即形成依赖，ROS 据此先创建后查询；写法与注意点见查询专题。
- 按环境或开关条件化创建、查询时，把模式参数、条件、资源和输出作为一组设计：条件声明与层级写法见查询专题，条件一致性与逐项核对见部署专题。
- 仅显式配置业务要求、官方必填或条件必填的属性，不主动补齐可选默认值；各属性的启用条件与引用目标规则见创建专题。
- 字段、必填性、枚举与输出以对应资源类型的官方 schema 为准；离线摘要未展开或截断的子字段与取值语义，写入前查官方原文（ROS/GetResourceType 或官方帮助页），不得凭 API/SDK 参数名推断 ROS 属性层级。
- 模板静态检查只能发现结构、类型、引用及部分约束问题，不验证云端库存、权限、订单或部署结果；逐项检查清单见创建专题，在线校验仅在环境实际提供相应能力时进行，并按其真实范围表述。

## 通用 ROS 导航

- [ROS 模板结构与最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)
- [参数定义与规则（Json、NoEcho、AssociationProperty）](knowledge://clouds/aliyun/products/ros/template-parameters.md)
