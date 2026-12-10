# 函数工作流 FnF / CloudFlow ROS 使用指南

函数工作流 FnF（现名云工作流 CloudFlow，曾称 Serverless 工作流）是阿里云的全托管分布式任务编排服务，用顺序、分支、并行等方式协调多个云服务或分布式任务，由服务托管状态、重试和执行记录。ROS 资源命名空间仍为 `FNF`。本文面向 ROS 模板中的流程创建、复用与查询判断；不覆盖控制台操作、执行日志排障和运行结果验收。产品定位见[什么是 Serverless 工作流](https://help.aliyun.com/zh/document_detail/114020.html)与[什么是云工作流](https://www.alibabacloud.com/help/zh/serverless-workflow/latest/what-is-cloudflow)，名称变更见[官方公告](https://www.aliyun.com/notice/114990)。

## 资源选型

- `ALIYUN::FNF::Flow`：用于在本次资源栈中创建并持续维护一个流程。适合把流程名称、FDL 定义、执行角色等纳入模板版本管理。
- `DATASOURCE::FNF::Flow`：用于复用一个已知确切名称的已有流程，只读查询其标识和配置，不创建、不修改。
- `DATASOURCE::FNF::Flows`：用于枚举当前账号、当前地域下已有流程，适合批量核对或发现流程名称；不针对单个已知流程。

选择判断：本栈需要拥有流程生命周期时用 `ALIYUN::FNF::Flow`；栈外已有流程且只需引用其信息时用 `DATASOURCE::FNF::Flow`；不确定具体名称或需要清单时用 `DATASOURCE::FNF::Flows`。三类资源职责不重叠，不要用数据源替代创建，也不要用列表查询替代单流程查询。

## 创建与维护流程

- 流程名称是长期标识：`Name` 必填，创建后不可修改，长度 1~128 个字符，以英文字母或下划线开头，可包含英文字母、数字、下划线和短划线。需要改名时应新建流程并迁移引用，不要尝试原地更新。名称约束见[`ALIYUN::FNF::Flow` 官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fnf-flow)。
- `Definition` 必填，是符合 FDL 语法的字符串，不是 JSON 对象或嵌套属性。流程逻辑演进应通过更新该定义表达；示例中的流程名称应与 `Name` 一致。FDL 语法见[官方 FDL 基本介绍](https://help.aliyun.com/zh/document_detail/122492.html)。
- `RoleArn` 在 ROS 属性中可选，但流程需要调用函数、消息队列或其他云资源时应提前准备可被 FnF 服务扮演且权限足够的 RAM 角色。模板只传入 ARN，不创建角色，也不验证角色存在或授权是否充分。
- 若模板使用 `ExecutionMode`，先做业务选型：`Standard` 适合离线、长时间运行且需要执行状态持久化的流程；`Express` 适合在线、准实时、低延迟的 API 编排或流式处理。模式差异见[工作流模式选型](https://www.alibabacloud.com/help/zh/serverless-workflow/latest/standard-workflow-and-express-workflow)与[CreateFlow API](https://www.alibabacloud.com/help/zh/serverless-workflow/latest/api-fnf-2019-03-15-createflow)。
- `ExternalStorageLocation` 为可选能力，取值格式与组合条件未在本文依据中完整给出；确需使用时先查官方资源文档，不要凭示例推断约束。
- 可用输出：`Id`、`Name`、`CreatedTime`、`LastModifiedTime`。只取标识时直接引用该资源输出，不必再为它创建数据源。

## 查询与复用流程

- `DATASOURCE::FNF::Flow` 按精确 `FlowName` 查询单个已有流程，目标必须已存在于同一阿里云账号、同一地域。名称写错、账号地域不符或流程尚未创建完成时，查询不会得到期望结果。
- `DATASOURCE::FNF::Flow` 可用输出包括 `FlowId`、`FlowName`、`Definition`、`Description`、`RoleArn`、`Type`、`CreateTime`、`LastModifiedTime`。可用于核对已有流程配置。
- `DATASOURCE::FNF::Flows` 无必填属性，官方示例使用空 `Properties`；可用输出为 `FlowNames` 和 `Flows`。`FlowNames` 是名称列表，`Flows` 是详情列表，均不能当作单个流程对象引用。列表项内部字段引用前先查官方资源文档。
- 单数与复数数据源输出不可互换：不要对 `DATASOURCE::FNF::Flows` 取 `FlowId`、`FlowName` 等单流程字段，也不要对 `DATASOURCE::FNF::Flow` 取 `FlowNames`。资源侧 `Id` 与数据源侧 `FlowId` 同样不可混用。
- 查询同栈刚创建的流程时，让 `FlowName` 通过 `Fn::GetAtt` 引用 `ALIYUN::FNF::Flow` 的 `Name` 输出，或显式声明 `DependsOn`，确保先创建后查询。两个资源仅引用同一个参数不会自动建立依赖。
- `RefreshOptions` 是数据源资源在栈更新时的刷新策略，不改变流程本身，也不能替代上述创建顺序依赖；具体默认值和完整语义以官方资源文档为准。

## 易错边界

- `DATASOURCE::FNF::Flows` 只读枚举，不能创建或修改流程；查询结果取决于实际存在的流程，模板结构正确不代表目标流程存在或数量符合预期。
- 单流程数据源输出含 `Type`，但不包含 `ExecutionMode`；不要用 `Type` 代替执行模式。
- 不要把 CreateFlow、DescribeFlow、ListFlows 等 API 参数名直接推断为 ROS 属性、输出或嵌套层级；以 ROS 资源 schema 和官方资源文档为准。
- 模板校验只覆盖结构与引用，不验证服务开通、库存、权限、部署或运行时健康；这些结论须另行确认。
- 使用本文未覆盖的字段前，先查[`ALIYUN::FNF::Flow`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fnf-flow)、[`DATASOURCE::FNF::Flow`](https://help.aliyun.com/zh/ros/developer-reference/datasource-fnf-flow)或[`DATASOURCE::FNF::Flows`](https://help.aliyun.com/zh/ros/developer-reference/datasource-fnf-flows)官方资源文档。
