# 配置云效流水线

返回[云效 DevOps 资源编排](knowledge://clouds/aliyun/products/devops/devops.md)。本专题说明 `ALIYUN::DEVOPS::Pipeline` 的定义来源和资源关联，字段及更新约束以主入口和 [Pipeline 官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-devops-pipeline)为准。

## 何时采用内联或外部定义

- 流水线定义需要随模板组合同栈资源 ID 时，可在生成 `Content` 的字符串中引用这些资源。这样适合表达创建顺序，但应先确认所生成文本符合云效流水线 YAML 语法。
- 流水线 YAML 已由调用方或外部系统维护时，可通过字符串参数传入完整定义，避免在 ROS 属性中重写云效任务结构。此时模板只能检查传入和解析结果，不能凭外层模板结构推断内部阶段、任务或引用是否正确。
- 只提供名称和企业并不会形成可执行业务流程。`Content` 内部的阶段、任务及目标引用必须依据云效官方流水线定义核实；本专题不提供未经核实的固定 YAML 结构或键名。

## 依赖什么

`Pipeline` 的 ROS 属性没有直接指向主机组或变量组的输入。需要主机部署或变量组时，应在经核实的 `Content` YAML 或云效侧配置中建立关联，不能仅凭相同的 `OrganizationId` 推断关联已经存在。

同栈创建被引用资源时，用 `Fn::GetAtt` 获取 `HostGroupId` 或 `VariableGroupId`，再让该值参与 `Content` 的字符串组合，可形成 ROS 隐式依赖。若 `Content` 完全来自外部输入、没有任何资源引用，而业务又要求目标资源先创建，应在 `Pipeline` 资源上显式配置 `DependsOn`。通用语法见 [ROS 模板文档](https://help.aliyun.com/zh/ros/user-guide/template/)。

按需创建流水线时，条件配置遵循主入口的通用规则；这属于 ROS 编排能力，不是云效为流水线额外设置的限制。

## 容易踩什么坑

- 不要把 ROS 输出名直接当作云效 YAML 键名，也不要臆造 `Pipeline` 的 `HostGroupId`、`VariableGroupId` 属性。
- 外层 JSON 或 ROS 模板解析成功，不能代替对 `Content` 的 YAML 解析，更不能证明任务权限、目标库存和运行健康。
- 引用同栈 ID 与只声明创建顺序是两种不同信息：需要把 ID 写入定义时使用引用组合；只需保证先后次序且定义完全外部化时才使用 `DependsOn`。
- 当前资料未给出完整流水线 YAML 定义时，应继续查询云效官方操作文档，不以局部示例推定完整语法。
