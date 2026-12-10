# 函数工作流 FnF

函数工作流 FnF 通过流程定义语言 FDL（Flow Definition Language）描述业务步骤、控制关系和错误处理，由服务按定义执行流程。常见步骤示例包括 `task`、`pass`、`choice`、`parallel`、`wait`，并可使用 `retry`、`catch`；这些不是完整语法清单，编写定义时应查阅 [FDL 官方指南](https://help.aliyun.com/zh/document_detail/122492.html)。在 ROS 中，先区分“由当前栈创建并管理流程”与“只读查询已有流程”，再选择资源类型。

## 创建、单查还是列表查询

### `ALIYUN::FNF::Flow`：由当前栈管理流程

需要随栈创建流程、更新定义或维护执行配置时使用。`Name` 与 `Definition` 均为必填 String：`Name` 在同一地域内唯一且创建后不可修改；`Definition` 是符合 FDL 的流程文本，不是 ROS 中的嵌套 JSON 对象。通过 `Fn::GetAtt` 读取 `Id` 即可获得新建流程的标识，不必为此再增加数据源。若流程已由控制台或其他栈维护且当前模板只需读取，应改用只读数据源，避免重复创建同名流程。

命名规则、执行模式、外部存储、RAM 角色和更新边界见[创建与更新 FnF 流程](knowledge://clouds/aliyun/products/fnf/create-update-flow.md)。字段及输出依据见 [ALIYUN::FNF::Flow 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fnf-flow)。

### `DATASOURCE::FNF::Flow`：按名称读取一个流程

已知目标流程的准确名称，且需要读取单个流程的标识、定义或执行角色时使用。它是只读数据源，`FlowName` 为必填 String，目标必须已存在于当前账号、当前地域；查询不会创建或修改流程。流程标识和创建时间的输出名分别为 `FlowId`、`CreateTime`，不能套用创建资源的 `Id`、`CreatedTime`。

栈外查询、同栈依赖、刷新策略和完整输出见[查询与复用 FnF 流程](knowledge://clouds/aliyun/products/fnf/query-flows.md)及 [DATASOURCE::FNF::Flow 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-fnf-flow)。

### `DATASOURCE::FNF::Flows`：批量读取流程信息

需要枚举当前账号、当前地域的流程名称或一次取得多个流程详情，而不是按一个准确名称定位时，使用此只读数据源。官方公开示例使用空 `Properties: {}`。顶层 `Fn::GetAtt` 输出为 `FlowNames`（名称列表）和 `Flows`（详情列表）；详情项中的 `FlowId`、`FlowName` 等不是顶层输出，不能直接对该数据源读取。

需要筛选、分页或刷新控制时，先核对该类型在目标环境中的当前 schema，不从单数数据源或 `ListFlows` API 反推字段。列表项结构、条件输出和查询排错见[查询与复用 FnF 流程](knowledge://clouds/aliyun/products/fnf/query-flows.md)，输出定义见 [DATASOURCE::FNF::Flows 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-fnf-flows)。

## 资源依赖与易错边界

- 查询同栈新建流程时，应让数据源的 `FlowName` 引用 `ALIYUN::FNF::Flow` 的 `Name` 输出，或显式设置 `DependsOn`，以建立先创建、后查询的顺序；仅让两个资源共同引用一个名称参数不会建立该依赖。具体写法见查询专题。
- 三类资源的输入和输出不能跨类型互换，也不要根据 FnF API 或 SDK 参数名推断 ROS 属性及嵌套层级。未覆盖的属性、默认值或条件组合，应使用准确的 `ResourceType` 调用 [ROS `GetResourceType`](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype)，并与对应官方资源页核对。
- JSON/YAML 解析、引用检查或 ROS [`ValidateTemplate`](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-validatetemplate) 成功，不证明目标流程存在、FDL 业务逻辑正确、RAM 角色可扮演、权限充分、服务已开通或流程能够成功执行；数据源的实际结果仍取决于查询时的账号、地域和流程库存。
