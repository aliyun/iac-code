# 计算巢服务（ComputeNest）

计算巢服务实例承载一项服务的部署与运行配置。ROS 中，`ALIYUN::ComputeNest::ServiceInstance` 用于创建并管理服务实例，`DATASOURCE::ComputeNest::ServiceInstance` 用于读取已有实例；后者是只读数据源，不会创建或修改实例。先判断目标是交付新实例还是复用已有实例，再选择资源类型。

## 核心选型

- **创建新实例**：使用 `ALIYUN::ComputeNest::ServiceInstance`。`Properties.Service`（map）是必填的服务详情，`Properties.Parameters`（map）按需传入部署参数；服务结构必须与目标服务定义相符。详见[创建与配置服务实例](knowledge://clouds/aliyun/products/computenest/service-instance-deployment.md)及[创建资源官方 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-computenest-serviceinstance)。
- **查询已有实例**：使用 `DATASOURCE::ComputeNest::ServiceInstance`，并提供必填的 `Properties.ServiceInstanceId`（string）。实例可由外部先行创建，也可由同栈创建资源提供 ID。详见[查询与条件化服务实例](knowledge://clouds/aliyun/products/computenest/service-instance-query.md)及[数据源官方 schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-computenest-serviceinstance)。

## 关键约束与操作判断

- 创建资源的必填服务配置是 `Service`，不是顶层 `ServiceId` 或 `ServiceVersion`；查询资源的必填标识是 `ServiceInstanceId`。不要凭 OpenAPI、SDK 参数名或字段名称推断 ROS 属性层级，也不要混用两类资源的 Properties。
- 同栈“创建后查询”应以创建资源的 `ServiceInstanceId` 输出作为数据源输入，让引用形成依赖。创建资源的 `Ref` 返回语义未由现有资料确认，不应自行假定它等同于该 ID。
- `Fn::GetAtt` 的第一个元素是已声明资源的逻辑 ID，第二个元素必须属于该资源类型的输出列表。两类资源均列出 `UserId`；数据源列出 `Outputs` 但没有 `Output`，创建资源则同时列出二者。嵌套输出的内部键须另查 schema，不能臆造。
- 条件化创建或查询时，资源和输出的 `Condition` 分别与 `Type`、`Properties` 或 `Value` 同级；条件为假时不执行相应资源操作，输出也不生效。按任务要求显式写出每个资源的 `Properties`，不要借条件省略必需结构。
- 仅配置业务需要、官方要求或题目明确要求的可选属性，不主动补默认值。文字要求中的模式、版本或规格应映射到经 schema 确认的 ROS 属性并显式配置；无法确认映射时说明未知，不得创造属性。

## 验证边界

交付前检查模板可解析、资源类型和必填属性正确、引用目标已声明、`Fn::GetAtt` 属性存在，并核对资源与输出的条件是否一致。在线校验只能在环境实际提供相应能力时进行；JSON/YAML 解析或离线静态检查通过，不代表实例存在、权限充足、云端部署成功或运行时健康。字段约束和版本差异以对应官方 schema 为准。

## 通用 ROS 导航

- [ROS 模板结构与最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)
- [参数定义与规则（Json、NoEcho、AssociationProperty）](knowledge://clouds/aliyun/products/ros/template-parameters.md)
