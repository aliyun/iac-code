# 查询与条件化计算巢服务实例

[返回 ComputeNest 产品入口](knowledge://clouds/aliyun/products/computenest/computenest.md)

`DATASOURCE::ComputeNest::ServiceInstance` 读取已有计算巢服务实例的属性，不创建或修改实例，查询结果可供其他资源或模板输出引用。必填输入为 `Properties.ServiceInstanceId`（string）；可用输出与刷新策略以[数据源官方 schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-computenest-serviceinstance)为准。

## 查询前提与 ID 传递

- **复用外部实例**：调用方提供已存在且符合业务目标的实例 ID，数据源以 `Ref` 引用对应的 `String` 参数；模板中的字符串本身不能证明实例存在。
- **同栈先创建后查询**：用 `Fn::GetAtt` 读取 `ALIYUN::ComputeNest::ServiceInstance` 的 `ServiceInstanceId` 输出，使数据源依赖创建资源，ROS 按引用依赖先创建后查询：

  ```json
  "ServiceInstanceId": {"Fn::GetAtt": ["<创建资源逻辑ID>", "ServiceInstanceId"]}
  ```

  创建资源的 `Ref` 返回语义未由现有资料确认，不要假定它等同于实例 ID。占位符不是固定命名。创建能力见[创建与配置服务实例](knowledge://clouds/aliyun/products/computenest/service-instance-deployment.md)。
- **栈更新刷新**：数据源在栈更新时是否重新读取实例属性由 `RefreshOptions` 决定；取值语义与状态排查时的选择见下文“栈更新后的状态排查与刷新策略”。

## 栈更新后的状态排查与刷新策略

在同一资源栈内查询已有实例、并在资源栈更新后复查部署是否完成或故障是否恢复时，用 `Fn::GetAtt` 读取数据源的 `Progress`（服务实例的部署进度，单位：%）与 `StatusDetail`（部署实例的状态描述），两者均在数据源官方输出列表内。

[数据源官方正文](https://help.aliyun.com/zh/ros/developer-reference/datasource-computenest-serviceinstance)明确 `RefreshOptions`（String，可选，允许更新）是资源栈更新时数据源资源的刷新策略，写在 `Properties` 内、与 `ServiceInstanceId` 同级，两个取值的完整语义为：

- `Never`（默认值）：资源栈更新时，从不刷新数据源资源。
- `Always`：资源栈更新时，始终刷新数据源资源。

条件化判断：排查故障或复查部署结果、需要在栈更新后读取最新状态时，显式设置 `"RefreshOptions": "Always"`；无刷新要求则不填（即默认 `Never`）。沿用默认 `Never` 时，资源栈更新后数据源不刷新，读到的 `Progress`、`StatusDetail` 仍是更新前的旧值，据此判断部署是否完成、故障是否恢复可能得出错误结论。

边界：官方语义只界定资源栈更新这一时机的刷新行为；状态字段的内部结构、错误码与云端排障流程未在资料中给出，不据此扩展故障目录，更深入的排查以官方文档为准。

## 条件化查询与 Condition 层级

按环境或开关决定查询与否时，把模式、条件、数据源和输出作为一组检查：

- 模式参数使用 `String`，`AllowedValues` 列出全部合法模式；参数由调用方提供时，不擅自增加 `Default` 或固定值。
- 每个模式条件用 `Fn::Equals`，第一个操作数 `Ref` 模式参数，第二个为对应模式字面值。
- 数据源的 `Condition` 与 `Type`、`Properties` 同级；输出的 `Condition` 与 `Value` 同级，均不写在 `Properties` 内。条件为假时不执行查询，输出也不生效。最短局部示意（占位符，非完整模板）：

  ```json
  "<资源逻辑ID>": {"Type": "DATASOURCE::ComputeNest::ServiceInstance", "Condition": "<条件名>", "Properties": {"ServiceInstanceId": {"Ref": "<实例ID参数名>"}}}
  ```

  ```json
  "<输出名>": {"Condition": "<条件名>", "Value": {"Fn::GetAtt": ["<资源逻辑ID>", "UserId"]}}
  ```

- 条件化不豁免必需结构：数据源仍须显式写出 `Properties` 与必填 `ServiceInstanceId`。资源与输出的条件一致性纪律见部署专题。

## 输出选择与 Fn::GetAtt 限制

- 输出值用 `Fn::GetAtt` 读取，第二元素必须在数据源自身的输出列表内；`UserId`、`Outputs`、`Progress`、`StatusDetail`、`ServiceInstanceId` 均在列表内（常见示例，完整列表见官方 schema；状态排查用法见上文刷新策略一节）。两类资源的输出列表都包含 `UserId`，对数据源取 `UserId` 合法：

  ```json
  {"Fn::GetAtt": ["<数据源逻辑ID>", "UserId"]}
  ```

  通用引用目标规则见[创建与配置服务实例](knowledge://clouds/aliyun/products/computenest/service-instance-deployment.md)；列表外属性不得臆造。
- **Output/Outputs 对照**：创建资源同时列出 `Output` 与 `Outputs`；数据源只有 `Outputs`，对数据源取 `Output` 属非法属性。二者语义与内部结构现有资料未给出，不能因名称相近互换或跨资源混用，引用子键前查官方 schema。

## 易错边界

- `ServiceInstanceId` 既是必填输入也是已列出输出，但不能省略输入靠输出反查；ID 缺失或目标不存在时得不到有效查询结果。
- `ServiceInstanceId` 必须绑定实例 ID 本身：`Ref` 引用专用于承载实例 ID 的参数（按 schema 为 `String`，不是 `Number`），或 `Fn::GetAtt` 引用创建资源的 `ServiceInstanceId` 输出；不要把业务开关、模式等其他用途参数的值误用作实例 ID。出现输入参数问题时，逐个资源核对调用方的明确绑定、参数类型与下游引用，确认没有误用另一资源或另一用途的输入。
- 不要给数据源添加创建资源的 `Service`、`Parameters` 等输入，也不要把只读查询描述成部署或变更操作。
- 模板静态检查的能力边界与在线校验前提见[创建与配置服务实例](knowledge://clouds/aliyun/products/computenest/service-instance-deployment.md)。
