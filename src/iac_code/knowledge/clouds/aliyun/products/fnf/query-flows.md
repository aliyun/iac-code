# 查询与复用 FnF 流程

[返回函数工作流 FnF 主入口](knowledge://clouds/aliyun/products/fnf/fnf.md)。本专题说明 `DATASOURCE::FNF::Flow` 与 `DATASOURCE::FNF::Flows` 的查询选择、资源依赖和结果边界。

## 按名称读取单个流程

目标流程已经存在、名称明确，并且需要该流程的标识或配置详情时，采用 `DATASOURCE::FNF::Flow`。`FlowName` 是必填 String，查询范围是当前账号和地域；名称不存在或账号、地域选错时，数据源不会自动创建目标，也不能返回其他地域的同名流程。

该类型可通过 `Fn::GetAtt` 读取 `FlowId`、`FlowName`、`Definition`、`Description`、`RoleArn`、`Type`、`CreateTime`、`LastModifiedTime`。其中没有创建资源的 `Id`、`CreatedTime`，也没有 `ExecutionMode`，不能跨类型套用输出名。完整定义见 [DATASOURCE::FNF::Flow 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-fnf-flow)。

## 批量查询名称或详情

需要枚举名称或批量获取流程信息、且没有单一准确名称作为查询目标时，采用 `DATASOURCE::FNF::Flows`。它不创建或修改流程，也不针对某个名称执行单条查询，不要给它设置单数数据源的 `FlowName`。官方公开示例的 `Properties` 为 `{}`；如果需要筛选、分页或其他控制字段，应先查询当前 schema，不能根据 FnF `ListFlows` API 或 SDK 参数名推断 ROS 字段。

该类型通过 `Fn::GetAtt` 提供的顶层输出为 `FlowNames` 和 `Flows`，分别是名称列表和流程详情列表。官方定义列出的详情项字段包括 `FlowId`、`FlowName`、`CreateTime`、`Definition`、`Description`、`LastModifiedTime`、`RoleArn`、`Type`；这些字段属于 `Flows` 的列表项，不会因此成为可直接传给 `Fn::GetAtt` 的顶层属性。同样，不能对单数数据源读取 `FlowNames`。依据见 [DATASOURCE::FNF::Flows 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-fnf-flows)。

空列表、实际数量和返回内容取决于查询时环境中的流程，不能由离线校验推定；列表非空也不能证明某个指定名称存在。

## 查询栈外或同栈流程

查询栈外流程时，`FlowName` 可直接使用名称字符串，也可 `Ref` 一个 String 参数。调用方应保证目标在相应账号和地域中存在；模板结构检查不会验证名称是否能查到。

如果确实需要在同一模板中创建流程并以单数数据源读取其详情，让 `FlowName` 使用 `Fn::GetAtt` 获取 `ALIYUN::FNF::Flow` 的 `Name`，例如以下局部属性：

```json
"FlowName": {"Fn::GetAtt": ["MyFlow", "Name"]}
```

其中 `MyFlow` 应替换为实际流程资源逻辑 ID。该引用既提供名称，也建立资源依赖；也可在数据源上显式设置 `DependsOn`。仅让流程的 `Name` 和数据源的 `FlowName` 引用同一个参数，只表示取值相同，不保证查询发生在创建之后。

如果目的只是输出新建流程的标识或名称，直接读取 `ALIYUN::FNF::Flow` 的 `Id` 或 `Name` 即可，增加数据源只会引入不必要的查询和依赖。同栈查询适用于确实需要数据源返回配置详情的场景。

## 刷新策略与条件控制

单数数据源的 `RefreshOptions` 是可选 String，已确认的允许值为 `Always`、`Never`；`Never` 表示栈更新时不刷新该数据源。默认值及 `Always` 的完整行为未由现有资料完整展开，未明确要求刷新行为时不必添加该属性，也不应自行补默认值。刷新策略不是流程筛选条件，也不会创建、修改或执行流程。字段依据见[单数数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-fnf-flow)。

不要把这个字段直接复制到复数数据源。若 `DATASOURCE::FNF::Flows` 需要刷新控制，应以 `ResourceType=DATASOURCE::FNF::Flows` 调用 [`GetResourceType`](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype)，核对当前类型是否支持及其语义。

使用 ROS `Condition` 控制是否创建数据源时，引用该数据源输出的 `Outputs` 条目也应受同一个已声明条件控制；否则条件为假时，输出仍可能引用未创建的数据源。资源上的 `Condition` 与 `Type`、`Properties` 同级，输出条目上的 `Condition` 与 `Value` 同级，均不属于 `Properties`。若多个输出分别引用 `FlowNames` 和 `Flows`，每个输出都要遵守这一约束。机制见 [ROS 条件（Conditions）](https://help.aliyun.com/zh/ros/user-guide/conditions)。

## 查询失败时的定位顺序

先确认选用的是单查还是列表，再核对账号、地域和目标流程是否已存在；随后检查 `FlowName` 的准确取值及同栈依赖，最后核对 `Fn::GetAtt` 的属性名和所属类型。模板可解析、引用目标已声明或 `ValidateTemplate` 成功，都不证明流程存在、查询结果非空或数量符合预期，也不能靠修改输出属性名解决列表为空或数量不符的问题。
