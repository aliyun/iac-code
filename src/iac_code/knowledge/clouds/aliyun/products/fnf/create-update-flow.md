# 创建与更新 FnF 流程

[返回函数工作流 FnF 主入口](knowledge://clouds/aliyun/products/fnf/fnf.md)。本专题说明 `ALIYUN::FNF::Flow` 的配置时机、外部依赖和更新边界。

## 何时由 ROS 管理

需要让当前栈负责流程创建、定义更新和生命周期管理时，使用该资源；只是复用或核对已有流程时，应改用主入口列出的只读数据源，避免重复创建同名流程。新建流程至少需要 `Name` 与 `Definition`，其他属性只在业务需求或当前 schema 的条件约束要求时设置，不因公开示例含有可选字段就一并复制。参见 [ALIYUN::FNF::Flow 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fnf-flow)。

这个资源描述流程本身，不是一次流程执行。模板部署或更新成功，也不表示定义中的步骤已经执行或执行成功。

## 流程定义与名称

`Definition` 是遵循 FDL 的 String，可由内联文本或 String 参数提供；不要把整个流程定义写成名为 `Definition` 的 JSON 对象，也不要把 FnF `CreateFlow` API 的参数层级直接搬进 ROS。步骤、输入输出和控制结构应按 [FDL 官方指南](https://help.aliyun.com/zh/document_detail/122492.html) 编写。`Ref` 只负责传值，不会替代 FDL 语法检查或运行依赖核验。

`Name` 在同一地域内唯一，创建后不可修改。官方命名规则为 1～128 个字符，以英文字母或下划线（`_`）开头，可包含英文字母、数字、下划线和短划线（`-`）。更新模板时保持原名，不要把名称当作可原地修改的描述字段；确需更名时，应按另一个流程评估新建、引用切换和旧流程处理，而不是假定原流程会被重命名。依据见[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fnf-flow)。

## 执行配置与外部依赖

`ExecutionMode` 是可选 String，已确认的允许值为 `Express`、`Standard`；这些值只适用于该属性。`ExternalStorageLocation` 用于指定流程的外部存储位置。现有资料未完整说明这两项的默认行为、存储格式和组合条件；业务明确需要时，先对 `ResourceType=ALIYUN::FNF::Flow` 查询当前 [`GetResourceType`](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype) 并核对产品指南，不凭模式名称推断默认值、计费或能力差异，也不自行假定两项必须同时设置。

`RoleArn` 在 ROS 属性层面可选，传交流程执行所需的 RAM 角色 ARN。流程任务需要访问其他云服务时，应预先准备允许 FnF 扮演且具有所需权限的角色，再把 ARN 交给流程资源；模板不会自动创建角色、信任策略或授权。“schema 中可选”不等于“运行时不需要授权”，流程能够创建也不证明后续执行已有全部权限。角色属性说明见[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fnf-flow)。

`RequestId` 是可选的请求标识，未指定时由系统随机生成；它不是流程的 `Id`，不应为了获得稳定资源标识而填写。其他字段的完整定义以官方资源页和目标环境的当前 schema 为准。

## 输出与更新排查

资源侧可通过 `Fn::GetAtt` 读取 `Id`、`Name`、`CreatedTime`、`LastModifiedTime`。需要唯一标识时取 `Id`，需要把名称传给单数数据源时取 `Name`；不要误用 `DATASOURCE::FNF::Flow` 的 `FlowId` 或 `CreateTime`。同栈查询方法见[查询与复用 FnF 流程](knowledge://clouds/aliyun/products/fnf/query-flows.md)。

更新失败或出现非预期替换时，先检查是否改动了不可变的 `Name`，再检查 `Definition` 的 FDL 内容和可选属性的当前 schema。排查执行失败时，还应分别定位 FDL、流程配置、RAM 授权和被调用服务，而不是反复修改无关的 ROS 属性。
